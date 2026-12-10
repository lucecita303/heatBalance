"""
CAPA 1 - Interfaz grafica de usuario (ThermoPC)

Requiere:  pip install customtkinter

Esta capa SOLO contiene codigo visual. No calcula nada, no lee el equipo y no
importa ninguna otra capa. La capa 2 (control) la conecta pasando funciones
al crearla y llamando a sus metodos publicos:

    ui = InterfazThermoPC(root,
                          al_calcular=...,         # recibe un dict con los parametros (texto)
                          al_leer_datos=...,       # sin argumentos
                          al_exportar=...,         # sin argumentos
                          al_guardar_grafica=...,  # sin argumentos
                          al_restablecer=...)      # sin argumentos (opcional)

Metodos publicos para que el controlador actualice la pantalla:

    ui.obtener_parametros()          -> dict con el texto de los campos
    ui.establecer_datos_equipo(uso_cpu, uso_gpu, temp_ambiente)   (None = no disponible)
    ui.mostrar_resultado(...)        -> ver la firma mas abajo
    ui.mostrar_error(mensaje)        -> ventana de error
    ui.mostrar_info(mensaje)         -> ventana informativa
    ui.limpiar_resultado()           -> deja la pantalla sin resultados

La VALIDACION de los parametros (tolerancia, iteraciones, rangos) la hace la
capa 2; esta capa entrega los valores tal como los escribio el usuario.
"""

import math
import tkinter as tk
from tkinter import ttk, messagebox

import customtkinter as ctk

# ----------------------------------------------------------------- paletas
TEMAS = {
    "oscuro": {
        "bg": "#0d1117", "panel": "#151b23", "panel2": "#1b2330",
        "borde": "#273142", "texto": "#e6edf3", "apagado": "#8b98a9",
        "acento": "#4c8dff", "cpu": "#58a6ff", "gpu": "#f0883e",
        "verde": "#3fb950", "ambar": "#d29922", "rojo": "#f85149",
        "entrada": "#0f141b", "pista": "#252f3d", "rejilla": "#212a38",
        "rejilla2": "#1a2230", "fila_par": "#18202b", "hover_sec": "#243044",
        "hover_acento": "#6aa0ff", "texto_acento": "#ffffff",
        "seleccion": "#1f3a5f",
    },
    "claro": {
        "bg": "#f3f5f9", "panel": "#ffffff", "panel2": "#f0f3f8",
        "borde": "#dbe1ea", "texto": "#1b2433", "apagado": "#647388",
        "acento": "#2563eb", "cpu": "#2563eb", "gpu": "#d9640d",
        "verde": "#1a7f4b", "ambar": "#9a6700", "rojo": "#cf222e",
        "entrada": "#f7f9fc", "pista": "#e3e8f0", "rejilla": "#e8edf4",
        "rejilla2": "#f1f4f9", "fila_par": "#f7f9fc", "hover_sec": "#e2e8f2",
        "hover_acento": "#1d4ed8", "texto_acento": "#ffffff",
        "seleccion": "#dbe7fb",
    },
}
C = dict(TEMAS["oscuro"])          # paleta activa

FUENTE = "Segoe UI"
MONO = "Consolas"

VALORES_INICIALES = {
    "uso_cpu": "70", "uso_gpu": "90", "temp_ambiente": "25",
    "tolerancia": "0.01", "max_iter": "100",
}


def mezclar(c1, c2, t):
    """Mezcla dos colores hex (t=0 -> c1, t=1 -> c2). Sirve para tintes suaves."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(x * (1 - t) + y * t) for x, y in zip(a, b))


def fuente(size, peso="normal", familia=FUENTE):
    return ctk.CTkFont(family=familia, size=size, weight=peso)


def tarjeta(parent):
    return ctk.CTkFrame(parent, fg_color=C["panel"], corner_radius=12,
                        border_width=1, border_color=C["borde"])


def texto_sistema(matriz, variables):
    """Devuelve (ecuaciones, matriz_aumentada) como texto para mostrar."""
    ecuaciones, filas = [], []
    for fila in matriz:
        n = len(fila) - 1
        terminos = " ".join(f"{fila[j]:+.4f}·{variables[j]}" for j in range(n))
        ecuaciones.append(f"{terminos} = {fila[n]:.4f}")
        coefs = "  ".join(f"{fila[j]:8.4f}" for j in range(n))
        filas.append(f"[ {coefs} | {fila[n]:8.4f} ]")
    return "\n".join(ecuaciones), "\n".join(filas)


class InterfazThermoPC:
    def __init__(self, root, al_calcular=None, al_leer_datos=None,
                 al_exportar=None, al_guardar_grafica=None, al_restablecer=None,
                 al_monitoreo=None):
        self.root = root
        self._monitoreo = al_monitoreo          # objeto de la capa 2 (monitoreo en vivo)
        self._ventana_monitoreo = None
        self._al_calcular = al_calcular
        self._al_leer_datos = al_leer_datos
        self._al_exportar = al_exportar
        self._al_guardar_grafica = al_guardar_grafica
        self._al_restablecer = al_restablecer

        # Estado que sobrevive al cambio de tema
        self.modo = "oscuro"
        self._valores = dict(VALORES_INICIALES)
        self._resultado = None
        self._lectura = ("Sin lectura todavía", None)   # (texto, ok)
        self._abiertos = {"datos": False, "params": False}   # menús plegables
        self._secciones = {}

        self._entradas = {}
        self.pagina = None

        root.title("ThermoPC")
        root.geometry("1320x860")
        root.minsize(1100, 720)
        self._construir()

    # ================================================== API PARA EL CONTROLADOR
    def obtener_parametros(self):
        """Devuelve el texto de cada campo (sin validar)."""
        return {k: e.get().strip() for k, e in self._entradas.items()}

    def establecer_datos_equipo(self, uso_cpu, uso_gpu, temp_ambiente):
        """Llena los campos con los datos leidos del equipo. None = no disponible."""
        datos = {"uso_cpu": uso_cpu, "uso_gpu": uso_gpu, "temp_ambiente": temp_ambiente}
        nombres = {"uso_cpu": "uso de CPU", "uso_gpu": "uso de GPU",
                   "temp_ambiente": "temperatura ambiente"}
        faltan = []
        for clave, valor in datos.items():
            self._valores[clave] = "" if valor is None else f"{valor:g}"
            if valor is None:
                faltan.append(nombres[clave])
        self._poner_entradas()
        if faltan:
            self._abrir_seccion("datos")      # el campo vacío debe quedar a la vista
            self.mostrar_estado_lectura(
                "No disponible: " + ", ".join(faltan) + ". Escríbelo a mano.", False)
        else:
            self.mostrar_estado_lectura("Datos leídos del equipo", True)

    def mostrar_estado_lectura(self, texto, ok=True):
        self._lectura = (texto, ok)
        self._pintar_lectura()

    def mostrar_resultado(self, t_cpu, t_gpu, historial, convergio, tiempo=None,
                          tolerancia=None, matriz=None, variables=None,
                          alerta_cpu=False, alerta_gpu=False,
                          mensaje_cpu="", mensaje_gpu="", advertencia=""):
        """
        Muestra el resultado de un calculo.

        historial: lista de filas (iteracion, t_cpu, t_gpu, error_cpu, error_gpu,
                   error_max); los errores en porcentaje.
        matriz:    matriz aumentada [[a11, a12, b1], [a21, a22, b2]] (opcional).
        """
        self._resultado = {
            "t_cpu": t_cpu, "t_gpu": t_gpu, "historial": list(historial),
            "convergio": convergio, "tiempo": tiempo, "tolerancia": tolerancia,
            "matriz": matriz, "variables": variables or ["T_CPU", "T_GPU"],
            "alerta_cpu": alerta_cpu, "alerta_gpu": alerta_gpu,
            "mensaje_cpu": mensaje_cpu, "mensaje_gpu": mensaje_gpu,
            "advertencia": advertencia,
        }
        self._pintar_resultado()

    def limpiar_resultado(self):
        self._resultado = None
        self._pintar_resultado()

    def mostrar_error(self, mensaje, titulo="Datos no válidos"):
        messagebox.showerror(titulo, mensaje, parent=self.root)

    def mostrar_info(self, mensaje, titulo="ThermoPC"):
        messagebox.showinfo(titulo, mensaje, parent=self.root)

    # ======================================================= ACCIONES INTERNAS
    def _llamar(self, funcion, *args):
        if funcion is None:
            self.mostrar_error("Esta acción aún no está conectada a la capa de control.",
                               "Sin conexión")
            return
        try:
            funcion(*args)
        except Exception as exc:   # el controlador no debe tumbar la ventana
            self.mostrar_error(f"Ocurrió un error: {exc}", "Error")

    def _accion_calcular(self):
        self._llamar(self._al_calcular, self.obtener_parametros())

    def _abrir_monitoreo(self):
        if self._monitoreo is None:
            self.mostrar_error("El monitoreo aún no está conectado a la capa de control.",
                               "Sin conexión")
            return
        ventana = self._ventana_monitoreo
        try:
            if ventana is not None and ventana.winfo_exists():
                ventana.deiconify()
                ventana.lift()
                ventana.focus_force()
                return
        except Exception:
            pass
        from capa1_interfaz.monitoreo import VentanaMonitoreo
        ambiente = self._entradas["temp_ambiente"].get().strip() \
            if "temp_ambiente" in self._entradas else ""
        try:
            self._ventana_monitoreo = VentanaMonitoreo(
                self.root, self._monitoreo, ambiente or "25")
        except Exception as exc:
            self.mostrar_error(f"No se pudo abrir el monitoreo: {exc}", "Error")

    def _accion_restablecer(self):
        self._valores = dict(VALORES_INICIALES)
        self._poner_entradas()
        self.mostrar_estado_lectura("Sin lectura todavía", None)
        self.limpiar_resultado()
        if self._al_restablecer is not None:
            self._llamar(self._al_restablecer)

    def _poner_entradas(self):
        for clave, entrada in self._entradas.items():
            entrada.delete(0, "end")
            entrada.insert(0, self._valores.get(clave, ""))

    # ------------------------------------------------------- tema claro/oscuro
    def _al_elegir_tema(self, etiqueta):
        modo = "claro" if etiqueta == "Claro" else "oscuro"
        if modo != self.modo:
            # Se reconstruye despues de que termine el evento del boton
            self.root.after(10, lambda: self._aplicar_tema(modo))

    def _aplicar_tema(self, modo):
        if self._entradas:
            self._valores.update(self.obtener_parametros())
        self.modo = modo
        C.clear()
        C.update(TEMAS[modo])
        ctk.set_appearance_mode("light" if modo == "claro" else "dark")
        self._construir()

    # ================================================================ CONSTRUCCION
    def _construir(self):
        """(Re)crea toda la pantalla con la paleta activa."""
        if self.pagina is not None:
            self.pagina.destroy()
        self._entradas = {}
        self._secciones = {}
        self.root.configure(fg_color=C["bg"])
        self._estilo_tabla()

        self.pagina = ctk.CTkScrollableFrame(
            self.root, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["borde"],
            scrollbar_button_hover_color=C["apagado"])
        self.pagina.pack(fill="both", expand=True)
        pagina = self.pagina

        self._encabezado(pagina)

        cuerpo = ctk.CTkFrame(pagina, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=32)
        cuerpo.grid_columnconfigure(0, weight=0, minsize=330)
        cuerpo.grid_columnconfigure(1, weight=1)

        lateral = ctk.CTkFrame(cuerpo, fg_color="transparent")
        lateral.grid(row=0, column=0, sticky="new", padx=(0, 20))
        principal = ctk.CTkFrame(cuerpo, fg_color="transparent")
        principal.grid(row=0, column=1, sticky="nsew")

        self._panel_acciones(lateral)      # botones siempre visibles
        self._panel_datos(lateral)         # menú plegable
        self._panel_parametros(lateral)    # menú plegable
        self._panel_resumen(lateral)       # medidores CPU/GPU + resumen

        self._zona_avisos(principal)
        self._grafica(principal)           # primera vista: la gráfica
        self._historial(principal)         # tabla debajo de la gráfica
        self._tarjeta_sistema(principal)   # sistema de ecuaciones al final

        ctk.CTkLabel(
            pagina,
            text="Nota del modelo: coeficientes ilustrativos, no calibrados con "
                 "mediciones reales del equipo.",
            font=fuente(11), text_color=C["apagado"],
        ).pack(anchor="w", padx=36, pady=(2, 24))

        self._pintar_lectura()
        self._pintar_resultado()

    def _estilo_tabla(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Pro.Treeview", background=C["panel"],
                    fieldbackground=C["panel"], foreground=C["texto"],
                    rowheight=30, borderwidth=0, font=(MONO, 10))
        s.configure("Pro.Treeview.Heading", background=C["panel2"],
                    foreground=C["apagado"], font=(FUENTE, 10, "bold"),
                    relief="flat", padding=8)
        s.map("Pro.Treeview", background=[("selected", C["seleccion"])],
              foreground=[("selected", C["texto"])])
        s.map("Pro.Treeview.Heading", background=[("active", C["panel2"])])

    # --------------------------------------------------------- encabezado
    def _encabezado(self, parent):
        cab = ctk.CTkFrame(parent, fg_color="transparent")
        cab.pack(fill="x", padx=36, pady=(26, 14))

        izq = ctk.CTkFrame(cab, fg_color="transparent")
        izq.pack(side="left")
        ctk.CTkLabel(izq, text="ThermoPC", font=fuente(26, "bold"),
                     text_color=C["texto"]).pack(anchor="w")
        ctk.CTkLabel(izq, text="Estimación de temperaturas de equilibrio de CPU y GPU "
                               "· Método de Gauss-Seidel",
                     font=fuente(13), text_color=C["apagado"]).pack(anchor="w")

        selector = ctk.CTkSegmentedButton(
            cab, values=["Oscuro", "Claro"], command=self._al_elegir_tema,
            height=32, corner_radius=8, font=fuente(12, "bold"),
            fg_color=C["panel2"], selected_color=C["acento"],
            selected_hover_color=C["hover_acento"],
            unselected_color=C["panel2"], unselected_hover_color=C["hover_sec"],
            text_color=C["texto"])
        selector.set("Claro" if self.modo == "claro" else "Oscuro")
        selector.pack(side="right")
        ctk.CTkLabel(cab, text="Tema", font=fuente(12),
                     text_color=C["apagado"]).pack(side="right", padx=(0, 10))

        ctk.CTkFrame(parent, height=1, fg_color=C["borde"], corner_radius=0
                     ).pack(fill="x", padx=36, pady=(0, 22))

    # ------------------------------------------------------- helpers de texto
    def _cabecera(self, parent, titulo, subtitulo=None, pad=(18, 0)):
        """Titulo de tarjeta; devuelve el frame para poder agregar botones a la derecha."""
        cab = ctk.CTkFrame(parent, fg_color="transparent")
        cab.pack(fill="x", padx=20, pady=(16, 10))
        textos = ctk.CTkFrame(cab, fg_color="transparent")
        textos.pack(side="left")
        ctk.CTkLabel(textos, text=titulo, font=fuente(14, "bold"),
                     text_color=C["texto"]).pack(anchor="w")
        if subtitulo:
            ctk.CTkLabel(textos, text=subtitulo, font=fuente(11),
                         text_color=C["apagado"]).pack(anchor="w")
        return cab

    def _boton_secundario(self, parent, texto, comando, ancho=140):
        return ctk.CTkButton(parent, text=texto, width=ancho, height=30,
                             corner_radius=8, fg_color=C["panel2"],
                             hover_color=C["hover_sec"], text_color=C["texto"],
                             border_width=1, border_color=C["borde"],
                             font=fuente(12, "bold"), command=comando)

    def _aviso(self, parent):
        """Franja de aviso con texto de varias lineas. Devuelve (marco, etiqueta)."""
        marco = ctk.CTkFrame(parent, corner_radius=10, border_width=1)
        etiqueta = tk.Label(marco, text="", font=(FUENTE, 11, "bold"), justify="left",
                            anchor="w", wraplength=760, padx=14, pady=11)
        etiqueta.pack(fill="x")
        return marco, etiqueta

    @staticmethod
    def _tinte_aviso(marco, etiqueta, color, texto):
        fondo = mezclar(color, C["bg"], 0.90)
        marco.configure(fg_color=fondo, border_color=mezclar(color, C["bg"], 0.60))
        etiqueta.configure(text=texto, fg=color, bg=fondo)

    # ------------------------------------------------------- panel lateral
    def _campo(self, parent, etiqueta, clave, unidad):
        fila = ctk.CTkFrame(parent, fg_color="transparent")
        fila.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(fila, text=etiqueta, font=fuente(13),
                     text_color=C["texto"]).pack(side="left")
        ctk.CTkLabel(fila, text=unidad, font=fuente(12), text_color=C["apagado"],
                     width=26).pack(side="right")
        ent = ctk.CTkEntry(fila, width=92, height=32, corner_radius=8,
                           fg_color=C["entrada"], border_color=C["borde"],
                           text_color=C["texto"], justify="right", font=fuente(13))
        ent.insert(0, self._valores.get(clave, ""))
        ent.pack(side="right", padx=(0, 6))
        self._entradas[clave] = ent

    def _panel_acciones(self, parent):
        """Botones principales: siempre visibles, fuera de los menús plegables."""
        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        self._cabecera(card, "Acciones")

        ctk.CTkButton(card, text="Leer datos del equipo", height=38,
                      corner_radius=8, fg_color="transparent", border_width=1,
                      border_color=C["acento"], text_color=C["acento"],
                      hover_color=C["hover_sec"], font=fuente(13, "bold"),
                      command=lambda: self._llamar(self._al_leer_datos)
                      ).pack(fill="x", padx=20, pady=(0, 4))

        self.lbl_lectura = tk.Label(card, text="", bg=C["panel"], fg=C["apagado"],
                                    font=(FUENTE, 10), justify="left", anchor="w",
                                    wraplength=280)
        self.lbl_lectura.pack(fill="x", padx=20, pady=(2, 8))

        ctk.CTkButton(card, text="Calcular equilibrio", height=42, corner_radius=8,
                      fg_color=C["acento"], hover_color=C["hover_acento"],
                      text_color=C["texto_acento"], font=fuente(14, "bold"),
                      command=self._accion_calcular
                      ).pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkButton(card, text="Monitoreo en vivo", height=38, corner_radius=8,
                      fg_color="transparent", border_width=1,
                      border_color=C["acento"], text_color=C["acento"],
                      hover_color=C["hover_sec"], font=fuente(13, "bold"),
                      command=self._abrir_monitoreo
                      ).pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkButton(card, text="Restablecer", height=36, corner_radius=8,
                      fg_color="transparent", hover_color=C["hover_sec"],
                      text_color=C["apagado"], border_width=1,
                      border_color=C["borde"], font=fuente(13, "bold"),
                      command=self._accion_restablecer
                      ).pack(fill="x", padx=20, pady=(0, 20))

    def _seccion_plegable(self, parent, clave, titulo, subtitulo):
        """Tarjeta con encabezado clicable. Devuelve el frame del contenido."""
        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        boton = ctk.CTkButton(
            card, text="", height=44, corner_radius=10, anchor="w",
            fg_color="transparent", hover_color=C["hover_sec"],
            text_color=C["texto"], font=fuente(14, "bold"),
            command=lambda: self._alternar_seccion(clave))
        boton.pack(fill="x", padx=6, pady=6)
        cuerpo = ctk.CTkFrame(card, fg_color="transparent")
        ctk.CTkLabel(cuerpo, text=subtitulo, font=fuente(11),
                     text_color=C["apagado"]).pack(anchor="w", padx=20, pady=(0, 6))
        self._secciones[clave] = (boton, cuerpo, titulo)
        self._pintar_seccion(clave)
        return cuerpo

    def _pintar_seccion(self, clave):
        boton, cuerpo, titulo = self._secciones[clave]
        abierto = self._abiertos[clave]
        boton.configure(text=f"{'▾' if abierto else '▸'}   {titulo}")
        if abierto:
            cuerpo.pack(fill="x", pady=(0, 12))
        else:
            cuerpo.pack_forget()

    def _alternar_seccion(self, clave):
        self._abiertos[clave] = not self._abiertos[clave]
        self._pintar_seccion(clave)

    def _abrir_seccion(self, clave):
        self._abiertos[clave] = True
        if clave in self._secciones:
            self._pintar_seccion(clave)

    def _panel_datos(self, parent):
        cuerpo = self._seccion_plegable(
            parent, "datos", "Datos del equipo",
            "Se leen del computador o se escriben a mano")
        self._campo(cuerpo, "Uso de CPU", "uso_cpu", "%")
        self._campo(cuerpo, "Uso de GPU", "uso_gpu", "%")
        self._campo(cuerpo, "Temp. ambiente", "temp_ambiente", "°C")

    def _panel_parametros(self, parent):
        cuerpo = self._seccion_plegable(
            parent, "params", "Parámetros del método",
            "Criterios de parada de la iteración")
        self._campo(cuerpo, "Tolerancia", "tolerancia", "%")
        self._campo(cuerpo, "Máx. iteraciones", "max_iter", "")

    # ------------------------------------------------------ zona principal
    def _zona_avisos(self, parent):
        zona = ctk.CTkFrame(parent, fg_color="transparent")
        zona.pack(fill="x", pady=(0, 16))
        self.banner_marco, self.banner_txt = self._aviso(zona)
        self.banner_marco.pack(fill="x")
        # La advertencia (dominancia diagonal, etc.) solo se muestra si hay mensaje
        self.adv_marco, self.adv_txt = self._aviso(zona)

    def _panel_resumen(self, parent):
        """Medidores CPU/GPU y datos de la corrida, apilados en la columna izquierda."""
        self._med = {}
        for nombre in ("CPU", "GPU"):
            card = tarjeta(parent)
            card.pack(fill="x", pady=(0, 16))
            ctk.CTkLabel(card, text=f"Temperatura {nombre}", font=fuente(13, "bold"),
                         text_color=C["texto"]).pack(anchor="w", padx=16, pady=(10, 0))
            ctk.CTkLabel(card, text="En el punto de equilibrio", font=fuente(10),
                         text_color=C["apagado"]).pack(anchor="w", padx=16)
            lienzo = tk.Canvas(card, width=200, height=128, bg=C["panel"],
                               highlightthickness=0)
            lienzo.pack(pady=(2, 8))
            self._med[nombre] = lienzo

        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        self._stats = {}
        for clave, titulo in (("iter", "Iteraciones"),
                              ("tiempo", "Tiempo de cálculo"),
                              ("estado", "Estado")):
            fila = ctk.CTkFrame(card, fg_color="transparent")
            fila.pack(fill="x", padx=16, pady=(10, 0))
            ctk.CTkLabel(fila, text=titulo, font=fuente(12),
                         text_color=C["apagado"]).pack(side="left")
            valor = ctk.CTkLabel(fila, text="—", font=fuente(15, "bold"),
                                 text_color=C["texto"])
            valor.pack(side="right")
            self._stats[clave] = valor
        ctk.CTkFrame(card, height=10, fg_color="transparent").pack()

    def _tarjeta_sistema(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        self._cabecera(card, "Sistema de ecuaciones",
                       "Modelo lineal A · X = B construido con los datos del equipo")
        cuerpo = ctk.CTkFrame(card, fg_color="transparent")
        cuerpo.pack(fill="x", padx=20, pady=(0, 18))
        cuerpo.grid_columnconfigure(0, weight=1, uniform="sis")
        cuerpo.grid_columnconfigure(1, weight=1, uniform="sis")

        for col, titulo in enumerate(("Ecuaciones", "Matriz aumentada  [ A | B ]")):
            bloque = ctk.CTkFrame(cuerpo, fg_color=C["panel2"], corner_radius=8)
            bloque.grid(row=0, column=col, sticky="nsew",
                        padx=(0 if col == 0 else 8, 0))
            ctk.CTkLabel(bloque, text=titulo, font=fuente(11),
                         text_color=C["apagado"]).pack(anchor="w", padx=14, pady=(10, 2))
            etiqueta = tk.Label(bloque, text="—", bg=C["panel2"], fg=C["texto"],
                                font=(MONO, 11), justify="left", anchor="w")
            etiqueta.pack(anchor="w", padx=14, pady=(0, 12))
            if col == 0:
                self.txt_ecuaciones = etiqueta
            else:
                self.txt_matriz = etiqueta

    def _grafica(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        cab = self._cabecera(card, "Convergencia",
                             "Error relativo por iteración (escala logarítmica)")
        self._boton_secundario(cab, "Guardar gráfica",
                               lambda: self._llamar(self._al_guardar_grafica),
                               ancho=130).pack(side="right")

        self._lienzo_grafica = tk.Canvas(card, height=400, bg=C["panel"],
                                         highlightthickness=0)
        self._lienzo_grafica.pack(fill="x", padx=14, pady=(0, 14))
        self._lienzo_grafica.bind("<Configure>", lambda e: self._dibujar_grafica())

    def _historial(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        cab = self._cabecera(card, "Historial de iteraciones",
                             "Valores calculados en cada paso del método")
        self._boton_secundario(cab, "Exportar CSV / TXT",
                               lambda: self._llamar(self._al_exportar),
                               ancho=150).pack(side="right")

        zona = ctk.CTkFrame(card, fg_color="transparent")
        zona.pack(fill="x", padx=16, pady=(0, 16))

        cols = ("it", "cpu", "gpu", "ecpu", "egpu", "emax")
        self.tabla = ttk.Treeview(zona, columns=cols, show="headings", height=8,
                                  style="Pro.Treeview")
        for col, texto, ancho in (("it", "Iteración", 90), ("cpu", "CPU (°C)", 120),
                                  ("gpu", "GPU (°C)", 120), ("ecpu", "Error CPU (%)", 130),
                                  ("egpu", "Error GPU (%)", 130),
                                  ("emax", "Error máx. (%)", 130)):
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor="center")
        self.tabla.tag_configure("par", background=C["fila_par"])

        sb = ctk.CTkScrollbar(zona, command=self.tabla.yview,
                              button_color=C["borde"], button_hover_color=C["apagado"])
        self.tabla.configure(yscrollcommand=sb.set)
        self.tabla.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")

    # ================================================================== PINTADO
    def _pintar_lectura(self):
        texto, ok = self._lectura
        if ok is None:
            color = C["apagado"]
        elif ok:
            color = C["verde"]
        else:
            color = C["ambar"]
        self.lbl_lectura.configure(text=f"●  {texto}", fg=color)

    def _pintar_resultado(self):
        r = self._resultado

        # --- medidores
        for nombre in ("CPU", "GPU"):
            clave = nombre.lower()
            valor = r["t_" + clave] if r else None
            alerta = bool(r and r["alerta_" + clave])
            self._dibujar_medidor(self._med[nombre], valor,
                                  C["rojo"] if alerta else C[clave])

        # --- tarjetas de estado
        if r:
            self._stats["iter"].configure(text=str(len(r["historial"])),
                                          text_color=C["texto"])
            t = r["tiempo"]
            self._stats["tiempo"].configure(
                text="—" if t is None else f"{t:.4f} s", text_color=C["texto"])
            if r["convergio"]:
                self._stats["estado"].configure(text="●  Convergió", text_color=C["verde"])
            else:
                self._stats["estado"].configure(text="●  No convergió",
                                                text_color=C["rojo"])
        else:
            for etiqueta in self._stats.values():
                etiqueta.configure(text="—", text_color=C["apagado"])

        # --- franja de alerta
        if not r:
            fondo = C["panel2"]
            self.banner_marco.configure(fg_color=fondo, border_color=C["borde"])
            self.banner_txt.configure(
                text="Sin resultados todavía. Ingresa los datos y pulsa "
                     "«Calcular equilibrio».", fg=C["apagado"], bg=fondo)
        else:
            critico = r["alerta_cpu"] or r["alerta_gpu"]
            mensajes = [m for m in (r["mensaje_cpu"], r["mensaje_gpu"]) if m]
            if not mensajes:
                mensajes = ["Temperaturas calculadas"]
            color = C["rojo"] if critico else C["verde"]
            self._tinte_aviso(self.banner_marco, self.banner_txt, color,
                              "●  " + "     |     ".join(mensajes))

        # --- advertencia (dominancia diagonal, etc.)
        if r and r["advertencia"]:
            self._tinte_aviso(self.adv_marco, self.adv_txt, C["ambar"],
                              "●  " + r["advertencia"])
            self.adv_marco.pack(fill="x", pady=(8, 0))
        else:
            self.adv_marco.pack_forget()

        # --- sistema de ecuaciones
        if r and r["matriz"]:
            ecuaciones, matriz = texto_sistema(r["matriz"], r["variables"])
        else:
            ecuaciones, matriz = "—", "—"
        self.txt_ecuaciones.configure(text=ecuaciones)
        self.txt_matriz.configure(text=matriz)

        # --- tabla
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        if r:
            for n, (k, tc, tg, ec, eg, em) in enumerate(r["historial"]):
                self.tabla.insert(
                    "", "end", tags=("par",) if n % 2 else (),
                    values=(k, f"{tc:.4f}", f"{tg:.4f}",
                            f"{ec:.5f}", f"{eg:.5f}", f"{em:.5f}"))
            hijos = self.tabla.get_children()
            if hijos:
                self.tabla.see(hijos[-1])

        self._dibujar_grafica()

    @staticmethod
    def _dibujar_medidor(c, valor, color):
        """Medidor semicircular compacto de 0 a 100 °C, con marcas y arco fino."""
        c.delete("all")
        cx, cy, r = 100, 76, 54
        caja = (cx - r, cy - r, cx + r, cy + r)
        c.create_arc(*caja, start=210, extent=-240, style="arc",
                     outline=C["pista"], width=8)                        # pista
        if valor is not None:
            fraccion = max(0.0, min(1.0, valor / 100))
            if fraccion > 0:
                c.create_arc(*caja, start=210, extent=-240 * fraccion, style="arc",
                             outline=color, width=8)                     # valor

        # marcas cada 10 °C
        for i in range(11):
            ang = math.radians(210 - 240 * i / 10)
            largo = 7 if i % 5 == 0 else 4
            r1, r2 = r + 8, r + 8 + largo
            c.create_line(cx + r1 * math.cos(ang), cy - r1 * math.sin(ang),
                          cx + r2 * math.cos(ang), cy - r2 * math.sin(ang),
                          fill=C["apagado"] if i % 5 == 0 else C["pista"], width=1)

        if valor is None:
            c.create_text(cx, cy + 2, text="—", fill=C["apagado"],
                          font=(FUENTE, 22, "bold"))
        else:
            c.create_text(cx, cy - 2, text=f"{valor:.2f}", fill=C["texto"],
                          font=(FUENTE, 22, "bold"))
            c.create_text(cx, cy + 20, text="°C", fill=C["apagado"], font=(FUENTE, 10))
        dx = (r + 4) * math.cos(math.radians(30))
        c.create_text(cx - dx, cy + 42, text="0", fill=C["apagado"], font=(FUENTE, 8))
        c.create_text(cx + dx, cy + 42, text="100", fill=C["apagado"], font=(FUENTE, 8))

    def _dibujar_grafica(self):
        c = self._lienzo_grafica
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 120:
            return
        r = self._resultado
        if not r or not r["historial"]:
            c.create_text(w / 2, h / 2, fill=C["apagado"], font=(FUENTE, 12),
                          text="Calcula el equilibrio para ver la gráfica de convergencia")
            return

        hist = r["historial"]
        n = len(hist)
        e_cpu = [max(f[3], 1e-12) for f in hist]
        e_gpu = [max(f[4], 1e-12) for f in hist]
        tol = r["tolerancia"] if r["tolerancia"] and r["tolerancia"] > 0 else None

        todos = e_cpu + e_gpu + ([tol] if tol else [])
        k_min = math.floor(math.log10(min(todos)))
        k_max = math.ceil(math.log10(max(todos)))
        if k_max == k_min:
            k_max += 1
        span = k_max - k_min

        izq, der, arr, aba = 72, w - 28, 28, h - 44

        def y_de(err):
            k = math.log10(max(err, 1e-12))
            k = max(k_min, min(k_max, k))
            return aba - (k - k_min) / span * (aba - arr)

        def x_de(i):                       # i = 1..n
            frac = (i - 1) / (n - 1) if n > 1 else 0.5
            return izq + 34 + frac * (der - izq - 68)

        # cuadricula (decadas) y etiquetas
        paso_y = 1 if span <= 8 else 2
        for k in range(k_min, k_max + 1, paso_y):
            y = aba - (k - k_min) / span * (aba - arr)
            c.create_line(izq, y, der, y, fill=C["rejilla"])
            c.create_text(izq - 10, y, text=f"1e{k}", fill=C["apagado"],
                          anchor="e", font=(MONO, 9))
        paso_x = max(1, math.ceil(n / 10))
        for i in range(1, n + 1):
            if (i - 1) % paso_x == 0 or i == n:
                c.create_line(x_de(i), arr, x_de(i), aba, fill=C["rejilla2"])
                c.create_text(x_de(i), aba + 16, text=str(i), fill=C["apagado"],
                              font=(MONO, 10))
        c.create_text((izq + der) / 2, h - 8, text="Iteración", fill=C["apagado"],
                      font=(FUENTE, 10))
        c.create_text(14, (arr + aba) / 2, text="Error (%)", angle=90,
                      fill=C["apagado"], font=(FUENTE, 10))

        # linea de tolerancia
        if tol:
            yt = y_de(tol)
            c.create_line(izq, yt, der, yt, fill=C["ambar"], dash=(5, 4), width=1)
            c.create_text(der - 4, yt - 10, text=f"tolerancia {tol:g} %",
                          fill=C["ambar"], anchor="e", font=(FUENTE, 9))

        # curvas
        for errores, color in ((e_cpu, C["cpu"]), (e_gpu, C["gpu"])):
            pts = []
            for i, e in enumerate(errores, start=1):
                pts += [x_de(i), y_de(e)]
            if n > 1:
                c.create_line(*pts, fill=color, width=2)
            if n <= 30:
                for i in range(0, len(pts), 2):
                    c.create_oval(pts[i] - 4, pts[i + 1] - 4, pts[i] + 4, pts[i + 1] + 4,
                                  fill=color, outline=C["panel"], width=2)

        # leyenda
        lx = izq + 18
        for texto, color in (("CPU", C["cpu"]), ("GPU", C["gpu"])):
            c.create_line(lx, arr + 11, lx + 16, arr + 11, fill=color, width=2)
            c.create_text(lx + 22, arr + 11, text=texto, fill=C["texto"], anchor="w",
                          font=(FUENTE, 10))
            lx += 74
