"""
CAPA 5 - Lectura de temperaturas REALES (CPU y GPU)

Todas las dependencias son opcionales. Si una fuente no esta disponible se
prueba la siguiente; si ninguna responde, la temperatura queda en None y se
devuelve una ayuda para habilitarla.

GPU (NVIDIA):  pynvml  ->  nvidia-smi
CPU:           HardwareMonitor -> psutil (Linux) -> LibreHardwareMonitor (WMI)
               -> zona termica ACPI (puede no ser el CPU)

Temperatura real del CPU en Windows:
    pip install HardwareMonitor
    winget install PawnIO
    y ejecutar la terminal COMO ADMINISTRADOR
"""

import atexit
import json
import platform
import shutil
import subprocess

try:
    import psutil
except ImportError:
    psutil = None

try:
    import pynvml
except ImportError:
    pynvml = None

try:
    from HardwareMonitor.Util import (
        OpenComputer, SensorTypeString, HardwareTypeString
    )
    _HM_ERROR = ""
except Exception as _e:          # falta el paquete o no hay .NET
    OpenComputer = SensorTypeString = HardwareTypeString = None
    _HM_ERROR = str(_e) or type(_e).__name__

AYUDA_CPU = (
    "Temperatura real del CPU no disponible. En Windows: "
    "pip install HardwareMonitor, winget install PawnIO y ejecuta "
    "la terminal como administrador."
)


def _extra():
    if platform.system() == "Windows":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def _plausible(valor):
    return valor is not None and 0 < valor < 125


# ------------------------------------------------------------ selección
def elegir_temp_cpu(sensores):
    """sensores = [(tipo, nombre, valor)] -> (temperatura, sensor elegido)."""
    temps = [
        (nombre.lower(), valor)
        for tipo, nombre, valor in sensores
        if tipo == "Temperature" and _plausible(valor)
        and "distance" not in nombre.lower()
    ]
    if not temps:
        return None, ""
    for clave in ("package", "tctl", "tdie", "core max", "average"):
        candidatos = [v for n, v in temps if clave in n]
        if candidatos:
            return max(candidatos), clave
    return max(v for _, v in temps), "máximo de sensores"


# ------------------------------------------------------------------ GPU
def _temp_gpu_pynvml():
    if pynvml is None:
        return None
    try:
        pynvml.nvmlInit()
        try:
            h = pynvml.nvmlDeviceGetHandleByIndex(0)
            valor = float(
                pynvml.nvmlDeviceGetTemperature(h, pynvml.NVML_TEMPERATURE_GPU)
            )
        finally:
            try:
                pynvml.nvmlShutdown()
            except Exception:
                pass
        return valor if _plausible(valor) else None
    except Exception:
        return None


def _temp_gpu_nvidia_smi():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        salida = subprocess.run(
            [exe, "--query-gpu=temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, check=True, **_extra()
        ).stdout
        valores = [float(l.strip()) for l in salida.splitlines() if l.strip()]
        valores = [v for v in valores if _plausible(v)]
        return max(valores) if valores else None
    except (subprocess.SubprocessError, OSError, ValueError):
        return None


# ------------------------------------------------------------------ CPU
_HM = {"comp": None, "motivo": ""}


def _hm_abrir():
    if OpenComputer is None:
        _HM["motivo"] = f"HardwareMonitor no se pudo importar ({_HM_ERROR})"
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


def _temp_cpu_hardwaremonitor():
    comp = _hm_abrir()
    if comp is None:
        return None
    try:
        comp.Update()
        sensores = []
        for hw in comp.Hardware:
            tipo_hw = HardwareTypeString.get(hw.HardwareType, str(hw.HardwareType))
            if tipo_hw != "Cpu":
                continue
            for s in hw.Sensors:
                if s.Value is None:
                    continue
                sensores.append((
                    SensorTypeString.get(s.SensorType, str(s.SensorType)),
                    str(s.Name), float(s.Value)
                ))
        valor, _ = elegir_temp_cpu(sensores)
        if valor is None:
            _HM["motivo"] = (
                "HardwareMonitor ve el CPU pero sin sensor de temperatura "
                "(ejecuta como administrador e instala PawnIO)."
            )
        return valor
    except Exception as e:
        _HM["motivo"] = f"HardwareMonitor falló al leer ({e})"
        return None


def _temp_cpu_psutil():
    if psutil is None or not hasattr(psutil, "sensors_temperatures"):
        return None
    try:
        todos = psutil.sensors_temperatures()
        for chip in ("coretemp", "k10temp", "zenpower",
                     "cpu_thermal", "cpu-thermal"):
            lecturas = todos.get(chip)
            if lecturas:
                sensores = [("Temperature", s.label or chip, s.current)
                            for s in lecturas]
                valor, _ = elegir_temp_cpu(sensores)
                return valor
    except Exception:
        pass
    return None


def _powershell(comando, timeout=8):
    if platform.system() != "Windows":
        return None
    try:
        proceso = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive",
             "-Command", comando],
            capture_output=True, text=True, timeout=timeout,
            check=True, **_extra()
        )
        return proceso.stdout.strip() or None
    except (subprocess.SubprocessError, OSError):
        return None


def _temp_cpu_monitor_wmi():
    comando = (
        "foreach($n in 'root/LibreHardwareMonitor','root/OpenHardwareMonitor')"
        "{try{Get-CimInstance -Namespace $n -ClassName Sensor "
        "-ErrorAction Stop | Where-Object {$_.SensorType -eq 'Temperature' "
        "-and $_.Identifier -like '*cpu*'} | Select-Object Name,Value | "
        "ConvertTo-Json -Compress; break}catch{}}"
    )
    salida = _powershell(comando)
    if not salida:
        return None
    try:
        datos = json.loads(salida)
        if isinstance(datos, dict):
            datos = [datos]
        sensores = [("Temperature", str(d["Name"]), float(d["Value"]))
                    for d in datos]
        valor, _ = elegir_temp_cpu(sensores)
        return valor
    except (ValueError, KeyError, TypeError):
        return None


def _temp_cpu_acpi():
    comando = (
        "Get-CimInstance -Namespace root/wmi "
        "-ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop | "
        "Select-Object -ExpandProperty CurrentTemperature | "
        "ConvertTo-Json -Compress"
    )
    salida = _powershell(comando)
    if not salida:
        return None
    try:
        datos = json.loads(salida)
        if not isinstance(datos, list):
            datos = [datos]
        valores = [float(d) / 10.0 - 273.15 for d in datos]
        valores = [v for v in valores if _plausible(v)]
        return max(valores) if valores else None
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------- lector
class LectorTemperaturas:
    """Recuerda qué fuente funcionó para no probar las lentas en cada lectura."""

    REINTENTO = 10      # lecturas entre reintentos cuando ninguna fuente responde

    FUENTES_CPU = (
        ("HardwareMonitor", _temp_cpu_hardwaremonitor),
        ("psutil", _temp_cpu_psutil),
        ("LibreHardwareMonitor (WMI)", _temp_cpu_monitor_wmi),
        ("ACPI (zona térmica, puede no ser el CPU)", _temp_cpu_acpi),
    )
    FUENTES_GPU = (
        ("pynvml", _temp_gpu_pynvml),
        ("nvidia-smi", _temp_gpu_nvidia_smi),
    )

    def __init__(self, fuentes_cpu=None, fuentes_gpu=None):
        self._fuentes = {
            "cpu": tuple(fuentes_cpu or self.FUENTES_CPU),
            "gpu": tuple(fuentes_gpu or self.FUENTES_GPU),
        }
        self._estado = {
            "cpu": {"activa": None, "fallos": 0},
            "gpu": {"activa": None, "fallos": 0},
        }

    def _buscar(self, clave):
        estado = self._estado[clave]
        if estado["activa"] is not None:
            nombre, funcion = estado["activa"]
            valor = funcion()
            if valor is not None:
                return valor, nombre
            estado["activa"] = None

        if estado["fallos"] % self.REINTENTO != 0:
            estado["fallos"] += 1
            return None, ""

        for nombre, funcion in self._fuentes[clave]:
            valor = funcion()
            if valor is not None:
                estado["activa"] = (nombre, funcion)
                estado["fallos"] = 0
                return valor, nombre
        estado["fallos"] += 1
        return None, ""

    def leer(self):
        temp_cpu, fuente_cpu = self._buscar("cpu")
        temp_gpu, fuente_gpu = self._buscar("gpu")
        ayuda = ""
        if temp_cpu is None:
            ayuda = _HM["motivo"] or AYUDA_CPU
        return {
            "temp_cpu": temp_cpu, "fuente_temp_cpu": fuente_cpu,
            "temp_gpu": temp_gpu, "fuente_temp_gpu": fuente_gpu,
            "ayuda_temp": ayuda,
        }


if __name__ == "__main__":
    print(LectorTemperaturas().leer())
