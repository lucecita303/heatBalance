#!/usr/bin/env python3
"""
Temperatura de CPU y GPU con Gauss-Seidel (autocontenido, sin capa4_calculo.py)
===============================================================================
Uso:
    python temperatura_gauss_seidel.py              # una lectura + resolución
    python temperatura_gauss_seidel.py --verbose    # muestra cada iteración
    python temperatura_gauss_seidel.py --vivo       # bucle continuo (Ctrl+C para salir)
    python temperatura_gauss_seidel.py --vivo --calibrar
    python temperatura_gauss_seidel.py --estres-cpu # reposo -> carga del CPU -> reposo, calibrando
    python temperatura_gauss_seidel.py --sensores   # lista los sensores reales del CPU
    python temperatura_gauss_seidel.py --test       # autotest (no necesita hardware)

Dependencias (todas opcionales):  pip install psutil nvidia-ml-py HardwareMonitor
Temperatura y potencia REALES del CPU en Windows (HardwareMonitor):
  - ejecuta la terminal COMO ADMINISTRADOR
  - instala el driver PawnIO una vez:  winget install PawnIO

Modelo (balance de calor por componente):
    (Ti - T0i)/Ri + (Ti - Tj)/Racople = Pi      ->   A·T = b
  T0i = temperatura base del componente (al inicio, la ambiente). Con --calibrar el script
  aprende Ri y T0i de tus temperaturas reales (mínimos cuadrados), porque un PC nunca baja
  de su temperatura de reposo aunque la potencia sea ~0.
"""
import argparse
import atexit
import os
import shutil
import subprocess
import sys
import time
import random

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    import psutil
except ImportError:
    psutil = None
try:
    import pynvml
except ImportError:
    pynvml = None
try:
    import wmi
except ImportError:
    wmi = None
try:
    from HardwareMonitor.Util import OpenComputer, SensorTypeString, HardwareTypeString
    HM_ERROR = ""
except Exception as _e:                 # falta el paquete, o no hay .NET (Linux/Mac)
    OpenComputer = SensorTypeString = HardwareTypeString = None
    HM_ERROR = str(_e) or type(_e).__name__

# =====================  PARÁMETROS  =====================
CFG = {
    "T_AMB": 25.0,        # °C   temperatura ambiente
    "R_ACOPLE": 2.0,      # °C/W resistencia térmica CPU<->GPU (aire del case)
    "TDP_CPU": 65.0,      # W    potencia del CPU a plena carga
    "P_REPOSO_CPU": 8.0,  # W    potencia del CPU en reposo
    "R_CPU": 1.0,         # °C/W CPU -> base (valor inicial tipo laptop; se aprende con --calibrar)
    "P_REPOSO_GPU": 15.0, # W    potencia de la GPU en reposo (para estimar por uso)
    "P_GPU_DEFECTO": 115.0,  # W solo si no hay forma de leer la GPU
    "R_GPU": 1.0,         # °C/W GPU -> base (valor inicial tipo laptop; se aprende con --calibrar)
    "TOL": 1e-6,          # error porcentual para detener
}


# ======================  SOLVER GAUSS-SEIDEL  ======================
def gauss_seidel(M, x0, tol=1e-6, max_iter=500):
    """M = matriz aumentada [A | b]. Devuelve dict con solución e historial."""
    n = len(M)
    for i in range(n):
        if M[i][i] == 0:
            raise ValueError(f"Diagonal cero en la fila {i}: reordena el sistema")
    x = list(x0)
    historial = []
    convergio = False
    errores = [float("inf")] * n
    it = 0
    for it in range(1, max_iter + 1):
        x_ini = x[:]
        for i in range(n):
            s = M[i][n] - sum(M[i][j] * x[j] for j in range(n) if j != i)
            x[i] = s / M[i][i]          # usa de inmediato los valores ya actualizados
        errores = [abs((x[i] - x_ini[i]) / x[i]) * 100 if x[i] != 0 else float("inf")
                   for i in range(n)]
        historial.append({"iteracion": it, "x_inicial": x_ini, "x_final": x[:], "errores": errores})
        if max(errores) < tol:
            convergio = True
            break
    return {"solucion": x, "iteraciones": it, "convergio": convergio,
            "error_final": max(errores), "historial": historial,
            "residuo": residuo(M, x)}


def residuo(M, x):
    n = len(M)
    return max(abs(sum(M[i][j] * x[j] for j in range(n)) - M[i][n]) for i in range(n))


def es_diagonalmente_dominante(M):
    n = len(M)
    return all(abs(M[i][i]) >= sum(abs(M[i][j]) for j in range(n) if j != i) for i in range(n))


# ======================  LECTURA DEL PC  ======================
def _nvidia_smi():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {}
    try:
        out = subprocess.run(
            [exe, "--query-gpu=power.draw,temperature.gpu,power.limit,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5).stdout.strip().splitlines()[0]
        campos = [c.strip() for c in out.split(",")]
        def f(s):
            try:
                return float(s)
            except ValueError:
                return None
        p, t, l, u = (f(c) for c in campos)
        return {"potencia": p, "temp": t, "limite": l, "util": u}
    except Exception:
        return {}


def potencia_valida(p, limite, util):
    """Descarta lecturas imposibles (más del límite de la tarjeta, o enorme con GPU ociosa)."""
    if p is None or p <= 0:
        return False
    if limite and p > 1.1 * limite:
        return False
    if util is not None and limite and util < 5 and p > 0.5 * limite:
        return False
    return True


def elegir_potencia_gpu(p_nvml, p_smi, limite, util, p_reposo, p_defecto):
    """Devuelve (potencia, fuente, [avisos])."""
    avisos = []
    for nombre, p in (("pynvml", p_nvml), ("nvidia-smi", p_smi)):
        if potencia_valida(p, limite, util):
            return p, nombre, avisos
        if p is not None:
            avisos.append(f"{nombre} reporta {p:.0f} W -> descartado "
                          f"(límite {limite} W, uso {util}%)")
    if util is not None and limite:
        return p_reposo + (limite - p_reposo) * util / 100.0, "estimada por uso de GPU", avisos
    return p_defecto, "valor por defecto", avisos


def leer_gpu(cfg):
    """Devuelve dict: potencia, temp, util, limite, fuente, avisos."""
    nv = {}
    if pynvml is not None:
        try:
            pynvml.nvmlInit()
            h = pynvml.nvmlDeviceGetHandleByIndex(0)
            for clave, fn in (
                ("temp", lambda: float(pynvml.nvmlDeviceGetTemperature(h, pynvml.NVML_TEMPERATURE_GPU))),
                ("potencia", lambda: pynvml.nvmlDeviceGetPowerUsage(h) / 1000.0),
                ("util", lambda: float(pynvml.nvmlDeviceGetUtilizationRates(h).gpu)),
                ("limite", lambda: pynvml.nvmlDeviceGetEnforcedPowerLimit(h) / 1000.0),
            ):
                try:
                    nv[clave] = fn()
                except Exception:
                    pass
        except Exception:
            pass
        finally:
            try:
                pynvml.nvmlShutdown()
            except Exception:
                pass
    smi = _nvidia_smi()
    temp = nv.get("temp", smi.get("temp"))
    util = nv.get("util", smi.get("util"))
    limite = nv.get("limite", smi.get("limite"))
    pot, fuente, avisos = elegir_potencia_gpu(
        nv.get("potencia"), smi.get("potencia"), limite, util,
        cfg["P_REPOSO_GPU"], cfg["P_GPU_DEFECTO"])
    return {"potencia": pot, "temp": temp, "util": util, "limite": limite,
            "fuente": fuente, "avisos": avisos}


def _temp_cpu_psutil():
    if psutil is None or not hasattr(psutil, "sensors_temperatures"):
        return None
    try:
        for chip in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "cpu-thermal"):
            lect = psutil.sensors_temperatures().get(chip)
            if lect:
                pref = [s.current for s in lect
                        if any(k in (s.label or "").lower() for k in ("package", "tctl", "tdie"))]
                return max(pref) if pref else max(s.current for s in lect)
    except Exception:
        pass
    return None


def _temp_cpu_monitor_wmi():
    if wmi is None:
        return None, None
    for ns in ("root\\LibreHardwareMonitor", "root\\OpenHardwareMonitor"):
        try:
            sensores = wmi.WMI(namespace=ns).Sensor()
            cpu = [s for s in sensores
                   if s.SensorType == "Temperature" and "cpu" in (s.Identifier or "").lower()]
            if not cpu:
                continue
            pref = [s.Value for s in cpu
                    if any(k in s.Name.lower() for k in ("package", "tctl", "tdie"))]
            return float(max(pref) if pref else max(s.Value for s in cpu)), ns.split("\\")[1]
        except Exception:
            continue
    return None, None


def _temp_cpu_acpi():
    if wmi is None:
        return None
    try:
        zonas = wmi.WMI(namespace="root\\wmi").MSAcpi_ThermalZoneTemperature()
        v = [z.CurrentTemperature / 10.0 - 273.15 for z in zonas]
        return max(v) if v else None
    except Exception:
        return None


# ---- HardwareMonitor (LibreHardwareMonitorLib): temperatura y potencia REALES del CPU ----
_HM = {"comp": None, "motivo": ""}


def elegir_temp_cpu(sensores):
    """sensores = [(tipo, nombre, valor)]. Devuelve (temperatura °C, sensor elegido) o (None, '')."""
    temps = [(n.lower(), v) for t, n, v in sensores
             if t == "Temperature" and 0 < v < 125 and "distance" not in n.lower()]
    if not temps:
        return None, ""
    for clave in ("package", "tctl", "tdie", "core max", "average"):
        c = [v for n, v in temps if clave in n]
        if c:
            return max(c), clave
    return max(v for _, v in temps), "máximo de sensores"


def elegir_potencia_cpu(sensores):
    pw = [(n.lower(), v) for t, n, v in sensores if t == "Power" and 0 < v < 500]
    for clave in ("cpu package", "package"):
        for n, v in pw:
            if clave in n:
                return v
    return None


def elegir_carga_cpu(sensores):
    for t, n, v in sensores:
        if t == "Load" and n.lower() == "cpu total":
            return v
    return None


def _hm_abrir():
    if OpenComputer is None:
        _HM["motivo"] = f"HardwareMonitor no se pudo importar ({HM_ERROR})"
        return None
    if _HM["comp"] is None:
        try:
            _HM["comp"] = OpenComputer(cpu=True)
        except Exception as e:
            _HM["motivo"] = f"HardwareMonitor no pudo abrir el CPU ({e})"
            return None
    return _HM["comp"]


def _hm_cerrar():
    comp, _HM["comp"] = _HM["comp"], None
    if comp is not None:
        try:
            comp.Close()
        except Exception:
            pass


atexit.register(_hm_cerrar)


def _hm_sensores_cpu():
    """Lista [(tipo, nombre, valor)] de los sensores del CPU, o None si no se puede leer."""
    comp = _hm_abrir()
    if comp is None:
        return None
    try:
        comp.Update()
        out = []
        for hw in comp.Hardware:
            if HardwareTypeString.get(hw.HardwareType, str(hw.HardwareType)) != "Cpu":
                continue
            for s in hw.Sensors:
                if s.Value is None:
                    continue
                out.append((SensorTypeString.get(s.SensorType, str(s.SensorType)),
                            str(s.Name), float(s.Value)))
        if not out:
            _HM["motivo"] = ("HardwareMonitor no devolvió sensores del CPU "
                             "(ejecuta como administrador e instala PawnIO: winget install PawnIO)")
            return None
        return out
    except Exception as e:
        _HM["motivo"] = f"HardwareMonitor falló al leer ({e})"
        return None


def leer_temp_cpu(sens=None):
    if sens:
        t, clave = elegir_temp_cpu(sens)
        if t is not None:
            return t, f"HardwareMonitor: {clave}"
        _HM["motivo"] = ("HardwareMonitor ve el CPU pero sin sensor de temperatura "
                         "(ejecuta como administrador e instala PawnIO: winget install PawnIO)")
    t = _temp_cpu_psutil()
    if t is not None:
        return t, "psutil"
    t, fuente = _temp_cpu_monitor_wmi()
    if t is not None:
        return t, fuente
    t = _temp_cpu_acpi()
    if t is not None:
        return t, "ACPI (zona térmica, puede no ser el CPU)"
    return None, f"no disponible - {_HM['motivo'] or 'HardwareMonitor sin datos'}"


def leer_cpu(cfg):
    sens = _hm_sensores_cpu()
    if psutil is not None:
        carga, fuente = psutil.cpu_percent(interval=1.0), "psutil"
    elif sens and elegir_carga_cpu(sens) is not None:
        carga, fuente = elegir_carga_cpu(sens), "HardwareMonitor"
    else:
        carga, fuente = 100.0, "carga supuesta 100% (falta psutil)"
    p_real = elegir_potencia_cpu(sens) if sens else None
    if p_real is not None:
        potencia, fuente_p = p_real, "sensor real"
    else:
        potencia = cfg["P_REPOSO_CPU"] + (cfg["TDP_CPU"] - cfg["P_REPOSO_CPU"]) * carga / 100.0
        fuente_p = "estimada por carga"
    temp, fuente_t = leer_temp_cpu(sens)
    return {"potencia": potencia, "carga": carga, "temp": temp, "fuente": fuente,
            "fuente_pot": fuente_p, "fuente_temp": fuente_t}


def listar_sensores():
    sens = _hm_sensores_cpu()
    if not sens:
        print("Sin sensores del CPU:", _HM["motivo"] or "HardwareMonitor no disponible")
        return
    for tipo, nombre, valor in sorted(sens):
        print(f"  {tipo:<12} {nombre:<34} {valor:.2f}")
    t, clave = elegir_temp_cpu(sens)
    print(f"\nTemperatura elegida: {fmt_t(t)} °C  (sensor: {clave or 'ninguno'})")
    print(f"Potencia elegida   : {fmt_t(elegir_potencia_cpu(sens))} W")
    print(f"Carga elegida      : {fmt_t(elegir_carga_cpu(sens))} %")


# ======================  MODELO  ======================
def construir_matriz(cfg, p_cpu, p_gpu):
    ra, rc, rg, ta = cfg["R_ACOPLE"], cfg["R_CPU"], cfg["R_GPU"], cfg["T_AMB"]
    t0c, t0g = cfg.get("T0_CPU", ta), cfg.get("T0_GPU", ta)
    return [
        [1 / rc + 1 / ra, -1 / ra, p_cpu + t0c / rc],
        [-1 / ra, 1 / rg + 1 / ra, p_gpu + t0g / rg],
    ]


def resolver(cfg, p_cpu, p_gpu):
    M = construir_matriz(cfg, p_cpu, p_gpu)
    r = gauss_seidel(M, [cfg["T_AMB"]] * 2, cfg["TOL"])
    r["M"] = M
    return r


class Calibrador:
    """Aprende, por componente, T = T0 + R·F con mínimos cuadrados sobre una ventana de muestras.
    F = calor que sale por el propio disipador = P - (T - T_vecino)/R_acople.
      - Con poca variación de potencia (solo reposo) no se pueden separar R y T0: se conserva R
        y solo se ajusta T0. Así no aparecen resistencias absurdas como 7.8 °C/W.
      - Con variación suficiente (>= RANGO_MIN W) se ajustan R y T0.
    Los resultados se escriben en cfg (R_CPU, T0_CPU, R_GPU, T0_GPU)."""
    RANGO_MIN = 8.0
    MIN_MUESTRAS = 5
    R_MIN, R_MAX = 0.05, 5.0

    def __init__(self, cfg, ventana=200):
        self.cfg, self.ventana = cfg, ventana
        self.pts = {"CPU": [], "GPU": []}

    def agregar(self, p_cpu, p_gpu, t_cpu, t_gpu, est_cpu=None, est_gpu=None,
                usar_cpu=True, usar_gpu=True):
        """t_* = temperatura real (o None). est_* = estimada por el modelo, solo se usa para el
        término de acople cuando el vecino no tiene temperatura real."""
        ra = self.cfg["R_ACOPLE"]
        vec_cpu = t_cpu if t_cpu is not None else est_cpu
        vec_gpu = t_gpu if t_gpu is not None else est_gpu
        if t_cpu is not None and usar_cpu:
            f = p_cpu - ((t_cpu - vec_gpu) / ra if vec_gpu is not None else 0.0)
            self._anotar("CPU", f, t_cpu)
        if t_gpu is not None and usar_gpu:
            f = p_gpu - ((t_gpu - vec_cpu) / ra if vec_cpu is not None else 0.0)
            self._anotar("GPU", f, t_gpu)

    def _anotar(self, comp, f, t):
        pts = self.pts[comp]
        pts.append((f, t))
        del pts[:-self.ventana]
        self._ajustar(comp)

    def _ajustar(self, comp):
        pts = self.pts[comp]
        if len(pts) < self.MIN_MUESTRAS:
            return
        fs = [p[0] for p in pts]
        ts = [p[1] for p in pts]
        fm, tm = sum(fs) / len(fs), sum(ts) / len(ts)
        rk, tk = f"R_{comp}", f"T0_{comp}"
        r = self.cfg[rk]
        if max(fs) - min(fs) >= self.RANGO_MIN:
            sxx = sum((x - fm) ** 2 for x in fs)
            r = sum((x - fm) * (y - tm) for x, y in pts) / sxx
            r = min(max(r, self.R_MIN), self.R_MAX)
        t0 = tm - r * fm
        t0 = min(max(t0, self.cfg["T_AMB"] - 5.0), min(ts))
        self.cfg[rk], self.cfg[tk] = r, t0


# ======================  PROGRAMA  ======================
def fmt_t(v):
    return "n/d" if v is None else f"{v:.1f}"


def una_lectura(cfg, verbose):
    g, c = leer_gpu(cfg), leer_cpu(cfg)
    print("=== LECTURA DEL PC ===")
    print(f"GPU: {g['potencia']:.1f} W [{g['fuente']}] | uso {fmt_t(g['util'])}% | "
          f"límite {fmt_t(g['limite'])} W | temp real {fmt_t(g['temp'])} °C")
    for a in g["avisos"]:
        print(f"  AVISO: {a}")
    print(f"CPU: carga {c['carga']:.1f}% [{c['fuente']}] | potencia {c['potencia']:.1f} W "
          f"[{c['fuente_pot']}] | temp real {fmt_t(c['temp'])} °C [{c['fuente_temp']}]")
    r = resolver(cfg, c["potencia"], g["potencia"])
    print("\n=== SISTEMA [A | b] ===")
    for fila in r["M"]:
        print("  ", [round(v, 4) for v in fila])
    print("Diagonalmente dominante:", es_diagonalmente_dominante(r["M"]))
    if verbose:
        print("\n=== ITERACIONES ===")
        for h in r["historial"]:
            print(f"  it {h['iteracion']:>2}: CPU={h['x_final'][0]:.6f} GPU={h['x_final'][1]:.6f} "
                  f"| err CPU={h['errores'][0]:.2e}% GPU={h['errores'][1]:.2e}%")
    tc, tg = r["solucion"]
    print("\n=== RESULTADO ===")
    print(f"CPU modelo {tc:.2f} °C | real {fmt_t(c['temp'])} °C")
    print(f"GPU modelo {tg:.2f} °C | real {fmt_t(g['temp'])} °C")
    print(f"Iteraciones {r['iteraciones']} | convergió {r['convergio']} | residuo {r['residuo']:.2e}")
    if g["temp"] is not None or c["temp"] is not None:
        print("Sin calibrar el modelo usa valores supuestos: para aprender de tu PC usa "
              "--vivo --calibrar (o --estres-cpu).")


TEMP_SEGURA_CPU = 92.0      # °C: si el CPU llega aquí durante --estres-cpu, se apaga la carga
SALTO_MAX = 1.5             # °C/s: por encima la temperatura está en transitorio y no se aprende de ella


def _lanzar_estres():
    """Un proceso Python en bucle por cada hilo lógico: carga el CPU al 100%."""
    return [subprocess.Popen([sys.executable, "-c", "while True: pass"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(os.cpu_count() or 4)]


def _parar_estres(procs):
    for p in procs:
        try:
            p.kill()
        except Exception:
            pass


def modo_vivo(cfg, intervalo, muestras, calibrando, estres=False):
    """Cada fila usa la predicción hecha ANTES de ver la temperatura de esa muestra (honesta);
    después se aprende de ella. Con estres=True: 1/3 reposo, 1/3 carga del CPU, 1/3 reposo."""
    cal = Calibrador(cfg) if calibrando else None
    ini, fin = (muestras // 3, 2 * muestras // 3) if estres and muestras else (None, None)
    procs, previa = [], {"CPU": None, "GPU": None}
    errs = {"CPU": [], "GPU": [], "CPU_carga": []}
    n = 0
    print("(modelo = predicción previa a ver la temperatura real de esa muestra)")
    print("hora     | CPU  carga  W    modelo  real desvío | GPU    W   uso  modelo  real desvío | fuente GPU")
    try:
        while muestras == 0 or n < muestras:
            if estres and n == ini:
                procs = _lanzar_estres()
                print(">>> CARGA DE CPU ENCENDIDA")
            g, c = leer_gpu(cfg), leer_cpu(cfg)
            r = resolver(cfg, c["potencia"], g["potencia"])
            tc, tg = r["solucion"]
            dc = None if c["temp"] is None else tc - c["temp"]
            dg = None if g["temp"] is None else tg - g["temp"]
            if n >= 3:                                  # las primeras muestras son de arranque
                if dc is not None:
                    errs["CPU"].append(abs(dc))
                    if procs:
                        errs["CPU_carga"].append(abs(dc))
                if dg is not None:
                    errs["GPU"].append(abs(dg))
            if cal is not None:
                gpu_real = g["fuente"] in ("pynvml", "nvidia-smi")     # nunca aprender de potencia estimada
                estable = {k: (previa[k] is None or t is None or abs(t - previa[k]) <= SALTO_MAX * intervalo)
                           for k, t in (("CPU", c["temp"]), ("GPU", g["temp"]))}
                cal.agregar(c["potencia"], g["potencia"], c["temp"], g["temp"], tc, tg,
                            usar_cpu=estable["CPU"], usar_gpu=gpu_real and estable["GPU"])
            previa["CPU"], previa["GPU"] = c["temp"], g["temp"]
            sd = lambda d: "  n/d" if d is None else f"{d:+5.1f}"
            print(f"{time.strftime('%H:%M:%S')} | {c['carga']:5.1f}% {c['potencia']:5.1f} "
                  f"{tc:6.1f} {fmt_t(c['temp']):>5} {sd(dc)} | {g['potencia']:6.1f} {fmt_t(g['util']):>5}% "
                  f"{tg:6.1f} {fmt_t(g['temp']):>5} {sd(dg)} | {g['fuente']}"
                  + ("  [!]" if g["avisos"] else "") + ("  *CARGA*" if procs else ""))
            if not r["convergio"]:
                print("  AVISO: Gauss-Seidel no convergió")
            if procs and (n + 1 == fin or (c["temp"] or 0) > TEMP_SEGURA_CPU):
                _parar_estres(procs)
                procs = []
                print(">>> carga apagada" + (" (CORTE DE SEGURIDAD por temperatura)"
                                              if (c["temp"] or 0) > TEMP_SEGURA_CPU else ""))
            n += 1
            time.sleep(intervalo)
    except KeyboardInterrupt:
        print("\nDetenido.")
    finally:
        _parar_estres(procs)
    media = lambda v: f"{sum(v) / len(v):.1f}" if v else "n/d"
    print(f"\nError medio |modelo - real| (predicción previa): CPU {media(errs['CPU'])} °C | "
          f"GPU {media(errs['GPU'])} °C"
          + (f" | CPU solo durante la carga {media(errs['CPU_carga'])} °C" if estres else ""))
    if calibrando:
        print(f"Calibración final: CPU R={cfg['R_CPU']:.3f} °C/W, T0={cfg.get('T0_CPU', cfg['T_AMB']):.1f} °C | "
              f"GPU R={cfg['R_GPU']:.3f} °C/W, T0={cfg.get('T0_GPU', cfg['T_AMB']):.1f} °C")


# ======================  AUTOTEST  ======================
def _solve_exacto(M):
    n = len(M)
    A = [fila[:] for fila in M]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(A[i][k]))
        A[k], A[p] = A[p], A[k]
        for i in range(k + 1, n):
            f = A[i][k] / A[k][k]
            for j in range(k, n + 1):
                A[i][j] -= f * A[k][j]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (A[i][n] - sum(A[i][j] * x[j] for j in range(i + 1, n))) / A[i][i]
    return x


def autotest():
    fallos = []
    def check(nombre, cond, detalle=""):
        print(f"[{'OK' if cond else 'FALLA'}] {nombre} {detalle}")
        if not cond:
            fallos.append(nombre)

    random.seed(1)
    peor = 0.0
    todos_conv = True
    for _ in range(300):
        n = random.choice([2, 3, 4, 5])
        M = []
        for i in range(n):
            fila = [-random.uniform(0, 1) if j != i else 0 for j in range(n)] + [random.uniform(10, 500)]
            fila[i] = sum(abs(fila[j]) for j in range(n) if j != i) + random.uniform(0.5, 3)
            M.append(fila)
        r = gauss_seidel(M, [0.0] * n, tol=1e-10)
        todos_conv &= r["convergio"]
        ex = _solve_exacto(M)
        peor = max(peor, max(abs(a - b) for a, b in zip(r["solucion"], ex)))
    check("Gauss-Seidel == solución exacta (300 sistemas aleatorios)", peor < 1e-6 and todos_conv,
          f"(peor diferencia {peor:.2e})")

    cfg = dict(CFG)
    r = resolver(cfg, 23.3, 38.0)
    ex = _solve_exacto(r["M"])
    check("Modelo CPU/GPU coincide con solución exacta",
          max(abs(a - b) for a, b in zip(r["solucion"], ex)) < 1e-5, f"({r['solucion']})")
    check("Temperaturas por encima del ambiente", all(t > cfg["T_AMB"] for t in r["solucion"]))
    bajo = resolver(cfg, 20.0, 30.0)["solucion"]
    alto = resolver(cfg, 60.0, 300.0)["solucion"]
    check("Más potencia -> más temperatura (CPU y GPU)", alto[0] > bajo[0] and alto[1] > bajo[1])

    p, f, av = elegir_potencia_gpu(590.0, None, 575.0, 3.0, 15.0, 115.0)
    check("Lectura 590 W con GPU ociosa se descarta y se estima por uso",
          f == "estimada por uso de GPU" and p < 50 and len(av) == 1, f"({p:.1f} W, {f})")
    p, f, _ = elegir_potencia_gpu(590.0, 38.0, 575.0, 3.0, 15.0, 115.0)
    check("Si nvidia-smi da valor sano, se usa ese", f == "nvidia-smi" and p == 38.0)
    p, f, _ = elegir_potencia_gpu(300.0, None, 450.0, 90.0, 15.0, 115.0)
    check("Lectura sana de pynvml se acepta", f == "pynvml" and p == 300.0)
    p, f, _ = elegir_potencia_gpu(None, None, None, None, 15.0, 115.0)
    check("Sin ninguna lectura, valor por defecto", f == "valor por defecto" and p == 115.0)

    # --- Calibrador: "PC" sintético cuya temperatura base NO es la ambiente
    verd = dict(CFG, R_CPU=1.1, R_GPU=0.9, T0_CPU=40.0, T0_GPU=38.0)

    def muestra(pc, pg):
        s = resolver(verd, pc, pg)["solucion"]
        return pc, pg, s[0], s[1]

    random.seed(2)
    cfg_c = dict(CFG)
    cal = Calibrador(cfg_c)
    for _ in range(60):
        pc, pg, tc, tg = muestra(random.uniform(4, 45), random.uniform(8, 90))
        cal.agregar(pc, pg, tc, tg)
    ok = (abs(cfg_c["R_CPU"] - 1.1) < 1e-3 and abs(cfg_c["R_GPU"] - 0.9) < 1e-3
          and abs(cfg_c["T0_CPU"] - 40) < 1e-2 and abs(cfg_c["T0_GPU"] - 38) < 1e-2)
    check("Calibrador recupera R y T0 reales de CPU y GPU (carga variada)", ok,
          f"(CPU R={cfg_c['R_CPU']:.3f} T0={cfg_c['T0_CPU']:.2f}; GPU R={cfg_c['R_GPU']:.3f} T0={cfg_c['T0_GPU']:.2f})")

    cfg_d = dict(CFG)
    cal = Calibrador(cfg_d)
    for _ in range(60):
        pc, pg, tc, tg = muestra(random.uniform(4, 45), random.uniform(8, 90))
        cal.agregar(pc, pg, tc, None, None, tg)         # GPU sin temp real: se usa la estimada
    check("CPU se calibra aunque la GPU no tenga temp real (usa la estimada)",
          abs(cfg_d["R_CPU"] - 1.1) < 1e-3 and "T0_GPU" not in cfg_d)

    cfg_e = dict(CFG)
    cal = Calibrador(cfg_e)
    for _ in range(30):
        _, _, tc, tg = muestra(5.0 + random.random(), 10.0 + random.random())
        cal.agregar(5.5, 10.5, tc, tg)
    check("Solo reposo: no inventa una R absurda (conserva la inicial)",
          cfg_e["R_CPU"] == CFG["R_CPU"] and cfg_e["R_GPU"] == CFG["R_GPU"])
    pred = resolver(cfg_e, 5.5, 10.5)["solucion"]
    real = muestra(5.5, 10.5)
    check("Solo reposo: el modelo acierta en reposo (±1 °C)",
          abs(pred[0] - real[2]) < 1.0 and abs(pred[1] - real[3]) < 1.0,
          f"(modelo {pred[0]:.1f}/{pred[1]:.1f}, real {real[2]:.1f}/{real[3]:.1f})")
    carga = resolver(cfg_e, 30.0, 40.0)["solucion"]
    check("Solo reposo: con carga predice algo físico (<100 °C), no cientos", max(carga) < 100,
          f"({carga[0]:.1f}/{carga[1]:.1f} °C)")

    cfg_f = dict(CFG)
    cal = Calibrador(cfg_f)
    for _ in range(40):
        cal.agregar(20.0, 50.0, 50.0, 50.0)             # temperatura plana aunque cambie P: pendiente ~0
        cal.agregar(40.0, 90.0, 50.0, 50.0)
    check("R queda acotada si los datos no tienen pendiente",
          Calibrador.R_MIN <= cfg_f["R_CPU"] <= Calibrador.R_MAX
          and Calibrador.R_MIN <= cfg_f["R_GPU"] <= Calibrador.R_MAX)

    intel = [("Temperature", "CPU Package", 52.0), ("Temperature", "Core #1", 48.0),
             ("Temperature", "Core #1 Distance to TjMax", 55.0), ("Temperature", "Core Max", 53.0),
             ("Power", "CPU Package", 21.5), ("Power", "CPU Cores", 15.0),
             ("Load", "CPU Total", 12.0), ("Load", "CPU Core #1", 40.0)]
    t_, clave_ = elegir_temp_cpu(intel)
    check("CPU Intel: elige CPU Package (no 'Distance to TjMax')", t_ == 52.0 and clave_ == "package")
    check("CPU Intel: potencia 'CPU Package' y carga 'CPU Total'",
          elegir_potencia_cpu(intel) == 21.5 and elegir_carga_cpu(intel) == 12.0)
    t_, clave_ = elegir_temp_cpu([("Temperature", "Core Max", 60.0), ("Temperature", "Core Average", 55.0)])
    check("Sin Package: usa Core Max", t_ == 60.0 and clave_ == "core max")
    t_, clave_ = elegir_temp_cpu([("Temperature", "Core (Tctl/Tdie)", 58.0)])
    check("CPU AMD: usa Tctl/Tdie", t_ == 58.0 and clave_ == "tctl")
    t_, _c = elegir_temp_cpu([("Temperature", "Core #1 Distance to TjMax", 55.0),
                              ("Temperature", "Core #1", 0.0), ("Temperature", "Core #2", 300.0)])
    check("Solo distancias o valores imposibles -> None", t_ is None)
    check("Sin sensor de potencia -> None", elegir_potencia_cpu([("Load", "CPU Total", 5.0)]) is None)

    print("\nRESULTADO:", "TODO OK" if not fallos else f"FALLARON: {fallos}")
    return 0 if not fallos else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vivo", action="store_true", help="bucle continuo")
    ap.add_argument("--intervalo", type=float, default=2.0, help="segundos entre muestras (vivo)")
    ap.add_argument("--muestras", type=int, default=0, help="nº de muestras (0 = infinito)")
    ap.add_argument("--calibrar", action="store_true", help="aprende R y T0 de CPU/GPU con temps reales")
    ap.add_argument("--estres-cpu", action="store_true",
                    help="modo vivo con calibración: reposo -> carga 100%% del CPU -> reposo (90 muestras)")
    ap.add_argument("--verbose", action="store_true", help="imprime cada iteración")
    ap.add_argument("--test", action="store_true", help="autotest sin hardware")
    ap.add_argument("--sensores", action="store_true", help="lista los sensores reales del CPU")
    ap.add_argument("--t-ambiente", type=float, help="°C")
    ap.add_argument("--tdp-cpu", type=float, help="W")
    ap.add_argument("--r-cpu", type=float, help="°C/W")
    ap.add_argument("--r-gpu", type=float, help="°C/W")
    a = ap.parse_args()

    if a.test:
        sys.exit(autotest())
    if a.sensores:
        listar_sensores()
        return
    cfg = dict(CFG)
    for clave, val in (("T_AMB", a.t_ambiente), ("TDP_CPU", a.tdp_cpu),
                       ("R_CPU", a.r_cpu), ("R_GPU", a.r_gpu)):
        if val is not None:
            cfg[clave] = val
    if a.vivo or a.estres_cpu:
        muestras = a.muestras or (90 if a.estres_cpu else 0)
        modo_vivo(cfg, a.intervalo, muestras, a.calibrar or a.estres_cpu, a.estres_cpu)
    else:
        una_lectura(cfg, a.verbose)


if __name__ == "__main__":
    main()
