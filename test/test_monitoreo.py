"""Pruebas del monitoreo sin Tk real, sensores físicos ni carga de CPU."""

import threading
import unittest
from unittest.mock import Mock, patch

from capa2_control.monitoreo import ControlMonitoreo
from capa5_servicios.estres import EstresCPU


PARAMETROS = {"temp_ambiente": "25,0", "intervalo": "2", "calibrar": False}
DATOS = {
    "uso_cpu": 70.0,
    "uso_gpu": 90.0,
    "temp_cpu": 53.0,
    "temp_gpu": 62.0,
    "fuente_temp_cpu": "sensor simulado",
    "fuente_temp_gpu": "sensor simulado",
}


class RelojTk:
    def __init__(self):
        self.tareas = {}
        self.contador = 0

    def after(self, _ms, funcion):
        self.contador += 1
        self.tareas[self.contador] = funcion
        return self.contador

    def after_cancel(self, identificador):
        del self.tareas[identificador]

    def ejecutar(self):
        _, funcion = self.tareas.popitem()
        funcion()


class HiloSimulado:
    def __init__(self, target, args, daemon):
        assert daemon
        self.run = lambda: target(*args)

    def start(self):
        self.run()


class TestMonitoreo(unittest.TestCase):
    def setUp(self):
        self.tk = RelojTk()
        self.ventana = Mock()
        self.estres = Mock(activo=True)
        self.estres.iniciar.return_value = 2
        self.lector = Mock(return_value=DATOS)
        self.tiempo = 0.0
        self.control = ControlMonitoreo(
            self.tk, lector=self.lector, estres=self.estres, reloj=lambda: self.tiempo
        )
        self.control.registrar_ventana_monitoreo(self.ventana)
        self.addCleanup(self.control.cerrar_monitoreo)

    def iniciar(self, **cambios):
        self.control.iniciar_monitoreo({**PARAMETROS, **cambios})

    def muestra(self):
        with patch("capa2_control.monitoreo.threading.Thread", HiloSimulado):
            self.tk.ejecutar()
            self.tk.ejecutar()
        return self.ventana.mostrar_muestra.call_args.args[0]

    def test_usa_modelo_gauss_seidel_y_compara_sensores(self):
        self.iniciar()
        m = self.muestra()
        self.assertAlmostEqual(m["modelo_cpu"], 60.38306, places=3)
        self.assertAlmostEqual(m["modelo_gpu"], 73.53831, places=3)
        self.assertEqual(m["real_cpu"], 53.0)
        self.assertEqual(m["real_gpu"], 62.0)
        self.assertAlmostEqual(m["resumen"]["error_cpu"], abs(m["modelo_cpu"] - 53))
        self.assertEqual(len(self.tk.tareas), 1)

    def test_sin_sensor_no_muestra_temperaturas_reales_ficticias(self):
        self.lector.return_value = {"uso_cpu": 30.0}
        self.iniciar(calibrar=True)
        m = self.muestra()
        self.assertIsNone(m["real_cpu"])
        self.assertIsNone(m["real_gpu"])
        self.assertIsNone(m["uso_gpu"])
        self.assertIsNotNone(m["modelo_gpu"])
        self.assertTrue(m["gpu_supuesta"])
        self.assertEqual(m["calibracion"], "aprendiendo")
        with self.assertRaisesRegex(RuntimeError, "sensor del CPU"):
            self.control.encender_estres("ligera")
        self.estres.iniciar.assert_not_called()

    def test_calibra_una_vez_y_mide_error_en_lecturas_posteriores(self):
        self.iniciar(calibrar=True)
        primera = self.muestra()
        self.assertEqual(primera["calibracion"], "activa")
        self.assertIsNone(primera["resumen"]["error_cpu"])
        self.assertAlmostEqual(primera["modelo_cpu"], 53.0, places=3)
        self.assertAlmostEqual(primera["modelo_gpu"], 62.0, places=3)
        self.tiempo += 2.0
        self.lector.return_value = {**DATOS, "temp_cpu": 56.0}
        segunda = self.muestra()
        self.assertEqual(segunda["parametros"], primera["parametros"])
        self.assertAlmostEqual(segunda["resumen"]["error_cpu"], 3.0, places=3)

    def test_rechaza_parametros_fuera_de_rango(self):
        for cambios in (
            {"intervalo": "nan"}, {"intervalo": "0.2"}, {"intervalo": "61"},
            {"temp_ambiente": "-1"}, {"temp_ambiente": "texto"},
        ):
            with self.subTest(cambios=cambios), self.assertRaises(ValueError):
                self.iniciar(**cambios)
        self.assertFalse(self.tk.tareas)

    def test_carga_se_apaga_por_temperatura_o_sensor_perdido(self):
        self.iniciar()
        self.muestra()
        self.assertEqual(self.control.encender_estres("ligera"), 2)
        self.tiempo += 2.0
        self.lector.return_value = {**DATOS, "temp_cpu": 92.0}
        self.muestra()
        self.estres.detener.assert_called_once()
        self.ventana.marcar_estres.assert_called_with(False)
        self.assertIn("92.0", self.ventana.mostrar_estado.call_args.args[0])
        with self.assertRaisesRegex(RuntimeError, "92"):
            self.control.encender_estres("ligera")

        self.tiempo += 2.0
        self.lector.return_value = DATOS
        self.muestra()
        self.control.encender_estres("ligera")
        self.tiempo += 2.0
        self.lector.return_value = {**DATOS, "temp_cpu": None}
        self.muestra()
        self.assertEqual(self.estres.detener.call_count, 2)
        self.assertIn("se perdió", self.ventana.mostrar_estado.call_args.args[0])

    def test_apaga_carga_si_vence_lectura_y_cancela_al_cerrar(self):
        self.iniciar()
        self.muestra()
        self.control.encender_estres("ligera")
        self.tiempo += 10.0
        with patch("capa2_control.monitoreo.threading.Thread", HiloSimulado):
            self.tk.ejecutar()
        self.estres.detener.assert_called_once()
        self.assertIn("reciente", self.ventana.mostrar_estado.call_args.args[0])
        self.control.cerrar_monitoreo()
        self.assertFalse(self.tk.tareas)

    def test_reinicio_descarta_resultado_viejo_sin_duplicar_lecturas(self):
        class HiloPendiente(HiloSimulado):
            hilos = []

            def start(self):
                self.hilos.append(self)

        self.iniciar()
        with patch("capa2_control.monitoreo.threading.Thread", HiloPendiente):
            self.tk.ejecutar()
            self.control.detener_monitoreo()
            self.iniciar()
            self.tk.ejecutar()
            self.assertEqual(len(HiloPendiente.hilos), 1)
            HiloPendiente.hilos[0].run()
            self.tk.ejecutar()
            self.assertEqual(len(HiloPendiente.hilos), 2)
            self.ventana.mostrar_muestra.assert_not_called()
            HiloPendiente.hilos[1].run()
            self.tk.ejecutar()
        self.ventana.mostrar_muestra.assert_called_once()
        self.assertEqual(self.ventana.mostrar_muestra.call_args.args[0]["resumen"]["n"], 1)

    def test_lectura_y_actualizacion_de_tk_en_hilos_distintos(self):
        identidad_tk = threading.get_ident()
        leido = threading.Event()
        identidades = []

        def leer():
            identidades.append(threading.get_ident())
            return DATOS

        def tomar_muestra(muestra):
            identidades.append(threading.get_ident())
            leido.set()

        self.lector.side_effect = leer
        self.ventana.mostrar_muestra.side_effect = tomar_muestra
        hilos = []
        hilo_real = threading.Thread

        def registrar_hilo(*args, **kwargs):
            hilo = hilo_real(*args, **kwargs)
            hilos.append(hilo)
            return hilo

        self.iniciar()
        with patch("capa2_control.monitoreo.threading.Thread", registrar_hilo):
            self.tk.ejecutar()
            hilos[0].join(2)
            self.assertFalse(hilos[0].is_alive())
            self.tk.ejecutar()
        self.assertTrue(leido.is_set())
        self.assertNotEqual(identidades[0], identidad_tk)
        self.assertEqual(identidades[1], identidad_tk)

    def test_limpia_procesos_si_falla_un_arranque_parcial(self):
        proceso = Mock()
        with patch("capa5_servicios.estres.os.cpu_count", return_value=2), patch(
            "capa5_servicios.estres.subprocess.Popen", side_effect=[proceso, OSError]
        ):
            carga = EstresCPU()
            with self.assertRaises(OSError):
                carga.iniciar("maxima")
        proceso.kill.assert_called_once()
        proceso.wait.assert_called_once_with(timeout=2)
        self.assertFalse(carga.activo)
