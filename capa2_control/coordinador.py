import threading
import time
from capa5_servicios.hardware import leer_hardware

from .controlador import Controlador
from capa5_servicios.servicios import (
    exportar_csv,
    exportar_txt,
    generar_grafica
)


class Coordinador:

    def __init__(self):
        self.controlador = Controlador()
        self.ui = None
        self.resultado = None
        self.leyendo_hardware = False

    def conectar_interfaz(self, ui):
        self.ui = ui

    def calcular(self, parametros):

        self.resultado = None
        self.ui.limpiar_resultado()

        ambiente = float(parametros["temp_ambiente"].replace(",", "."))
        cpu = float(parametros["uso_cpu"].replace(",", "."))
        gpu = float(parametros["uso_gpu"].replace(",", "."))
        tolerancia = float(parametros["tolerancia"].replace(",", "."))
        iteraciones = int(parametros["max_iter"])

        inicio = time.perf_counter()

        resultado = self.controlador.resolver_hardware(
            temperatura_ambiente=ambiente,
            uso_cpu=cpu,
            uso_gpu=gpu,
            metodo="gauss_seidel",
            tolerancia=tolerancia,
            iteraciones=iteraciones
        )

        tiempo = time.perf_counter() - inicio
        numerico = resultado["resultado_numerico"]

        if not numerico["convergio"]:
            self.ui.mostrar_error(
                "Gauss-Seidel no alcanzo la tolerancia solicitada."
            )
            return

        temperaturas = resultado["temperaturas"]
        sistema = resultado["sistema"]

        historial = [
            (
                fila["iteracion"],
                fila["x_final"][0],
                fila["x_final"][1],
                fila["errores"][0],
                fila["errores"][1],
                max(fila["errores"])
            )
            for fila in numerico["historial"]
        ]

        self.ui.mostrar_resultado(
            t_cpu=temperaturas["T_CPU"],
            t_gpu=temperaturas["T_GPU"],
            historial=historial,
            convergio=True,
            tiempo=tiempo,
            tolerancia=tolerancia,
            matriz=sistema["matriz_aumentada"],
            variables=sistema["variables"],
            alerta_cpu=temperaturas["alerta_cpu"],
            alerta_gpu=temperaturas["alerta_gpu"],
            mensaje_cpu=temperaturas["mensaje_cpu"],
            mensaje_gpu=temperaturas["mensaje_gpu"],
            advertencia=sistema.get("advertencia", "")
        )

        self.resultado = resultado

    def exportar(self):

        if self.resultado is None:
            self.ui.mostrar_error("Primero realiza un calculo valido.")
            return

        numerico = self.resultado["resultado_numerico"]
        hardware = self.resultado["hardware"]

        csv = exportar_csv(numerico)
        txt = exportar_txt(numerico, hardware)

        self.ui.mostrar_info(
            f"Archivos generados:\n{csv}\n{txt}"
        )

    def guardar_grafica(self):

        if self.resultado is None:
            self.ui.mostrar_error("Primero realiza un calculo valido.")
            return

        ruta = generar_grafica(
            self.resultado["resultado_numerico"]
        )

        self.ui.mostrar_info(f"Grafica guardada en:\n{ruta}")




    def leer_datos(self):

        if self.leyendo_hardware:
            return

        self.leyendo_hardware = True

        self.ui.mostrar_estado_lectura(
            "Consultando datos del equipo...",
            ok=True
        )

        hilo = threading.Thread(
            target=self._consultar_hardware,
            daemon=True
        )

        hilo.start()

    def _consultar_hardware(self):

        try:
            datos = leer_hardware()

            self.ui.root.after(
                0, self._actualizar_hardware, datos, None
            )

        except Exception as error:

            self.ui.root.after(
                0, self._actualizar_hardware, None, str(error)
            )

    def _actualizar_hardware(self, datos, error):

        try:
            if error is not None:
                raise RuntimeError(error)

            cpu = datos["uso_cpu"]
            gpu = datos["uso_gpu"]

            parametros = self.ui.obtener_parametros()

            texto = parametros["temp_ambiente"].strip()
            ambiente = float(texto.replace(",", ".")) if texto else None

            self.ui.establecer_datos_equipo(
                uso_cpu=cpu,
                uso_gpu=gpu,
                temp_ambiente=ambiente
            )

            # Invalidar los resultados de la lectura anterior.
            self.resultado = None
            self.ui.limpiar_resultado()

            if gpu is None:
                self.ui.mostrar_estado_lectura(
                    "CPU detectada. Introduce el uso de GPU manualmente.",
                    ok=False
                )
            else:
                self.ui.mostrar_estado_lectura(
                    f"Lectura exitosa: CPU {cpu}% | GPU {gpu}%",
                    ok=True
                )

        except Exception as error:
            self.ui.mostrar_estado_lectura(
                "Error durante la lectura.",
                ok=False
            )

            self.ui.mostrar_error(str(error))

        finally:
            self.leyendo_hardware = False

    def restablecer(self):
        self.resultado = None
        self.ui.limpiar_resultado()

