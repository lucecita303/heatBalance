
import customtkinter as ctk

from capa1_interfaz.interfaz import InterfazThermoPC
from capa2_control.coordinador import Coordinador
from capa2_control.monitoreo import ControlMonitoreo


def main():

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")

    ventana = ctk.CTk()

    coordinador = Coordinador()
    monitoreo = ControlMonitoreo(ventana)

    interfaz = InterfazThermoPC(
        ventana,
        al_calcular=coordinador.calcular,
        al_leer_datos=coordinador.leer_datos,
        al_exportar=coordinador.exportar,
        al_guardar_grafica=coordinador.guardar_grafica,
        al_restablecer=coordinador.restablecer,
        al_monitoreo=monitoreo,
    )

    coordinador.conectar_interfaz(interfaz)

    def cerrar():
        try:
            monitoreo.cerrar_monitoreo()
        finally:
            ventana.destroy()

    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    ventana.mainloop()


if __name__ == "__main__":
    main()
