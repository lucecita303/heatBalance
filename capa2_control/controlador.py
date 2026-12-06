from .validaciones import validar_hardware

from capa3_traduccion.traductor import (
    preparar_datos,
    reconstruir_resultado
)
from .validaciones import (
    validar_parametros,
    validar_sistema,
    validar_metodo
)

from capa4_metodo.capa4_calculo import (
    jacobi,
    gauss_seidel,
    sor,
    ssor
)


class Controlador:

    def __init__(self):

        self.metodos = {}

        self.registrar_metodo("jacobi", jacobi)
        self.registrar_metodo("gauss_seidel", gauss_seidel)
        self.registrar_metodo("sor", sor)
        self.registrar_metodo("ssor", ssor)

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
                f"El método {nombre} no está registrado."
            )

        # Construir la matriz aumentada
        M = [
            list(A[i]) + [B[i]]
            for i in range(len(A))
        ]

        funcion = self.metodos[nombre]

        argumentos = {
            "M": M,
            "tol": parametros["tolerancia"],
            "max_iter": parametros["iteraciones"]
        }

        if nombre in ["sor", "ssor"]:
            argumentos["omega"] = parametros["omega"]

        resultado = funcion(**argumentos)

        return resultado

    def resolver_hardware(
        self,
        temperatura_ambiente,
        uso_cpu,
        uso_gpu,
        metodo="gauss_seidel",
        tolerancia=0.000001,
        iteraciones=1000,
        omega=None
    ):

        # 1. Validar entradas
        hardware = validar_hardware(
            temperatura_ambiente,
            uso_cpu,
            uso_gpu
        )

        # 2. Solicitar sistema a la capa 3
        sistema = preparar_datos(**hardware)

        M = sistema["matriz_aumentada"]

        A = [fila[:-1] for fila in M]
        B = [fila[-1] for fila in M]

        # 3. Resolver sistema con la capa 4
        resultado = self.resolver(
            A=A,
            B=B,
            metodo=metodo,
            tolerancia=tolerancia,
            iteraciones=iteraciones,
            omega=omega
        )

        # 4. Interpretar resultados
        temperaturas = None

        if resultado["convergio"]:
            temperaturas = reconstruir_resultado(
                solucion=resultado["solucion"],
                variables=sistema["variables"],
                **hardware
            )

        # 5. Entregar respuesta
        return {
            "hardware": hardware,
            "sistema": sistema,
            "resultado_numerico": resultado,
            "temperaturas": temperaturas
        }
