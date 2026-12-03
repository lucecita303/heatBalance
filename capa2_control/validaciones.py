import math

def validar_tolerancia(tolerancia):
    if isinstance(tolerancia, bool) or not isinstance(tolerancia, (int, float)):
        raise ValueError("La tolerancia debe ser numérica.")

    if not math.isfinite(tolerancia):
        raise ValueError("La tolerancia debe ser finita.")

    if not 0 < tolerancia < 1:
        raise ValueError("La tolerancia debe estar entre 0 y 1.")

    return float(tolerancia)
def validar_iteraciones(iteraciones):
    if isinstance(iteraciones, bool) or not isinstance(iteraciones, int):
        raise ValueError("Las iteraciones deben ser un número entero.")

    if iteraciones <= 0:
        raise ValueError("Las iteraciones deben ser mayores que cero.")

    return iteraciones
def validar_omega(omega):
    if isinstance(omega, bool) or not isinstance(omega, (int, float)):
        raise ValueError("Omega debe ser numérico.")

    if not math.isfinite(omega):
        raise ValueError("Omega debe ser finito.")

    if not 0 < omega < 2:
        raise ValueError("Omega debe estar entre 0 y 2.")

    return float(omega)
def validar_metodo(metodo):
    metodos_permitidos = [
        "jacobi",
        "gauss_seidel",
        "sor",
        "ssor"
    ]

    if not isinstance(metodo, str):
        raise ValueError("El método debe ser un texto.")

    metodo = metodo.strip().lower()
    metodo = metodo.replace("-", "_").replace(" ", "_")

    if metodo not in metodos_permitidos:
        raise ValueError("El método seleccionado no es válido.")

    return metodo
def validar_parametros(metodo, tolerancia, iteraciones, omega=None):

    metodo = validar_metodo(metodo)
    tolerancia = validar_tolerancia(tolerancia)
    iteraciones = validar_iteraciones(iteraciones)

    if metodo in ["sor", "ssor"]:
        omega = validar_omega(omega)
    else:
        omega = None

    return {
        "metodo": metodo,
        "tolerancia": tolerancia,
        "iteraciones": iteraciones,
        "omega": omega
    }
def validar_matriz(A):

    if not isinstance(A, (list, tuple)) or len(A) == 0:
        raise ValueError("La matriz A no puede estar vacía.")

    n = len(A)

    for fila in A:

        if not isinstance(fila, (list, tuple)):
            raise ValueError("La matriz contiene filas inválidas.")

        if len(fila) != n:
            raise ValueError("La matriz A debe ser cuadrada.")

        for valor in fila:

            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                raise ValueError("La matriz debe contener números.")

            if not math.isfinite(valor):
                raise ValueError("La matriz contiene valores no finitos.")

    for i in range(n):

        if A[i][i] == 0:
            raise ValueError("La diagonal principal contiene ceros.")

    return A
def validar_vector(B, n):

    if not isinstance(B, (list, tuple)):
        raise ValueError("B debe ser un vector.")

    if len(B) != n:
        raise ValueError("Las dimensiones de A y B no coinciden.")

    for valor in B:

        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError("El vector B debe contener números.")

        if not math.isfinite(valor):
            raise ValueError("El vector contiene valores no finitos.")

    return B
def validar_sistema(A, B):

    A = validar_matriz(A)
    B = validar_vector(B, len(A))

    return A, B