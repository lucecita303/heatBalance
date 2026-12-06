"""
DEMO de la capa 1 (solo para probar la interfaz).

Conecta la interfaz a funciones de ejemplo que simulan lo que hara la capa 2.
NO forma parte de la entrega final: la logica real vive en las capas 2 a 5.

Ejecutar:  python capa1_interfaz/demo_interfaz.py
"""

import time

import customtkinter as ctk

try:
    from interfaz import InterfazThermoPC
except ImportError:                       # al ejecutarlo desde la raiz como paquete
    from capa1_interfaz.interfaz import InterfazThermoPC


def _numero(texto, nombre):
    try:
        return float(texto.replace(",", "."))
    except ValueError:
        raise ValueError(f"'{nombre}' debe ser un número.")


def calcular_demo(parametros):
    """Simula capa 2 + capa 3 + capa 4 (modelo de ejemplo, Gauss-Seidel)."""
    uso_cpu = _numero(parametros["uso_cpu"], "Uso de CPU")
    uso_gpu = _numero(parametros["uso_gpu"], "Uso de GPU")
    amb = _numero(parametros["temp_ambiente"], "Temperatura ambiente")
    tol = _numero(parametros["tolerancia"], "Tolerancia")
    max_iter = int(_numero(parametros["max_iter"], "Máximo de iteraciones"))

    if not (0 <= uso_cpu <= 100 and 0 <= uso_gpu <= 100):
        raise ValueError("Los porcentajes de CPU y GPU deben estar entre 0 y 100.")
    if tol <= 0:
        raise ValueError("La tolerancia debe ser mayor que cero.")
    if not 1 <= max_iter <= 100000:
        raise ValueError("El máximo de iteraciones debe estar entre 1 y 100000.")

    # Sistema A·X = B (mismo modelo de la capa 3)
    matriz = [[1.00, -0.08, amb * 0.92 + 0.45 * uso_cpu],
              [-0.10, 1.00, amb * 0.90 + 0.50 * uso_gpu]]

    inicio = time.perf_counter()
    cpu = gpu = amb
    historial, convergio = [], False
    for k in range(1, max_iter + 1):
        cpu_ant, gpu_ant = cpu, gpu
        cpu = (matriz[0][2] - matriz[0][1] * gpu) / matriz[0][0]
        gpu = (matriz[1][2] - matriz[1][0] * cpu) / matriz[1][1]
        e_cpu = abs(cpu - cpu_ant) / max(abs(cpu), 1e-12) * 100
        e_gpu = abs(gpu - gpu_ant) / max(abs(gpu), 1e-12) * 100
        historial.append((k, cpu, gpu, e_cpu, e_gpu, max(e_cpu, e_gpu)))
        if max(e_cpu, e_gpu) <= tol:
            convergio = True
            break
    tiempo = time.perf_counter() - inicio

    alerta_cpu, alerta_gpu = cpu > 85, gpu > 90
    ui.mostrar_resultado(
        t_cpu=cpu, t_gpu=gpu, historial=historial, convergio=convergio,
        tiempo=tiempo, tolerancia=tol, matriz=matriz,
        alerta_cpu=alerta_cpu, alerta_gpu=alerta_gpu,
        mensaje_cpu="TEMPERATURA CRÍTICA EN CPU" if alerta_cpu else "CPU en rango normal",
        mensaje_gpu="TEMPERATURA CRÍTICA EN GPU" if alerta_gpu else "GPU en rango normal",
        advertencia="" if convergio else
        "No se alcanzó la tolerancia dentro del máximo de iteraciones.")


def leer_datos_demo():
    # Ejemplo: el equipo entrega CPU y GPU, pero NO la temperatura ambiente
    ui.establecer_datos_equipo(uso_cpu=70.0, uso_gpu=90.0, temp_ambiente=None)


def exportar_demo():
    ui.mostrar_info("Demo: aquí la capa 5 exportaría el historial a CSV / TXT.")


def guardar_grafica_demo():
    ui.mostrar_info("Demo: aquí la capa 5 guardaría la gráfica como imagen.")


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    ventana = ctk.CTk()
    ui = InterfazThermoPC(
        ventana,
        al_calcular=calcular_demo,
        al_leer_datos=leer_datos_demo,
        al_exportar=exportar_demo,
        al_guardar_grafica=guardar_grafica_demo,
    )
    ventana.mainloop()
