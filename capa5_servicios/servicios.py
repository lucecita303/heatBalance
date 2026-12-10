import csv
import os
from datetime import datetime


def exportar_csv(resultado, ruta_salida="resultados"):
    os.makedirs(ruta_salida, exist_ok=True)
    nombre = os.path.join(ruta_salida, "historial.csv")

    with open(nombre, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["iteracion", "T_CPU", "T_GPU", "error_max", "convergio"])

        for entrada in resultado["historial"]:
            writer.writerow([
                entrada["iteracion"],
                round(entrada["x_final"][0], 6),
                round(entrada["x_final"][1], 6),
                round(max(entrada["errores"]), 8),
                resultado["convergio"]
            ])

    return nombre


def exportar_txt(resultado, datos_entrada, ruta_salida="resultados"):
    os.makedirs(ruta_salida, exist_ok=True)
    nombre = os.path.join(ruta_salida, "reporte.txt")
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(nombre, "w", encoding="utf-8") as f:
        f.write("=" * 50 + "\n")
        f.write("REPORTE DE RESULTADOS — HEATBALANCE\n")
        f.write("=" * 50 + "\n")
        f.write(f"Fecha y hora        : {ahora}\n")
        f.write(f"Método              : {resultado['metodo']}\n")
        f.write("-" * 50 + "\n")
        f.write("PARÁMETROS DE ENTRADA\n")
        f.write(f"  Temperatura amb.  : {datos_entrada['temperatura_ambiente']} °C\n")
        f.write(f"  Uso CPU           : {datos_entrada['uso_cpu']} %\n")
        f.write(f"  Uso GPU           : {datos_entrada['uso_gpu']} %\n")
        f.write("-" * 50 + "\n")
        f.write("RESULTADOS\n")
        f.write(f"  T_CPU calculada   : {round(resultado['solucion'][0], 6)} °C\n")
        f.write(f"  T_GPU calculada   : {round(resultado['solucion'][1], 6)} °C\n")
        f.write(f"  Iteraciones       : {resultado['iteraciones']}\n")
        f.write(f"  Error final       : {resultado['error_final']}\n")
        f.write(f"  Convergió         : {'Sí' if resultado['convergio'] else 'No'}\n")
        f.write("-" * 50 + "\n")
        f.write("ALERTAS\n")
        t_cpu = resultado["solucion"][0]
        t_gpu = resultado["solucion"][1]
        f.write(f"  CPU               : {'⚠ TEMPERATURA CRÍTICA' if t_cpu > 85 else 'Normal'}\n")
        f.write(f"  GPU               : {'⚠ TEMPERATURA CRÍTICA' if t_gpu > 90 else 'Normal'}\n")
        f.write("=" * 50 + "\n")

    return nombre


def generar_grafica(resultado, ruta_salida="resultados", tolerancia=None):
    import matplotlib.pyplot as plt

    os.makedirs(ruta_salida, exist_ok=True)
    nombre = os.path.join(ruta_salida, "convergencia.png")

    iteraciones = [e["iteracion"] for e in resultado["historial"]]
    errores = [max(e["errores"]) for e in resultado["historial"]]

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.plot(iteraciones, errores, marker="o", linewidth=2,
            markersize=5, color="#1f77b4", label="Error máximo por iteración")

    if tolerancia is not None:
        ax.axhline(y=tolerancia, color="red", linestyle="--",
                   linewidth=1.5, label=f"Tolerancia: {tolerancia}")

    ax.set_yscale("log")
    ax.set_xlabel("Iteración", fontsize=12)
    ax.set_ylabel("Error máximo (%) — escala log", fontsize=12)
    ax.set_title(
        f"Convergencia — {resultado['metodo']}\n"
        f"Iteraciones: {resultado['iteraciones']}  |  "
        f"Error final: {resultado['error_final']:.2e}  |  "
        f"Convergió: {'Sí' if resultado['convergio'] else 'No'}",
        fontsize=11
    )
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(nombre, dpi=150)
    plt.close(fig)

    return nombre


def generar_grafica_comparacion(resultados, ruta_salida="resultados"):
    import matplotlib.pyplot as plt

    os.makedirs(ruta_salida, exist_ok=True)
    nombre = os.path.join(ruta_salida, "comparacion_metodos.png")

    fig, ax = plt.subplots(figsize=(9, 5))

    for nombre_metodo, resultado in resultados.items():
        if resultado["convergio"]:
            iteraciones = [e["iteracion"] for e in resultado["historial"]]
            errores = [max(e["errores"]) for e in resultado["historial"]]
            ax.plot(iteraciones, errores, marker="o", linewidth=2,
                    markersize=3, label=nombre_metodo)

    ax.set_xlabel("Iteración")
    ax.set_ylabel("Error máximo (%)")
    ax.set_title("Comparación de métodos numéricos")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(nombre, dpi=150)
    plt.close(fig)

    return nombre


def exportar_todo(resultado, datos_entrada, ruta_salida="resultados"):
    csv_path = exportar_csv(resultado, ruta_salida)
    txt_path = exportar_txt(resultado, datos_entrada, ruta_salida)
    grafica_path = generar_grafica(resultado, ruta_salida)

    return {
        "csv": csv_path,
        "txt": txt_path,
        "grafica": grafica_path
    }


if __name__ == "__main__":
    resultado_simulado = {
        "metodo": "gauss_seidel",
        "solucion": [60.383063, 73.538306],
        "iteraciones": 5,
        "error_final": 0.0000043,
        "convergio": True,
        "historial": [
            {"iteracion": 1, "x_inicial": [25.0, 25.0], "x_final": [54.5, 72.95], "errores": [54.128, 65.73]},
            {"iteracion": 2, "x_inicial": [54.5, 72.95], "x_final": [59.836, 73.4836], "errores": [8.919, 0.726]},
            {"iteracion": 3, "x_inicial": [59.836, 73.4836], "x_final": [60.3389, 73.5339], "errores": [0.834, 0.068]},
            {"iteracion": 4, "x_inicial": [60.3389, 73.5339], "x_final": [60.3827, 73.5381], "errores": [0.0726, 0.0057]},
            {"iteracion": 5, "x_inicial": [60.3827, 73.5381], "x_final": [60.383063, 73.538306], "errores": [0.000043, 0.0000036]},
        ]
    }

    datos_entrada_simulados = {
        "temperatura_ambiente": 25.0,
        "uso_cpu": 70.0,
        "uso_gpu": 90.0
    }

    print("=" * 50)
    print("PRUEBA DE CAPA 5 — SERVICIOS")
    print("=" * 50)

    rutas = exportar_todo(resultado_simulado, datos_entrada_simulados)

    for tipo, ruta in rutas.items():
        print(f"  {tipo}: {ruta}")

    print("\nArchivos generados correctamente.")