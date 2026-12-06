
import unittest

from capa2_control import Controlador


class TestControlador(unittest.TestCase):

    def setUp(self):
        self.controlador = Controlador()

        self.A = [
            [4, -1],
            [-1, 4]
        ]

        self.B = [30, 40]

    def comprobar_metodo(self, metodo, omega=None):

        resultado = self.controlador.resolver(
            A=self.A,
            B=self.B,
            metodo=metodo,
            tolerancia=0.000001,
            iteraciones=1000,
            omega=omega
        )

        self.assertTrue(resultado["convergio"])

        self.assertAlmostEqual(
            resultado["solucion"][0],
            32 / 3,
            places=5
        )

        self.assertAlmostEqual(
            resultado["solucion"][1],
            38 / 3,
            places=5
        )

    def test_jacobi(self):
        self.comprobar_metodo("jacobi")

    def test_gauss_seidel(self):
        self.comprobar_metodo("gauss_seidel")

    def test_sor(self):
        self.comprobar_metodo("sor", omega=1.1)

    def test_ssor(self):
        self.comprobar_metodo("ssor", omega=1.1)

    def test_tolerancia_invalida(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver(
                self.A, self.B, "jacobi",
                tolerancia=-0.1
            )

    def test_iteraciones_invalidas(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver(
                self.A, self.B, "jacobi",
                iteraciones=0
            )

    def test_omega_invalido(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver(
                self.A, self.B, "sor",
                omega=3
            )

    def test_metodo_invalido(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver(
                self.A, self.B, "newton"
            )

    def test_matriz_invalida(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver(
                [[0, 2], [1, 4]],
                self.B,
                "jacobi"
            )

    def test_vector_invalido(self):
        with self.assertRaises(ValueError):
            self.controlador.resolver(
                self.A, [30], "jacobi"
            )

    def test_no_convergencia(self):
        resultado = self.controlador.resolver(
            self.A, self.B, "jacobi",
            tolerancia=0.000001,
            iteraciones=1
        )

        self.assertFalse(resultado["convergio"])


if __name__ == "__main__":
    unittest.main()
