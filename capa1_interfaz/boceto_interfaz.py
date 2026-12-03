"""
CAPA 1 - Interfaz grafica (BOCETO NO FUNCIONAL) - ThermoPC

Requiere:  pip install customtkinter

Maqueta visual con modo oscuro / modo claro. Los botones no ejecutan calculos
ni lectura real del equipo: todos los valores son de ejemplo. Esta capa solo
contiene codigo de interfaz; la logica vive en las capas 2 a 5.
"""

import math
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

# ----------------------------------------------------------------- paletas
TEMAS = {
    "oscuro": {
        "bg": "#0a0e1a", "panel": "#121829", "panel2": "#182036",
        "borde": "#25314f", "texto": "#e6edff", "apagado": "#7f8db0",
        "cian": "#00e5ff", "magenta": "#ff3d9a", "verde": "#2bff9e",
        "ambar": "#ffb020", "entrada": "#0d1322", "pista": "#1f2a47",
        "rejilla": "#1c2742", "rejilla2": "#161f36", "fila_par": "#161f35",
        "hover_borde": "#0f2a3a", "hover_sec": "#26345a",
        "hover_acento": "#5df0ff", "texto_acento": "#00131a",
        "seleccion": "#1d3a52",
    },
    "claro": {
        "bg": "#eef3fa", "panel": "#ffffff", "panel2": "#e6edf7",
        "borde": "#d3dcec", "texto": "#14213d", "apagado": "#5d6b8a",
        "cian": "#0090b8", "magenta": "#d81b7a", "verde": "#12a15c",
        "ambar": "#d98400", "entrada": "#f4f7fc", "pista": "#dfe7f3",
        "rejilla": "#e3eaf5", "rejilla2": "#edf2fa", "fila_par": "#f5f8fd",
        "hover_borde": "#d9f1f8", "hover_sec": "#d7e1f1",
        "hover_acento": "#00a9d4", "texto_acento": "#ffffff",
        "seleccion": "#cfe8f3",
    },
}
C = dict(TEMAS["oscuro"])          # paleta activa

FUENTE = "Segoe UI"
MONO = "Consolas"

# ----------------------------------------------------- datos de ejemplo
ERR_CPU = [55.75221, 6.38256, 0.05103, 0.00041]
ERR_GPU = [65.82365, 0.52383, 0.00419, 0.00003]
FILAS = [
    (1, "56.5000", "73.1500", "55.75221", "65.82365", "65.82365"),
    (2, "60.3520", "73.5352", "6.38256", "0.52383", "6.38256"),
    (3, "60.3828", "73.5383", "0.05103", "0.00419", "0.05103"),
    (4, "60.3831", "73.5383", "0.00041", "0.00003", "0.00041"),
]


def mezclar(c1, c2, t):
    """Mezcla dos colores hex (t=0 -> c1, t=1 -> c2). Sirve para simular brillo."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(x * (1 - t) + y * t) for x, y in zip(a, b))


def fuente(size, peso="normal", familia=FUENTE):
    return ctk.CTkFont(family=familia, size=size, weight=peso)


def tarjeta(parent):
    return ctk.CTkFrame(parent, fg_color=C["panel"], corner_radius=18,
                        border_width=1, border_color=C["borde"])


class ThermoPCBoceto:
    def __init__(self, root):
        self.root = root
        self.modo = "oscuro"
        root.title("ThermoPC | Boceto de interfaz")
        root.geometry("1320x860")
        root.minsize(1100, 720)
        self.pagina = None
        self._construir()

    # ------------------------------------------------------- tema claro/oscuro
    def _alternar_tema(self):
        self.modo = "claro" if self.modo == "oscuro" else "oscuro"
        C.clear()
        C.update(TEMAS[self.modo])
        ctk.set_appearance_mode("light" if self.modo == "claro" else "dark")
        self._construir()

    def _construir(self):
        """(Re)crea toda la pantalla con la paleta activa."""
        if self.pagina is not None:
            self.pagina.destroy()
        self.root.configure(fg_color=C["bg"])
        self._estilo_tabla()

        # Pagina completa desplazable (barra + rueda del mouse)
        self.pagina = ctk.CTkScrollableFrame(
            self.root, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["borde"],
            scrollbar_button_hover_color=C["cian"])
        self.pagina.pack(fill="both", expand=True)
        pagina = self.pagina

        self._encabezado(pagina)

        cuerpo = ctk.CTkFrame(pagina, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=28)
        cuerpo.grid_columnconfigure(0, weight=0, minsize=340)
        cuerpo.grid_columnconfigure(1, weight=1)

        lateral = ctk.CTkFrame(cuerpo, fg_color="transparent")
        lateral.grid(row=0, column=0, sticky="new", padx=(0, 18))
        principal = ctk.CTkFrame(cuerpo, fg_color="transparent")
        principal.grid(row=0, column=1, sticky="nsew")

        self._panel_datos(lateral)
        self._panel_parametros(lateral)

        self._fila_estadisticas(principal)
        self._fila_medidores(principal)
        self._grafica(principal)
        self._historial(principal)

        ctk.CTkLabel(
            pagina,
            text="Nota del modelo: coeficientes ilustrativos, no calibrados con "
                 "mediciones reales del equipo.",
            font=fuente(11), text_color=C["apagado"],
        ).pack(anchor="w", padx=32, pady=(4, 24))

    # ------------------------------------------------------------ estilos
    def _estilo_tabla(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Dark.Treeview", background=C["panel"],
                    fieldbackground=C["panel"], foreground=C["texto"],
                    rowheight=30, borderwidth=0, font=(MONO, 10))
        s.configure("Dark.Treeview.Heading", background=C["panel2"],
                    foreground=C["cian"], font=(FUENTE, 10, "bold"),
                    relief="flat", padding=8)
        s.map("Dark.Treeview", background=[("selected", C["seleccion"])],
              foreground=[("selected", C["texto"])])
        s.map("Dark.Treeview.Heading", background=[("active", C["panel2"])])

    # --------------------------------------------------------- encabezado
    def _encabezado(self, parent):
        cab = ctk.CTkFrame(parent, fg_color="transparent")
        cab.pack(fill="x", padx=32, pady=(24, 16))

        izq = ctk.CTkFrame(cab, fg_color="transparent")
        izq.pack(side="left")
        titulo = ctk.CTkFrame(izq, fg_color="transparent")
        titulo.pack(anchor="w")
        ctk.CTkLabel(titulo, text="THERMO", font=fuente(34, "bold"),
                     text_color=C["texto"]).pack(side="left")
        ctk.CTkLabel(titulo, text="PC", font=fuente(34, "bold"),
                     text_color=C["cian"]).pack(side="left")
        ctk.CTkLabel(izq, text="Estimador de temperaturas de equilibrio de CPU y GPU",
                     font=fuente(13), text_color=C["apagado"]).pack(anchor="w")

        ctk.CTkLabel(cab, text="  ●  Metodo: Gauss-Seidel  ", font=fuente(12, "bold"),
                     text_color=C["cian"], fg_color=mezclar(C["cian"], C["bg"], 0.85),
                     corner_radius=14, height=32).pack(side="right")

        etiqueta = "☀  Modo claro" if self.modo == "oscuro" else "🌙  Modo oscuro"
        ctk.CTkButton(cab, text=etiqueta, width=140, height=32, corner_radius=14,
                      fg_color=C["panel2"], hover_color=C["hover_sec"],
                      text_color=C["texto"], border_width=1,
                      border_color=C["borde"], font=fuente(12, "bold"),
                      command=self._alternar_tema).pack(side="right", padx=(0, 12))

    # ------------------------------------------------------- panel lateral
    def _titulo_seccion(self, parent, texto):
        ctk.CTkLabel(parent, text=texto, font=fuente(12, "bold"),
                     text_color=C["cian"]).pack(anchor="w", padx=20, pady=(18, 10))

    def _campo(self, parent, etiqueta, valor, unidad):
        fila = ctk.CTkFrame(parent, fg_color="transparent")
        fila.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(fila, text=etiqueta, font=fuente(13),
                     text_color=C["texto"]).pack(side="left")
        ctk.CTkLabel(fila, text=unidad, font=fuente(12), text_color=C["apagado"],
                     width=28).pack(side="right")
        ent = ctk.CTkEntry(fila, width=90, height=34, corner_radius=10,
                           fg_color=C["entrada"], border_color=C["borde"],
                           text_color=C["texto"], justify="right", font=fuente(13))
        ent.insert(0, valor)
        ent.pack(side="right", padx=(0, 6))
        return ent

    def _panel_datos(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        self._titulo_seccion(card, "DATOS DEL EQUIPO")

        ctk.CTkButton(card, text="⚡  Leer datos del equipo", height=44,
                      corner_radius=12, fg_color="transparent", border_width=2,
                      border_color=C["cian"], text_color=C["cian"],
                      hover_color=C["hover_borde"],
                      font=fuente(13, "bold")).pack(fill="x", padx=20, pady=(0, 10))

        self._campo(card, "Uso de CPU", "70", "%")
        self._campo(card, "Uso de GPU", "90", "%")
        self._campo(card, "Temp. ambiente", "25", "°C")

        ctk.CTkLabel(card, text="  ✔  Datos leidos (ejemplo)  ", font=fuente(12, "bold"),
                     text_color=C["verde"],
                     fg_color=mezclar(C["verde"], C["panel"], 0.88),
                     corner_radius=10, height=28).pack(anchor="w", padx=20, pady=(12, 4))
        ctk.CTkLabel(card, text="Si un dato no esta disponible, escribelo a mano.",
                     font=fuente(11), text_color=C["apagado"]).pack(
            anchor="w", padx=20, pady=(0, 18))

    def _panel_parametros(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x")
        self._titulo_seccion(card, "PARAMETROS DEL METODO")

        self._campo(card, "Tolerancia", "0.01", "%")
        self._campo(card, "Max. iteraciones", "100", "")

        ctk.CTkButton(card, text="Calcular equilibrio", height=46, corner_radius=12,
                      fg_color=C["cian"], hover_color=C["hover_acento"],
                      text_color=C["texto_acento"],
                      font=fuente(14, "bold")).pack(fill="x", padx=20, pady=(16, 8))
        ctk.CTkButton(card, text="Restablecer", height=38, corner_radius=12,
                      fg_color=C["panel2"], hover_color=C["hover_sec"],
                      text_color=C["texto"],
                      font=fuente(13, "bold")).pack(fill="x", padx=20, pady=(0, 20))

    # ------------------------------------------------------ zona principal
    def _fila_estadisticas(self, parent):
        fila = ctk.CTkFrame(parent, fg_color="transparent")
        fila.pack(fill="x", pady=(0, 16))
        for i in range(3):
            fila.grid_columnconfigure(i, weight=1, uniform="stat")
        datos = [("ITERACIONES", "4", C["cian"]),
                 ("TIEMPO", "0.002 s", C["ambar"]),
                 ("ESTADO", "✔ Convergio", C["verde"])]
        for i, (tit, val, color) in enumerate(datos):
            card = tarjeta(fila)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            ctk.CTkLabel(card, text=tit, font=fuente(11, "bold"),
                         text_color=C["apagado"]).pack(anchor="w", padx=18, pady=(14, 0))
            ctk.CTkLabel(card, text=val, font=fuente(24, "bold"),
                         text_color=color).pack(anchor="w", padx=18, pady=(0, 14))

    def _fila_medidores(self, parent):
        fila = ctk.CTkFrame(parent, fg_color="transparent")
        fila.pack(fill="x", pady=(0, 16))
        fila.grid_columnconfigure(0, weight=1, uniform="gauge")
        fila.grid_columnconfigure(1, weight=1, uniform="gauge")
        self._medidor(fila, 0, "CPU", 60.38, C["cian"])
        self._medidor(fila, 1, "GPU", 73.54, C["magenta"])

    def _medidor(self, parent, col, nombre, valor, color):
        card = tarjeta(parent)
        card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 8, 0))
        ctk.CTkLabel(card, text=f"TEMPERATURA {nombre}", font=fuente(12, "bold"),
                     text_color=color).pack(anchor="w", padx=18, pady=(14, 0))

        c = tk.Canvas(card, width=260, height=180, bg=C["panel"], highlightthickness=0)
        c.pack(pady=(0, 10))
        cx, cy, r = 130, 104, 82
        caja = (cx - r, cy - r, cx + r, cy + r)
        c.create_arc(*caja, start=210, extent=-240, style="arc",
                     outline=mezclar(color, C["panel"], 0.86), width=30)   # brillo
        c.create_arc(*caja, start=210, extent=-240, style="arc",
                     outline=C["pista"], width=16)                          # pista
        c.create_arc(*caja, start=210, extent=-240 * valor / 100, style="arc",
                     outline=color, width=16)                               # valor
        c.create_text(cx, cy - 6, text=f"{valor:.2f}", fill=C["texto"],
                      font=(FUENTE, 30, "bold"))
        c.create_text(cx, cy + 26, text="°C", fill=color, font=(FUENTE, 13, "bold"))
        dx = r * math.cos(math.radians(30))
        c.create_text(cx - dx, cy + 58, text="0", fill=C["apagado"], font=(FUENTE, 10))
        c.create_text(cx + dx, cy + 58, text="100", fill=C["apagado"], font=(FUENTE, 10))

    def _grafica(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x", pady=(0, 16))
        cab = ctk.CTkFrame(card, fg_color="transparent")
        cab.pack(fill="x", padx=20, pady=(16, 0))
        ctk.CTkLabel(cab, text="CONVERGENCIA · ERROR VS. ITERACIONES",
                     font=fuente(12, "bold"), text_color=C["cian"]).pack(side="left")
        ctk.CTkButton(cab, text="Guardar grafica", width=130, height=30,
                      corner_radius=10, fg_color=C["panel2"],
                      hover_color=C["hover_sec"], text_color=C["texto"],
                      font=fuente(12, "bold")).pack(side="right")

        lienzo = tk.Canvas(card, height=300, bg=C["panel"], highlightthickness=0)
        lienzo.pack(fill="x", padx=14, pady=(8, 14))
        lienzo.bind("<Configure>", lambda e: self._dibujar_grafica(lienzo))

    @staticmethod
    def _dibujar_grafica(c):
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 120:
            return
        izq, der, arr, aba = 72, w - 28, 28, h - 44
        k_min, k_max = -5, 2

        def y_de(err):
            k = max(k_min, min(k_max, math.log10(err)))
            return aba - (k - k_min) / (k_max - k_min) * (aba - arr)

        def x_de(i):                       # i = 1..4
            return izq + 34 + (i - 1) / 3 * (der - izq - 68)

        # cuadricula (decadas) y etiquetas
        for k in range(k_min, k_max + 1):
            y = aba - (k - k_min) / (k_max - k_min) * (aba - arr)
            c.create_line(izq, y, der, y, fill=C["rejilla"])
            c.create_text(izq - 10, y, text=f"1e{k}", fill=C["apagado"],
                          anchor="e", font=(MONO, 9))
        for i in range(1, 5):
            c.create_line(x_de(i), arr, x_de(i), aba, fill=C["rejilla2"])
            c.create_text(x_de(i), aba + 16, text=str(i), fill=C["apagado"],
                          font=(MONO, 10))
        c.create_text((izq + der) / 2, h - 8, text="Iteracion", fill=C["apagado"],
                      font=(FUENTE, 10))
        c.create_text(14, (arr + aba) / 2, text="Error (%) · escala log", angle=90,
                      fill=C["apagado"], font=(FUENTE, 10))

        # linea de tolerancia
        yt = y_de(0.01)
        c.create_line(izq, yt, der, yt, fill=C["ambar"], dash=(5, 4), width=1)
        c.create_text(der - 4, yt - 10, text="tolerancia 0.01 %", fill=C["ambar"],
                      anchor="e", font=(FUENTE, 9, "bold"))

        # curvas con brillo
        for errores, color in ((ERR_CPU, C["cian"]), (ERR_GPU, C["magenta"])):
            pts = []
            for i, e in enumerate(errores, start=1):
                pts += [x_de(i), y_de(e)]
            c.create_line(*pts, fill=mezclar(color, C["panel"], 0.80), width=10,
                          smooth=True)
            c.create_line(*pts, fill=color, width=3, smooth=True)
            for i in range(0, len(pts), 2):
                c.create_oval(pts[i] - 5, pts[i + 1] - 5, pts[i] + 5, pts[i + 1] + 5,
                              fill=color, outline=C["panel"], width=2)

        # leyenda
        lx = izq + 18
        for texto, color in (("CPU", C["cian"]), ("GPU", C["magenta"])):
            c.create_oval(lx, arr + 6, lx + 10, arr + 16, fill=color, outline="")
            c.create_text(lx + 16, arr + 11, text=texto, fill=C["texto"], anchor="w",
                          font=(FUENTE, 10, "bold"))
            lx += 70

    def _historial(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x")
        cab = ctk.CTkFrame(card, fg_color="transparent")
        cab.pack(fill="x", padx=20, pady=(16, 10))
        ctk.CTkLabel(cab, text="HISTORIAL DE ITERACIONES", font=fuente(12, "bold"),
                     text_color=C["cian"]).pack(side="left")
        ctk.CTkButton(cab, text="Exportar CSV / TXT", width=150, height=30,
                      corner_radius=10, fg_color=C["panel2"],
                      hover_color=C["hover_sec"], text_color=C["texto"],
                      font=fuente(12, "bold")).pack(side="right")

        zona = ctk.CTkFrame(card, fg_color="transparent")
        zona.pack(fill="x", padx=16, pady=(0, 16))

        cols = ("it", "cpu", "gpu", "ecpu", "egpu", "emax")
        tabla = ttk.Treeview(zona, columns=cols, show="headings", height=8,
                             style="Dark.Treeview")
        for col, texto, ancho in (("it", "Iteracion", 90), ("cpu", "CPU (°C)", 120),
                                  ("gpu", "GPU (°C)", 120), ("ecpu", "Error CPU (%)", 130),
                                  ("egpu", "Error GPU (%)", 130),
                                  ("emax", "Error max. (%)", 130)):
            tabla.heading(col, text=texto)
            tabla.column(col, width=ancho, anchor="center")
        tabla.tag_configure("par", background=C["fila_par"])
        for n, fila in enumerate(FILAS):
            tabla.insert("", "end", values=fila, tags=("par",) if n % 2 else ())

        sb = ctk.CTkScrollbar(zona, command=tabla.yview, button_color=C["borde"],
                              button_hover_color=C["cian"])
        tabla.configure(yscrollcommand=sb.set)
        tabla.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    ventana = ctk.CTk()
    ThermoPCBoceto(ventana)
    ventana.mainloop()