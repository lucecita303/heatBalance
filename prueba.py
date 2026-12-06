from capa2_control import Controlador


# Función simulada, únicamente para pruebas
def jacobi_prueba(A, B, tolerancia, iteraciones):

    print("Ejecutando Jacobi...")
    print("Matriz:", A)
    print("Vector:", B)
    print("Tolerancia:", tolerancia)
    print("Iteraciones:", iteraciones)

    return {
        "solucion": [10, 20],
        "iteraciones": 15,
        "convergencia": True
    }


controlador = Controlador()

controlador.registrar_metodo(
    "jacobi", jacobi_prueba
)

A = [
    [4, -1],
    [-1, 4]
]

B = [30, 40]

try:

    resultado = controlador.resolver(
        A,
        B,
        metodo="Jacobi",
        tolerancia=0.0001,
        iteraciones=1000
    )

    print("\nResultado final:")
    print(resultado)

except (ValueError, NotImplementedError) as error:
    print("ERROR:", error)