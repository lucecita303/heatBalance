from .validaciones import (
    validar_parametros,
    validar_sistema,
    validar_metodo
)
class Controlador:

    def __init__(self):
        self.metodos = {}

    def registrar_metodo(self, nombre, funcion):

        nombre = validar_metodo(nombre)

        if not callable(funcion):
            raise ValueError(
                "El método debe ser una función ejecutable."
            )

        self.metodos[nombre] = funcion

    def resolver(self, A, B, metodo,
                 tolerancia=0.0001,
                 iteraciones=1000,
                 omega=None):

        parametros = validar_parametros(
            metodo,
            tolerancia,
            iteraciones,
            omega
        )

        A, B = validar_sistema(A, B)

        nombre = parametros["metodo"]

        if nombre not in self.metodos:
            raise NotImplementedError(
                f"El método {nombre} aún no está registrado."
            )

        funcion = self.metodos[nombre]

        argumentos = {
            "A": A,
            "B": B,
            "tolerancia": parametros["tolerancia"],
            "iteraciones": parametros["iteraciones"]
        }

        if nombre in ["sor", "ssor"]:
            argumentos["omega"] = parametros["omega"]

        resultado = funcion(**argumentos)

        return resultado