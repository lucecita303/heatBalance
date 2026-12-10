
import unittest

from capa2_control import Controlador


class TestIntegracion(unittest.TestCase):

    def setUp(self):
        self.controlador = Controlador()

    def comprobar_simulacion(self, metodo, omega=None):

        resultado = self.controlador.resolver_hardware(
            temperatura_ambiente=25,
            uso_cpu=70,
            uso_gpu=90,
            metodo=metodo,
            tolerancia=0.000001,
            iteraciones=1000,
            omega=omega
        )

        numerico = resultado["resultado_numerico"]
        temperaturas = resultado["temperaturas"]

        self.assertTrue(numerico["convergio"])
        self.assertIsNotNone(temperaturas)

        self.assertAlmostEqual(
            temperaturas["T_CPU"],
            60.3830645,
            places=4
        )

        self.assertAlmostEqual(
            temperaturas["T_GPU"],
            73.5383065,
            places=4
        )

        self.assertFalse(temperaturas["alerta_cpu"])
        self.assertFalse(temperaturas["alerta_gpu"])

    def test_hardware_jacobi(self):
        self.comprobar_simulacion("jacobi")

    def test_hardware_gauss_seidel(self):
        self.comprobar_simulacion("gauss_seidel")

    def test_hardware_sor(self):
        self.comprobar_simulacion("sor", 1.1)

    def test_hardware_ssor(self):
        self.comprobar_simulacion("ssor", 1.1)

    def test_temperatura_invalida(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver_hardware(
                -10, 70, 90
            )

    def test_cpu_invalida(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver_hardware(
                25, 150, 90
            )

    def test_gpu_invalida(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver_hardware(
                25, 70, -20
            )

    def test_temperaturas_criticas(self):

        resultado = self.controlador.resolver_hardware(
            60, 100, 100
        )

        temperaturas = resultado["temperaturas"]

        self.assertIsNotNone(temperaturas)
        self.assertTrue(temperaturas["alerta_cpu"])
        self.assertTrue(temperaturas["alerta_gpu"])

    def test_hardware_no_convergencia(self):

        resultado = self.controlador.resolver_hardware(
            25, 70, 90,
            metodo="jacobi",
            iteraciones=1
        )

        self.assertFalse(
            resultado["resultado_numerico"]["convergio"]
        )

        self.assertIsNone(resultado["temperaturas"])


if __name__ == "__main__":
    unittest.main()
