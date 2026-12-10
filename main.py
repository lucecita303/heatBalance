
import customtkinter as ctk

from capa1_interfaz.interfaz import InterfazThermoPC
from capa2_control.coordinador import Coordinador


def main():

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")

    ventana = ctk.CTk()

    coordinador = Coordinador()

    interfaz = InterfazThermoPC(
        ventana,
        al_calcular=coordinador.calcular,
        al_leer_datos=coordinador.leer_datos,
        al_exportar=coordinador.exportar,
        al_guardar_grafica=coordinador.guardar_grafica,
        al_restablecer=coordinador.restablecer
    )

    coordinador.conectar_interfaz(interfaz)

    ventana.mainloop()


if __name__ == "__main__":
    main()
