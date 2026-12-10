"""
CAPA 5 - Carga artificial de CPU para probar el modelo

Lanza procesos de Python en bucle (uno por hilo lógico, según el nivel) para
subir el uso del CPU y ver si la temperatura real cambia como predice el modelo.

Seguridad: la carga se apaga sola a los DURACION_MAX segundos, al cerrar la
aplicación y cuando la capa de control lo ordena (por ejemplo, por temperatura).
No existe carga artificial para la GPU.
"""

import atexit
import math
import os
import subprocess
import sys
import threading

NIVELES = {"ligera": 0.25, "media": 0.5, "maxima": 1.0}
DURACION_MAX = 180.0        # segundos


class EstresCPU:

    def __init__(self):
        self._procesos = []
        self._temporizador = None
        self._cerrojo = threading.Lock()
        atexit.register(self.detener)

    @property
    def activo(self):
        with self._cerrojo:
            return any(p.poll() is None for p in self._procesos)

    def iniciar(self, nivel="media", duracion_max=DURACION_MAX,
                al_terminar=None):
        """Enciende la carga. Devuelve el número de procesos lanzados
        (0 si ya había una carga en marcha)."""
        if nivel not in NIVELES:
            raise ValueError("Nivel de carga no válido.")

        with self._cerrojo:
            if any(p.poll() is None for p in self._procesos):
                return 0

            cantidad = max(1, math.ceil((os.cpu_count() or 2) * NIVELES[nivel]))
            extra = {}
            if os.name == "nt":
                extra["creationflags"] = (
                    subprocess.CREATE_NO_WINDOW
                    | subprocess.BELOW_NORMAL_PRIORITY_CLASS
                )
            try:
                for _ in range(cantidad):
                    self._procesos.append(subprocess.Popen(
                        [sys.executable, "-c", "while True: pass"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        **extra
                    ))
                self._temporizador = threading.Timer(
                    duracion_max, self._por_tiempo, args=(al_terminar,)
                )
                self._temporizador.daemon = True
                self._temporizador.start()
            except Exception:
                self._terminar_procesos(self._procesos)
                self._procesos = []
                self._temporizador = None
                raise
        return cantidad

    def _por_tiempo(self, al_terminar):
        self.detener()
        if al_terminar is not None:
            al_terminar("tiempo")

    def detener(self):
        with self._cerrojo:
            if self._temporizador is not None:
                self._temporizador.cancel()
                self._temporizador = None
            procesos, self._procesos = self._procesos, []
        self._terminar_procesos(procesos)

    @staticmethod
    def _terminar_procesos(procesos):
        for p in procesos:
            try:
                p.kill()
            except Exception:
                pass
        for p in procesos:
            try:
                p.wait(timeout=2)
            except Exception:
                pass
