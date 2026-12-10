
import json
import platform
import subprocess
from collections import defaultdict

import psutil


def obtener_uso_cpu():
    """Obtiene el porcentaje de utilización de la CPU."""
    return round(psutil.cpu_percent(interval=1), 2)


def obtener_uso_gpu():
    """Estima la utilización de la GPU mediante Windows."""

    if platform.system() != "Windows":
        return None

    comando = (
        "Get-CimInstance "
        "Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine "
        "-ErrorAction Stop | "
        "Select-Object Name, UtilizationPercentage | "
        "ConvertTo-Json -Compress"
    )

    try:
        proceso = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                comando
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        salida = proceso.stdout.strip()

        if not salida:
            return None

        datos = json.loads(salida)

        if isinstance(datos, dict):
            datos = [datos]

        motores = defaultdict(float)

        for dato in datos:
            nombre = dato["Name"]
            porcentaje = float(dato["UtilizationPercentage"])

            # Eliminar el identificador del proceso.
            motor = nombre.split("_", 2)[2]

            motores[motor] += porcentaje

        if not motores:
            return None

        uso_gpu = max(motores.values())

        return round(min(100.0, max(0.0, uso_gpu)), 2)

    except (
        subprocess.SubprocessError,
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError
    ):
        return None


def leer_hardware():
    """Obtiene los datos disponibles del computador."""

    return {
        "uso_cpu": obtener_uso_cpu(),
        "uso_gpu": obtener_uso_gpu(),
        "temperatura_ambiente": None
    }


if __name__ == "__main__":

    datos = leer_hardware()

    print("=== MONITOREO DEL HARDWARE ===")
    print("Uso de CPU:", datos["uso_cpu"], "%")

    if datos["uso_gpu"] is not None:
        print("Uso de GPU:", datos["uso_gpu"], "%")
    else:
        print("Uso de GPU: No disponible")

    print("Temperatura ambiente: Entrada manual")
