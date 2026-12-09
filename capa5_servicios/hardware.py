
import json
import platform
import shutil
import subprocess
from collections import defaultdict

import psutil

try:
    import pynvml
except ImportError:
    pynvml = None

try:
    from capa5_servicios.sensores import LectorTemperaturas
except ImportError:                 # al ejecutar este archivo directamente
    from sensores import LectorTemperaturas


def obtener_uso_cpu():
    """Obtiene el porcentaje de utilización de la CPU."""
    return round(psutil.cpu_percent(interval=1), 2)


def _limitar(valor):
    return round(min(100.0, max(0.0, float(valor))), 2)


def _uso_gpu_pynvml():
    """Uso de GPU NVIDIA mediante pynvml (opcional: pip install nvidia-ml-py)."""
    if pynvml is None:
        return None
    try:
        pynvml.nvmlInit()
        try:
            n = pynvml.nvmlDeviceGetCount()
            usos = [
                pynvml.nvmlDeviceGetUtilizationRates(
                    pynvml.nvmlDeviceGetHandleByIndex(i)
                ).gpu
                for i in range(n)
            ]
        finally:
            pynvml.nvmlShutdown()
        return _limitar(max(usos)) if usos else None
    except Exception:
        return None


def _uso_gpu_nvidia_smi():
    """Uso de GPU NVIDIA mediante nvidia-smi (viene con el driver)."""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    extra = {}
    if platform.system() == "Windows":
        extra["creationflags"] = subprocess.CREATE_NO_WINDOW
    try:
        salida = subprocess.run(
            [exe, "--query-gpu=utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, check=True, **extra
        ).stdout
        usos = [float(l.strip()) for l in salida.splitlines() if l.strip()]
        return _limitar(max(usos)) if usos else None
    except (subprocess.SubprocessError, OSError, ValueError):
        return None


def _uso_gpu_contadores_windows():
    """Estima la utilización de la GPU mediante los contadores de Windows."""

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


def obtener_uso_gpu():
    """Uso de GPU: pynvml -> nvidia-smi -> contadores de Windows."""
    for fuente in (_uso_gpu_pynvml,
                   _uso_gpu_nvidia_smi,
                   _uso_gpu_contadores_windows):
        uso = fuente()
        if uso is not None:
            return uso
    return None


def leer_hardware():
    """Obtiene los datos disponibles del computador."""

    return {
        "uso_cpu": obtener_uso_cpu(),
        "uso_gpu": obtener_uso_gpu(),
        "temperatura_ambiente": None
    }


_LECTOR_TEMPERATURAS = LectorTemperaturas()


def leer_lectura_completa():
    """Uso de CPU/GPU y temperaturas reales (las que estén disponibles)."""
    datos = leer_hardware()
    datos.update(_LECTOR_TEMPERATURAS.leer())
    return datos


if __name__ == "__main__":

    datos = leer_hardware()

    print("=== MONITOREO DEL HARDWARE ===")
    print("Uso de CPU:", datos["uso_cpu"], "%")

    if datos["uso_gpu"] is not None:
        print("Uso de GPU:", datos["uso_gpu"], "%")
    else:
        print("Uso de GPU: No disponible")

    print("Temperatura ambiente: Entrada manual")

    extra = _LECTOR_TEMPERATURAS.leer()
    print("Temp. real CPU:", extra["temp_cpu"], "|", extra["fuente_temp_cpu"] or extra["ayuda_temp"])
    print("Temp. real GPU:", extra["temp_gpu"], "|", extra["fuente_temp_gpu"] or "no disponible")
