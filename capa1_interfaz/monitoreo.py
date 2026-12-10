"""
CAPA 1 - Ventana de monitoreo en vivo (ThermoPC)

Muestra, lado a lado, la temperatura calculada por el modelo (Gauss-Seidel) y la
temperatura real del equipo, para contrastar que el modelo funciona. Permite
encender una carga artificial de CPU y ver si ambas temperaturas suben.

Esta capa solo dibuja: la lectura del equipo, el cálculo y la carga artificial
los hace la capa 2 (objeto `control`), que debe ofrecer:

    control.registrar_ventana_monitoreo(ventana)
    control.iniciar_monitoreo({"temp_ambiente": texto, "intervalo": texto, "calibrar": bool})
    control.detener_monitoreo()
    control.encender_estres(nivel)   # "ligera" | "media" | "maxima" -> nº de procesos
    control.apagar_estres()
    control.cerrar_monitoreo()

y que llame a: ventana.mostrar_muestra(m), mostrar_estado(texto, nivel),
marcar_estres(bool).
"""

import tkinter as tk
from tkinter import ttk, messagebox

import customtkinter as ctk

from capa1_interfaz import interfaz as base
from capa1_interfaz.interfaz import fuente, tarjeta, MONO, FUENTE

C = base.C                       # paleta activa (mismo diccionario que la interfaz principal)

MAX_PUNTOS = 90                  # muestras visibles en la gráfica
MAX_FILAS = 300                  # filas guardadas en la tabla
NIVELES = {"Ligera": "ligera", "Media": "media", "Máxima": "maxima"}
SERIES = (                       # (clave, color, trazo, etiqueta)
    ("real_cpu", "cpu", None, "CPU real"),
    ("modelo_cpu", "cpu", (5, 4), "CPU modelo"),
    ("real_gpu", "gpu", None, "GPU real"),
    ("modelo_gpu", "gpu", (5, 4), "GPU modelo"),
)


def _num(valor, decimales=1, sufijo=""):
    return "—" if valor is None else f"{valor:.{decimales}f}{sufijo}"


def _con_signo(valor, decimales=1, sufijo=""):
    return "—" if valor is None else f"{valor:+.{decimales}f}{sufijo}"


class VentanaMonitoreo(ctk.CTkToplevel):

    def __init__(self, root, control, ambiente="25"):
        super().__init__(root)
        self._control = control
        self._corriendo = False
        self._estres = False
        self._hist = []
        self._filas = 0
        self._valores = {}

        self.title("ThermoPC · Monitoreo en vivo")
        self.geometry("1180x860")
        self.minsize(1000, 700)
        self.configure(fg_color=C["bg"])
        self.protocol("WM_DELETE_WINDOW", self._cerrar)

        self._construir(ambiente)
        control.registrar_ventana_monitoreo(self)
        self._enfoque = self.after(250, self._traer_al_frente)

    # ================================================================ CONSTRUCCION
    def _construir(self, ambiente):
        pagina = ctk.CTkScrollableFrame(
            self, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["borde"],
            scrollbar_button_hover_color=C["apagado"])
        pagina.pack(fill="both", expand=True)

        ctk.CTkLabel(pagina, text="Monitoreo en vivo", font=fuente(22, "bold"),
                     text_color=C["texto"]).pack(anchor="w", padx=28, pady=(22, 0))
        ctk.CTkLabel(pagina, text="Temperatura calculada por el modelo frente a la "
                                  "temperatura real del equipo",
                     font=fuente(13), text_color=C["apagado"]
                     ).pack(anchor="w", padx=28, pady=(0, 16))

        self._panel_control(pagina, ambiente)

        self._marco_estado = ctk.CTkFrame(pagina, corner_radius=10, border_width=1)
        self._marco_estado.pack(fill="x", padx=28, pady=(0, 16))
        self._txt_estado = tk.Label(self._marco_estado, text="", justify="left",
                                    anchor="w", font=(FUENTE, 11, "bold"),
                                    wraplength=1050, padx=14, pady=11)
        self._txt_estado.pack(fill="x")
        self.mostrar_estado("Pulsa «Iniciar monitoreo» para comenzar.", "info")

        self._panel_medidores(pagina)
        self._panel_grafica(pagina)
        self._panel_tabla(pagina)

        ctk.CTkLabel(
            pagina,
            text="Sin calibrar, el modelo usa coeficientes ilustrativos y en reposo marca "
                 "una temperatura distinta a la real. Si calibras, la primera medición "
                 "disponible ajusta el punto de partida; compara las muestras siguientes.",
            font=fuente(11), text_color=C["apagado"], wraplength=1050, justify="left"
        ).pack(anchor="w", padx=32, pady=(0, 24))

    def _campo(self, parent, etiqueta, valor, unidad):
        fila = ctk.CTkFrame(parent, fg_color="transparent")
        fila.pack(side="left", padx=(0, 22))
        ctk.CTkLabel(fila, text=etiqueta, font=fuente(13),
                     text_color=C["texto"]).pack(side="left", padx=(0, 8))
        ent = ctk.CTkEntry(fila, width=80, height=32, corner_radius=8,
                           fg_color=C["entrada"], border_color=C["borde"],
                           text_color=C["texto"], justify="right", font=fuente(13))
        ent.insert(0, valor)
        ent.pack(side="left")
        ctk.CTkLabel(fila, text=unidad, font=fuente(12),
                     text_color=C["apagado"]).pack(side="left", padx=(6, 0))
        return ent

    def _panel_control(self, parent, ambiente):
        card = tarjeta(parent)
        card.pack(fill="x", padx=28, pady=(0, 16))

        fila1 = ctk.CTkFrame(card, fg_color="transparent")
        fila1.pack(fill="x", padx=20, pady=(18, 10))
        self._ent_ambiente = self._campo(fila1, "Temp. ambiente", ambiente, "°C")
        self._ent_intervalo = self._campo(fila1, "Cada", "2", "s")
        self._sw_calibrar = ctk.CTkSwitch(
            fila1, text="Calibrar modelo con la temperatura real",
            font=fuente(12), text_color=C["texto"], progress_color=C["acento"])
        self._sw_calibrar.select()
        self._sw_calibrar.pack(side="left", padx=(0, 22))
        self._btn_monitoreo = ctk.CTkButton(
            fila1, text="Iniciar monitoreo", height=36, width=190, corner_radius=8,
            fg_color=C["acento"], hover_color=C["hover_acento"],
            text_color=C["texto_acento"], font=fuente(13, "bold"),
            command=self._alternar_monitoreo)
        self._btn_monitoreo.pack(side="right")

        fila2 = ctk.CTkFrame(card, fg_color="transparent")
        fila2.pack(fill="x", padx=20, pady=(0, 18))
        ctk.CTkLabel(fila2, text="Exigir al CPU", font=fuente(13),
                     text_color=C["texto"]).pack(side="left", padx=(0, 10))
        self._sel_nivel = ctk.CTkSegmentedButton(
            fila2, values=list(NIVELES), height=32, corner_radius=8,
            font=fuente(12, "bold"), fg_color=C["panel2"],
            selected_color=C["acento"], selected_hover_color=C["hover_acento"],
            unselected_color=C["panel2"], unselected_hover_color=C["hover_sec"],
            text_color=C["texto"])
        self._sel_nivel.set("Ligera")
        self._sel_nivel.pack(side="left")
        self._btn_estres = ctk.CTkButton(
            fila2, text="Encender carga", height=34, width=170, corner_radius=8,
            fg_color="transparent", border_width=1, border_color=C["ambar"],
            text_color=C["ambar"], hover_color=C["hover_sec"],
            font=fuente(13, "bold"), command=self._alternar_estres)
        self._btn_estres.pack(side="left", padx=14)
        ctk.CTkLabel(fila2, text="Requiere un sensor de CPU · corte a 92 °C o 3 min",
                     font=fuente(11), text_color=C["apagado"]).pack(side="left")

    def _panel_medidores(self, parent):
        fila = ctk.CTkFrame(parent, fg_color="transparent")
        fila.pack(fill="x", padx=28, pady=(0, 16))
        fila.grid_columnconfigure(0, weight=1, uniform="med")
        fila.grid_columnconfigure(1, weight=1, uniform="med")

        for col, (comp, color) in enumerate((("CPU", "cpu"), ("GPU", "gpu"))):
            card = tarjeta(fila)
            card.grid(row=0, column=col, sticky="nsew",
                      padx=(0 if col == 0 else 8, 8 if col == 0 else 0))
            ctk.CTkLabel(card, text=comp, font=fuente(15, "bold"),
                         text_color=C[color]).pack(anchor="w", padx=18, pady=(14, 2))
            cuerpo = ctk.CTkFrame(card, fg_color="transparent")
            cuerpo.pack(fill="x", padx=14, pady=(0, 14))
            for i, (clave, titulo) in enumerate((
                    ("uso", "Uso"), ("modelo", "Modelo"),
                    ("real", "Real"), ("desvio", "Desvío"))):
                cuerpo.grid_columnconfigure(i, weight=1, uniform=f"c{comp}")
                ctk.CTkLabel(cuerpo, text=titulo, font=fuente(11),
                             text_color=C["apagado"]).grid(row=0, column=i)
                valor = ctk.CTkLabel(cuerpo, text="—", font=fuente(20, "bold"),
                                     text_color=C["texto"])
                valor.grid(row=1, column=i, pady=(2, 0))
                self._valores[(comp.lower(), clave)] = valor

    def _panel_grafica(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x", padx=28, pady=(0, 16))
        cab = ctk.CTkFrame(card, fg_color="transparent")
        cab.pack(fill="x", padx=20, pady=(16, 6))
        ctk.CTkLabel(cab, text="Modelo vs. real", font=fuente(14, "bold"),
                     text_color=C["texto"]).pack(anchor="w")
        self._txt_resumen = tk.Label(cab, text="Sin muestras todavía.", bg=C["panel"],
                                     fg=C["apagado"], font=(FUENTE, 11),
                                     justify="left", anchor="w", wraplength=1050)
        self._txt_resumen.pack(fill="x", pady=(2, 0))

        self._lienzo = tk.Canvas(card, height=300, bg=C["panel"], highlightthickness=0)
        self._lienzo.pack(fill="x", padx=14, pady=(0, 14))
        self._lienzo.bind("<Configure>", lambda e: self._dibujar_grafica())

    def _panel_tabla(self, parent):
        card = tarjeta(parent)
        card.pack(fill="x", padx=28, pady=(0, 16))
        ctk.CTkLabel(card, text="Muestras", font=fuente(14, "bold"),
                     text_color=C["texto"]).pack(anchor="w", padx=20, pady=(16, 8))
        zona = ctk.CTkFrame(card, fg_color="transparent")
        zona.pack(fill="x", padx=16, pady=(0, 16))

        columnas = (("hora", "Hora", 80), ("ucpu", "Uso CPU", 80),
                    ("mcpu", "Modelo CPU", 100), ("rcpu", "Real CPU", 90),
                    ("dcpu", "Desvío CPU", 95), ("ugpu", "Uso GPU", 80),
                    ("mgpu", "Modelo GPU", 100), ("rgpu", "Real GPU", 90),
                    ("dgpu", "Desvío GPU", 95), ("carga", "Carga", 70))
        self._tabla = ttk.Treeview(zona, columns=[c[0] for c in columnas],
                                   show="headings", height=9, style="Pro.Treeview")
        for clave, texto, ancho in columnas:
            self._tabla.heading(clave, text=texto)
            self._tabla.column(clave, width=ancho, anchor="center")
        self._tabla.tag_configure("par", background=C["fila_par"])
        self._tabla.tag_configure("carga", foreground=C["ambar"])
        sb = ctk.CTkScrollbar(zona, command=self._tabla.yview,
                              button_color=C["borde"], button_hover_color=C["apagado"])
        self._tabla.configure(yscrollcommand=sb.set)
        self._tabla.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")

    # ============================================================ API PARA CAPA 2
    def mostrar_estado(self, texto, nivel="info"):
        color = {"ok": C["verde"], "aviso": C["ambar"],
                 "error": C["rojo"]}.get(nivel, C["acento"])
        base.InterfazThermoPC._tinte_aviso(self._marco_estado, self._txt_estado,
                                           color, texto)

    def marcar_estres(self, encendido):
        self._estres = encendido
        if encendido:
            self._btn_estres.configure(text="Apagar carga", fg_color=C["ambar"],
                                       text_color=C["texto_acento"])
        else:
            self._btn_estres.configure(text="Encender carga", fg_color="transparent",
                                       text_color=C["ambar"])

    def mostrar_muestra(self, m):
        self._hist.append(m)
        del self._hist[:-MAX_PUNTOS]

        desvios = {}
        for comp in ("cpu", "gpu"):
            uso, mod, real = m[f"uso_{comp}"], m[f"modelo_{comp}"], m[f"real_{comp}"]
            desvio = None if mod is None or real is None else mod - real
            desvios[comp] = desvio
            self._valores[(comp, "uso")].configure(text=_num(uso, 0, " %"))
            self._valores[(comp, "modelo")].configure(text=_num(mod, 1, " °C"))
            self._valores[(comp, "real")].configure(text=_num(real, 1, " °C"))
            if desvio is None:
                color = C["texto"]
            elif abs(desvio) <= 5:
                color = C["verde"]
            elif abs(desvio) <= 15:
                color = C["ambar"]
            else:
                color = C["rojo"]
            self._valores[(comp, "desvio")].configure(
                text=_con_signo(desvio, 1, " °C"), text_color=color)

        etiqueta = "carga" if m.get("estres") else ""
        tags = (("par",) if self._filas % 2 == 0 else ()) + \
               (("carga",) if etiqueta else ())
        self._tabla.insert("", 0, tags=tags, values=(
            m["hora"], _num(m["uso_cpu"], 0, "%"), _num(m["modelo_cpu"]),
            _num(m["real_cpu"]), _con_signo(desvios["cpu"]),
            _num(m["uso_gpu"], 0, "%"), _num(m["modelo_gpu"]),
            _num(m["real_gpu"]), _con_signo(desvios["gpu"]),
            "CPU" if etiqueta else ""))
        self._filas += 1
        hijos = self._tabla.get_children()
        if len(hijos) > MAX_FILAS:
            self._tabla.delete(hijos[-1])

        self._pintar_resumen(m.get("resumen") or {})
        self._pintar_estado_lectura(m)
        self._dibujar_grafica()

    # ================================================================== PINTADO
    def _pintar_resumen(self, r):
        partes = [f"Muestras: {r.get('n', 0)}"]
        for comp in ("cpu", "gpu"):
            err = r.get(f"error_{comp}")
            if err is None:
                continue
            partes.append(
                f"{comp.upper()}: error medio {err:.1f} °C · desde el inicio "
                f"modelo {_con_signo(r.get(f'sube_modelo_{comp}'))} °C, "
                f"real {_con_signo(r.get(f'sube_real_{comp}'))} °C")
        if len(partes) == 1:
            partes.append("todavía no hay muestras para calcular el error")
        self._txt_resumen.configure(text="   |   ".join(partes), fg=C["texto"])

    def _pintar_estado_lectura(self, m):
        avisos = []
        if m["real_cpu"] is None:
            avisos.append(m.get("ayuda") or "Temperatura real del CPU no disponible.")
        if m["real_gpu"] is None:
            avisos.append("Temperatura real de la GPU no disponible (requiere NVIDIA).")
        if m.get("gpu_supuesta"):
            avisos.append("No se pudo leer el uso de la GPU: el modelo asume 0 %.")
        fuentes = (f"Fuentes · CPU: {m['fuente_cpu'] or 'no disponible'} · "
                   f"GPU: {m['fuente_gpu'] or 'no disponible'}")
        estado = m.get("calibracion")
        if estado == "aprendiendo":
            fuentes += " · calibrando el modelo…"
        elif estado == "activa":
            p = m.get("parametros") or {}
            fuentes += (" · modelo calibrado (base CPU "
                        f"{_num(p.get('base_cpu'))}, GPU {_num(p.get('base_gpu'))})")
        elif estado == "apagada":
            fuentes += " · modelo original (sin calibrar)"
        if m.get("estres"):
            fuentes += " · CARGA DE CPU ACTIVA"
        if avisos:
            self.mostrar_estado(fuentes + "\n" + "\n".join(avisos), "aviso")
        else:
            self.mostrar_estado(fuentes, "ok")

    def _dibujar_grafica(self):
        c = self._lienzo
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 120 or h < 100:
            return

        valores = [m[k] for m in self._hist for k, *_ in SERIES if m.get(k) is not None]
        if not valores:
            c.create_text(w / 2, h / 2, text="Esperando muestras…",
                          fill=C["apagado"], font=(FUENTE, 12))
            return

        ml, mr, mt, mb = 52, 16, 30, 24
        bajo, alto = min(valores) - 3, max(valores) + 3
        if alto - bajo < 15:
            centro = (alto + bajo) / 2
            bajo, alto = centro - 7.5, centro + 7.5
        area_w, area_h = w - ml - mr, h - mt - mb

        def y_de(v):
            return mt + (alto - v) / (alto - bajo) * area_h

        for i in range(5):
            v = bajo + (alto - bajo) * i / 4
            y = y_de(v)
            c.create_line(ml, y, w - mr, y, fill=C["rejilla"])
            c.create_text(ml - 8, y, text=f"{v:.0f}", anchor="e",
                          fill=C["apagado"], font=(FUENTE, 9))
        c.create_text(8, mt - 14, text="°C", anchor="w",
                      fill=C["apagado"], font=(FUENTE, 9))

        n = len(self._hist)

        def x_de(i):
            return ml + (area_w * i / (n - 1) if n > 1 else area_w / 2)

        for clave, color, trazo, _ in SERIES:
            tramo = []
            tramos = []
            for i, m in enumerate(self._hist):
                v = m.get(clave)
                if v is None:
                    if tramo:
                        tramos.append(tramo)
                    tramo = []
                else:
                    tramo.append((x_de(i), y_de(v)))
            if tramo:
                tramos.append(tramo)
            for puntos in tramos:
                if len(puntos) == 1:
                    x, y = puntos[0]
                    c.create_oval(x - 3, y - 3, x + 3, y + 3,
                                  fill=C[color], outline=C[color])
                else:
                    opciones = {"fill": C[color], "width": 2}
                    if trazo:
                        opciones["dash"] = trazo
                    c.create_line(*[v for p in puntos for v in p], **opciones)

        x = ml
        for clave, color, trazo, etiqueta in SERIES:
            opciones = {"fill": C[color], "width": 2}
            if trazo:
                opciones["dash"] = trazo
            c.create_line(x, 14, x + 26, 14, **opciones)
            c.create_text(x + 32, 14, text=etiqueta, anchor="w",
                          fill=C["texto"], font=(FUENTE, 10))
            x += 130

    # ================================================================== ACCIONES
    def _llamar(self, funcion):
        """Ejecuta una acción de la capa 2. Devuelve (ok, resultado)."""
        try:
            return True, funcion()
        except Exception as exc:
            messagebox.showerror("Monitoreo", str(exc), parent=self)
            return False, None

    def _marcar_monitoreo(self, corriendo):
        self._corriendo = corriendo
        if corriendo:
            self._btn_monitoreo.configure(text="Detener monitoreo",
                                          fg_color=C["rojo"], hover_color=C["rojo"])
        else:
            self._btn_monitoreo.configure(text="Iniciar monitoreo",
                                          fg_color=C["acento"],
                                          hover_color=C["hover_acento"])

    def _alternar_monitoreo(self):
        if self._corriendo:
            self._llamar(self._control.detener_monitoreo)
            self._marcar_monitoreo(False)
            self.marcar_estres(False)
            self.mostrar_estado("Monitoreo detenido.", "info")
            return

        parametros = {"temp_ambiente": self._ent_ambiente.get(),
                      "intervalo": self._ent_intervalo.get(),
                      "calibrar": bool(self._sw_calibrar.get())}
        ok, _ = self._llamar(lambda: self._control.iniciar_monitoreo(parametros))
        if ok:
            self._hist.clear()
            self._filas = 0
            hijos = self._tabla.get_children()
            if hijos:
                self._tabla.delete(*hijos)
            self._dibujar_grafica()
            self._marcar_monitoreo(True)
            self.mostrar_estado("Leyendo el equipo… la primera muestra tarda unos segundos.",
                                "info")

    def _alternar_estres(self):
        if self._estres:
            self._llamar(self._control.apagar_estres)
            self.marcar_estres(False)
            return
        if not self._corriendo:
            self.mostrar_estado("Inicia el monitoreo antes de encender la carga.", "aviso")
            return

        nivel = NIVELES[self._sel_nivel.get()]
        if not messagebox.askokcancel(
                "Carga de CPU",
                "Se va a exigir al CPU con una carga artificial "
                f"(nivel {self._sel_nivel.get().lower()}).\n\n"
                "Se apaga sola a los 3 minutos, si el CPU llega a 92 °C o si "
                "se pierde la lectura del sensor. Vigila la temperatura "
                "y ciérrala si el equipo se calienta demasiado.",
                parent=self):
            return
        ok, procesos = self._llamar(lambda: self._control.encender_estres(nivel))
        if ok:
            self.marcar_estres(True)
            self.mostrar_estado(f"Carga de CPU encendida ({procesos} procesos).", "aviso")

    def _traer_al_frente(self):
        self._enfoque = None
        try:
            self.lift()
            self.focus_force()
        except Exception:
            pass

    def _cerrar(self):
        if self._enfoque is not None:
            self.after_cancel(self._enfoque)
            self._enfoque = None
        try:
            self._control.cerrar_monitoreo()
        finally:
            self.destroy()
