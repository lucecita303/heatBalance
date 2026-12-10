"""Coordina la lectura de sensores y el modelo térmico sin bloquear Tk."""

import math
import queue
import threading
import time

from capa3_traduccion.traductor import preparar_datos
from capa5_servicios.estres import EstresCPU
from capa5_servicios.hardware import leer_lectura_completa

from .controlador import Controlador
from .validaciones import validar_temperatura_ambiente


CORTE_CPU = 92.0
VIGENCIA_CPU = 10.0
INTERVALO_CARGA = 5.0
SONDEO_MS = 100


def _numero(valor, etiqueta):
    try:
        return float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError(f"{etiqueta} debe ser un número.") from None


def _lectura_valida(valor, minimo, maximo):
    if (
        isinstance(valor, (int, float))
        and not isinstance(valor, bool)
        and minimo <= valor <= maximo
    ):
        return float(valor)
    return None


class ControlMonitoreo:
    """Mantiene una sola lectura en segundo plano y actualiza Tk en su hilo."""

    def __init__(self, reloj_tk, *, lector=None, estres=None, reloj=None):
        self._tk = reloj_tk
        self._lector = lector if lector is not None else leer_lectura_completa
        self._estres = estres if estres is not None else EstresCPU()
        self._reloj = reloj if reloj is not None else time.monotonic
        self._control = Controlador()
        self._ventana = None
        self._tarea = None
        self._pendiente = None
        self._sesion = 0
        self._corriendo = False
        self._carga = False
        self._ultima_cpu = None

    def registrar_ventana_monitoreo(self, ventana):
        self._ventana = ventana

    def iniciar_monitoreo(self, parametros):
        if self._corriendo:
            return
        if self._ventana is None:
            raise RuntimeError("Abre la ventana de monitoreo antes de iniciar.")

        ambiente = validar_temperatura_ambiente(
            _numero(parametros.get("temp_ambiente"), "La temperatura ambiente")
        )
        intervalo = _numero(parametros.get("intervalo"), "El intervalo")
        if not math.isfinite(intervalo) or not 1 <= intervalo <= 60:
            raise ValueError("El intervalo debe estar entre 1 y 60 segundos.")

        self._ambiente = ambiente
        self._intervalo = intervalo
        self._calibrar = bool(parametros.get("calibrar"))
        self._bases = {}
        self._comparaciones = {}
        self._muestras = 0
        self._ultima_cpu = None
        self._sesion += 1
        self._corriendo = True
        self._siguiente = self._reloj()
        self._tarea = self._tk.after(0, self._sondear)

    def detener_monitoreo(self):
        self._corriendo = False
        if self._tarea is not None:
            self._tk.after_cancel(self._tarea)
            self._tarea = None
        self._ultima_cpu = None
        self.apagar_estres()

    def cerrar_monitoreo(self):
        self.detener_monitoreo()
        self._ventana = None

    def encender_estres(self, nivel):
        if not self._corriendo:
            raise RuntimeError("Inicia el monitoreo antes de encender la carga.")
        if self._intervalo > INTERVALO_CARGA:
            raise ValueError("Para encender la carga, usa un intervalo de 1 a 5 segundos.")
        if not self._cpu_vigente():
            raise RuntimeError("La carga requiere una lectura reciente del sensor del CPU.")
        if self._ultima_cpu[0] >= CORTE_CPU:
            raise RuntimeError("El CPU ya está a 92 °C o más. No se encendió la carga.")
        procesos = self._estres.iniciar(nivel)
        if not procesos:
            raise RuntimeError("Ya hay una carga de CPU activa.")
        self._carga = True
        return procesos

    def apagar_estres(self):
        if self._carga:
            self._estres.detener()
            self._carga = False
            if self._ventana is not None:
                self._ventana.marcar_estres(False)

    def _cpu_vigente(self):
        return self._ultima_cpu is not None and (
            self._reloj() - self._ultima_cpu[1] < VIGENCIA_CPU
        )

    def _sondear(self):
        self._tarea = None
        if not self._corriendo:
            return

        aviso_carga = None
        try:
            if self._carga and not self._estres.activo:
                self.apagar_estres()
                aviso_carga = "La carga de CPU terminó."
            elif self._carga and not self._cpu_vigente():
                self.apagar_estres()
                aviso_carga = "Carga detenida: no hay una temperatura reciente del CPU."

            if self._pendiente is not None:
                sesion, salida = self._pendiente
                try:
                    datos, error = salida.get_nowait()
                except queue.Empty:
                    pass
                else:
                    self._pendiente = None
                    if sesion == self._sesion:
                        self._siguiente = self._reloj() + self._intervalo
                        if error is not None:
                            raise error
                        aviso_carga = self._procesar(datos) or aviso_carga

            if self._pendiente is None and self._reloj() >= self._siguiente:
                salida = queue.SimpleQueue()
                threading.Thread(target=self._leer, args=(salida,), daemon=True).start()
                self._pendiente = (self._sesion, salida)
        except Exception as exc:
            self._siguiente = self._reloj() + self._intervalo
            self._ultima_cpu = None
            self.apagar_estres()
            self._ventana.mostrar_estado(f"No se pudo tomar la muestra: {exc}", "error")
        else:
            if aviso_carga:
                self._ventana.mostrar_estado(aviso_carga, "aviso")
        finally:
            if self._corriendo:
                self._tarea = self._tk.after(SONDEO_MS, self._sondear)

    def _leer(self, salida):
        try:
            salida.put((self._lector(), None))
        except Exception as exc:
            salida.put((None, exc))

    def _procesar(self, datos):
        uso_cpu = _lectura_valida(datos.get("uso_cpu"), 0, 100)
        uso_gpu = _lectura_valida(datos.get("uso_gpu"), 0, 100)
        real_cpu = _lectura_valida(datos.get("temp_cpu"), 0, 150)
        real_gpu = _lectura_valida(datos.get("temp_gpu"), 0, 150)
        fuente_cpu = datos.get("fuente_temp_cpu") or ""
        cpu_confiable = (
            real_cpu is not None and fuente_cpu and not fuente_cpu.startswith("ACPI")
        )
        self._ultima_cpu = (real_cpu, self._reloj()) if cpu_confiable else None
        aviso_carga = None
        estaba_en_carga = self._carga
        if self._carga and not cpu_confiable:
            self.apagar_estres()
            aviso_carga = "Carga detenida: se perdió la lectura del sensor del CPU."
        elif self._carga and real_cpu >= CORTE_CPU:
            self.apagar_estres()
            aviso_carga = f"Carga detenida: el CPU llegó a {real_cpu:.1f} °C."

        modelo_cpu, modelo_gpu = None, None
        calibradas = set()
        if uso_cpu is not None:
            (modelo_cpu, modelo_gpu), calibradas = self._calcular_modelo(
                uso_cpu, uso_gpu, real_cpu, real_gpu, estaba_en_carga
            )
        self._muestras += 1
        self._ventana.mostrar_muestra({
            "hora": time.strftime("%H:%M:%S"),
            "uso_cpu": uso_cpu,
            "uso_gpu": uso_gpu,
            "real_cpu": real_cpu,
            "real_gpu": real_gpu,
            "modelo_cpu": modelo_cpu,
            "modelo_gpu": modelo_gpu,
            "fuente_cpu": fuente_cpu,
            "fuente_gpu": datos.get("fuente_temp_gpu"),
            "ayuda": datos.get("ayuda_temp"),
            "gpu_supuesta": uso_gpu is None and uso_cpu is not None,
            "calibracion": (
                "activa" if self._bases else "aprendiendo"
            ) if self._calibrar else "apagada",
            "parametros": self._bases.copy(),
            "estres": estaba_en_carga,
            "resumen": self._resumen(
                modelo_cpu, real_cpu, modelo_gpu, real_gpu, calibradas
            ),
        })
        return aviso_carga

    def _resolver(self, sistema):
        resultado = self._control.resolver(sistema["A"], sistema["B"], "gauss_seidel")
        if not resultado["convergio"]:
            raise ValueError("El modelo térmico no convergió.")
        return resultado["solucion"]

    def _calcular_modelo(self, uso_cpu, uso_gpu, real_cpu, real_gpu, en_carga):
        entradas = (self._ambiente, uso_cpu, uso_gpu if uso_gpu is not None else 0.0)
        sistema = preparar_datos(*entradas, calibracion=self._bases)
        solucion = self._resolver(sistema)
        nuevas = {}
        if self._calibrar and not en_carga:
            mediciones = (real_cpu, real_gpu if uso_gpu is not None else None)
            objetivo = [
                real if real is not None else estimada
                for real, estimada in zip(mediciones, solucion)
            ]
            for indice, (componente, real) in enumerate(zip(("cpu", "gpu"), mediciones)):
                clave = f"base_{componente}"
                if real is not None and clave not in self._bases:
                    # El ajuste de la fila es el residuo A·objetivo - B original.
                    nuevas[clave] = (
                        sum(c * t for c, t in zip(sistema["A"][indice], objetivo))
                        - sistema["B"][indice]
                    )
        if nuevas:
            self._bases.update(nuevas)
            solucion = self._resolver(preparar_datos(*entradas, calibracion=self._bases))
        return solucion, nuevas.keys()

    def _resumen(self, modelo_cpu, real_cpu, modelo_gpu, real_gpu, calibradas):
        resumen = {"n": self._muestras}
        for comp, modelo, real in (
            ("cpu", modelo_cpu, real_cpu), ("gpu", modelo_gpu, real_gpu)
        ):
            if modelo is None or real is None:
                continue
            ini_modelo, ini_real, acumulado, n = self._comparaciones.get(
                comp, (modelo, real, 0.0, 0)
            )
            # No medir el error en la misma lectura que fijó la base.
            if f"base_{comp}" not in calibradas:
                acumulado += abs(modelo - real)
                n += 1
            self._comparaciones[comp] = (ini_modelo, ini_real, acumulado, n)
            resumen[f"error_{comp}"] = acumulado / n if n else None
            resumen[f"sube_modelo_{comp}"] = modelo - ini_modelo
            resumen[f"sube_real_{comp}"] = real - ini_real
        return resumen
