"""Componentes reutilizables: avisos flotantes, diálogos, tabla, formulario, traza de avance y gráficos."""

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from src.domain import estados as E

from . import tema as T


# ------------------------------------------------------------------ avisos flotantes
class Toast(ctk.CTkFrame):
    """Mensaje breve en la esquina superior derecha que desaparece solo."""

    def __init__(self, raiz, texto: str, tipo: str = "ok"):
        color = {"ok": T.OK, "error": T.FALLA, "info": T.AMBAR}.get(tipo, T.AMBAR)
        super().__init__(raiz, fg_color=T.TINTA, corner_radius=8, border_width=0)
        ctk.CTkFrame(self, width=6, height=4, fg_color=color, corner_radius=0).pack(side="left", fill="y")
        ctk.CTkLabel(self, text=texto, text_color=T.BLANCO, wraplength=360, justify="left", font=ctk.CTkFont(size=14)).pack(side="left", padx=14, pady=12)
        cerrar = ctk.CTkLabel(self, text="×", text_color="#9FB2D0", cursor="hand2", font=ctk.CTkFont(size=18))
        cerrar.pack(side="left", padx=(0, 10))
        cerrar.bind("<Button-1>", lambda _e: self.destroy())
        self.place(relx=1.0, rely=0.0, x=-20, y=20, anchor="ne")
        self.lift()
        self.after(6500 if tipo == "error" else 4000, self._cerrar)

    def _cerrar(self):
        if self.winfo_exists():
            self.destroy()


class Dialogo(ctk.CTkToplevel):
    """Ventana modal genérica con cuerpo libre y botones de acción."""

    def __init__(self, raiz, titulo: str, ancho: int = 520, alto: int = 420):
        super().__init__(raiz)
        self.title(titulo)
        self.configure(fg_color=T.BLANCO)
        self.geometry(f"{ancho}x{alto}")
        self.resizable(True, True)
        self.transient(raiz.winfo_toplevel())
        self.resultado = None
        self.cuerpo = ctk.CTkScrollableFrame(self, fg_color=T.BLANCO)
        self.cuerpo.pack(fill="both", expand=True, padx=16, pady=(16, 0))
        self.acciones = ctk.CTkFrame(self, fg_color=T.PAPEL, corner_radius=0)
        self.acciones.pack(fill="x", side="bottom")
        self.after(80, self._modal)

    def _modal(self):
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:  # la ventana aún no es visible
            self.after(80, self._modal)

    def boton(self, texto, comando, estilo="tinta"):
        T.boton(self.acciones, texto, comando, estilo).pack(side="right", padx=8, pady=10)


def confirmar(raiz, titulo: str, mensaje: str, boton_si: str = "Sí, continuar") -> bool:
    d = Dialogo(raiz, titulo, 460, 230)
    ctk.CTkLabel(d.cuerpo, text=titulo, font=ctk.CTkFont(size=17, weight="bold"), text_color=T.TINTA, anchor="w").pack(fill="x")
    ctk.CTkLabel(d.cuerpo, text=mensaje, wraplength=400, justify="left", anchor="w", text_color=T.TEXTO).pack(fill="x", pady=8)

    def si():
        d.resultado = True
        d.destroy()

    d.boton(boton_si, si, "tinta")
    d.boton("Volver", d.destroy, "sec")
    raiz.wait_window(d)
    return bool(d.resultado)


class Tooltip:
    """Texto de ayuda al pasar el mouse sobre un control."""

    def __init__(self, widget, texto: str):
        self.widget, self.texto, self.ventana = widget, texto, None
        widget.bind("<Enter>", self._mostrar, add="+")
        widget.bind("<Leave>", self._ocultar, add="+")

    def _mostrar(self, _e=None):
        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.ventana = tk.Toplevel(self.widget)
        self.ventana.wm_overrideredirect(True)
        self.ventana.wm_geometry(f"+{x}+{y}")
        tk.Label(self.ventana, text=self.texto, bg=T.TINTA, fg="white", padx=10, pady=6, justify="left", wraplength=280, font=("Segoe UI", 10)).pack()

    def _ocultar(self, _e=None):
        if self.ventana:
            self.ventana.destroy()
            self.ventana = None


class Consejo(ctk.CTkFrame):
    """Franja de ayuda que se puede cerrar."""

    def __init__(self, master, texto: str):
        super().__init__(master, fg_color="#EEF5FF", border_color="#C9DBF7", border_width=2, corner_radius=8)
        ctk.CTkLabel(self, text="Consejo", font=ctk.CTkFont(size=13, weight="bold"), text_color=T.TINTA_3).pack(side="left", padx=(14, 6), pady=10)
        ctk.CTkLabel(self, text=texto, wraplength=820, justify="left", anchor="w", text_color=T.TEXTO).pack(side="left", fill="x", expand=True, pady=10)
        x = ctk.CTkLabel(self, text="×", cursor="hand2", text_color=T.TENUE, font=ctk.CTkFont(size=18))
        x.pack(side="right", padx=12)
        x.bind("<Button-1>", lambda _e: self.destroy())


# ------------------------------------------------------------------ tabla
def estilo_tablas():
    st = ttk.Style()
    st.theme_use("default")
    st.configure("ACDC.Treeview", background=T.BLANCO, fieldbackground=T.BLANCO, foreground=T.TEXTO, rowheight=34, borderwidth=0, font=("Segoe UI", 11))
    st.configure("ACDC.Treeview.Heading", background=T.PAPEL, foreground=T.TENUE, font=("Segoe UI", 10, "bold"), relief="flat", padding=(8, 6))
    st.map("ACDC.Treeview", background=[("selected", "#FFF3D1")], foreground=[("selected", T.TINTA)])
    st.map("ACDC.Treeview.Heading", background=[("active", T.LINEA)])


class Tabla(ctk.CTkFrame):
    """Treeview con barra de desplazamiento, filas alternas y doble clic."""

    def __init__(self, master, columnas: list[tuple[str, str, int]], al_abrir=None, alto: int = 14):
        super().__init__(master, fg_color=T.BLANCO, corner_radius=8)
        self.claves = [c[0] for c in columnas]
        self.arbol = ttk.Treeview(self, columns=self.claves, show="headings", style="ACDC.Treeview", height=alto, selectmode="browse")
        for clave, titulo, ancho in columnas:
            self.arbol.heading(clave, text=titulo)
            self.arbol.column(clave, width=ancho, minwidth=60, anchor="w", stretch=True)
        barra = ctk.CTkScrollbar(self, command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=barra.set)
        self.arbol.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        barra.pack(side="right", fill="y", pady=8)
        self.arbol.tag_configure("par", background="#F7F9FC")
        for e, color in E.COLOR.items():
            self.arbol.tag_configure(e, foreground=color)
        self.arbol.tag_configure("alerta", foreground=T.FALLA)
        if al_abrir:
            self.arbol.bind("<Double-1>", lambda _e: self._abrir(al_abrir))
            self.arbol.bind("<Return>", lambda _e: self._abrir(al_abrir))

    def _abrir(self, fn):
        sel = self.arbol.selection()
        if sel:
            fn(sel[0])

    def cargar(self, filas: list[tuple[str, tuple, tuple]]):
        """filas: (id, valores, etiquetas)."""
        self.arbol.delete(*self.arbol.get_children())
        for i, (iid, valores, etiquetas) in enumerate(filas):
            tags = tuple(etiquetas) + (("par",) if i % 2 else ())
            self.arbol.insert("", "end", iid=str(iid), values=valores, tags=tags)

    def seleccion(self) -> str | None:
        sel = self.arbol.selection()
        return sel[0] if sel else None


# ------------------------------------------------------------------ formularios
class Formulario(ctk.CTkFrame):
    """Arma campos etiquetados y muestra el error de cada uno debajo, en rojo."""

    def __init__(self, master, columnas: int = 2):
        super().__init__(master, fg_color="transparent")
        self.columnas = columnas
        self.controles: dict[str, object] = {}
        self.errores: dict[str, ctk.CTkLabel] = {}
        self._fila, self._col = 0, 0
        for c in range(columnas):
            self.grid_columnconfigure(c, weight=1, uniform="col")

    def _posicion(self, ancho_completo: bool) -> tuple[int, int, int]:
        if ancho_completo:
            if self._col:
                self._fila, self._col = self._fila + 1, 0
            pos = (self._fila, 0, self.columnas)
            self._fila += 1
            return pos
        pos = (self._fila, self._col, 1)
        self._col += 1
        if self._col == self.columnas:
            self._fila, self._col = self._fila + 1, 0
        return pos

    def _celda(self, etiqueta, ancho_completo=False, ayuda=""):
        fila, col, span = self._posicion(ancho_completo)
        marco = ctk.CTkFrame(self, fg_color="transparent")
        marco.grid(row=fila, column=col, columnspan=span, sticky="ew", padx=6, pady=4)
        texto = ctk.CTkLabel(marco, text=etiqueta, anchor="w", font=ctk.CTkFont(size=13, weight="bold"), text_color=T.TEXTO)
        texto.pack(fill="x")
        if ayuda:
            Tooltip(texto, ayuda)
        return marco

    def _error(self, marco, nombre):
        lbl = ctk.CTkLabel(marco, text="", text_color=T.FALLA, anchor="w", font=ctk.CTkFont(size=12, weight="bold"), height=16)
        lbl.pack(fill="x")
        self.errores[nombre] = lbl

    def texto(self, nombre, etiqueta, valor="", ayuda="", ancho_completo=False, ocultar=False, placeholder=""):
        m = self._celda(etiqueta, ancho_completo, ayuda)
        e = ctk.CTkEntry(m, height=36, border_color=T.LINEA, show="•" if ocultar else "", placeholder_text=placeholder)
        if valor:
            e.insert(0, str(valor))
        e.pack(fill="x")
        self.controles[nombre] = e
        self._error(m, nombre)
        return e

    def area(self, nombre, etiqueta, valor="", alto=90):
        m = self._celda(etiqueta, True)
        t = ctk.CTkTextbox(m, height=alto, border_width=2, border_color=T.LINEA, fg_color=T.BLANCO, wrap="word")
        if valor:
            t.insert("1.0", valor)
        t.pack(fill="x")
        self.controles[nombre] = t
        self._error(m, nombre)
        return t

    def opcion(self, nombre, etiqueta, opciones, valor=None, ancho_completo=False, comando=None):
        m = self._celda(etiqueta, ancho_completo)
        opciones = list(opciones)
        o = ctk.CTkOptionMenu(
            m, values=opciones, height=36, fg_color=T.BLANCO, button_color=T.LINEA, button_hover_color=T.AMBAR_2, text_color=T.TEXTO, dropdown_fg_color=T.BLANCO, command=comando
        )
        o.set(valor if valor in opciones else (opciones[0] if opciones else ""))
        o.pack(fill="x")
        self.controles[nombre] = o
        self._error(m, nombre)
        return o

    def casilla(self, nombre, texto, valor=False):
        fila, col, span = self._posicion(True)
        m = ctk.CTkFrame(self, fg_color="transparent")
        m.grid(row=fila, column=col, columnspan=span, sticky="w", padx=6, pady=2)
        v = tk.BooleanVar(value=valor)
        ctk.CTkCheckBox(m, text=texto, variable=v, fg_color=T.TINTA, hover_color=T.TINTA_2).pack(anchor="w")
        self.controles[nombre] = v
        return v

    def valores(self) -> dict:
        out = {}
        for k, c in self.controles.items():
            if isinstance(c, ctk.CTkTextbox):
                out[k] = c.get("1.0", "end").strip()
            elif isinstance(c, tk.BooleanVar):
                out[k] = c.get()
            else:
                out[k] = c.get()
        return out

    def mostrar_errores(self, errores: dict):
        for k, lbl in self.errores.items():
            lbl.configure(text=errores.get(k, ""))
            c = self.controles.get(k)
            if isinstance(c, ctk.CTkEntry | ctk.CTkTextbox):
                c.configure(border_color=T.FALLA if k in errores else T.LINEA)


# ------------------------------------------------------------------ piezas visuales
def etiqueta_estado(master, estado: str):
    return ctk.CTkLabel(
        master, text=f"  {estado}  ", fg_color=E.COLOR.get(estado, T.TENUE), text_color=T.BLANCO, corner_radius=12, font=ctk.CTkFont(size=12, weight="bold"), height=26
    )


class Traza(tk.Canvas):
    """Avance de la orden dibujado como una pista de circuito con pads de soldadura."""

    def __init__(self, master, estado: str, alcanzado: int | None = None, ancho: int = 900):
        super().__init__(master, height=78, bg=T.BLANCO, highlightthickness=0)
        self.estado, self.alcanzado = estado, alcanzado
        self.bind("<Configure>", lambda e: self.dibujar(e.width))

    def dibujar(self, ancho):
        self.delete("all")
        n = len(E.FLUJO)
        i = E.FLUJO.index(self.estado) if self.estado in E.FLUJO else (self.alcanzado or 0)
        margen = ancho / (2 * n)
        xs = [margen + k * (ancho - 2 * margen) / (n - 1) for k in range(n)]
        y = 24
        for k in range(n - 1):
            self.create_line(xs[k], y, xs[k + 1], y, fill=T.LINEA, width=4, dash=(8, 4))
        color = T.FALLA if self.estado == E.CANCELADO else T.AMBAR
        if i > 0:
            self.create_line(xs[0], y, xs[i], y, fill=color, width=5, capstyle="round")
        for k, x in enumerate(xs):
            hecho = k < i or self.estado == E.ENTREGADO
            actual = k == i and self.estado not in (E.CANCELADO, E.ENTREGADO)
            if actual:
                self.create_oval(x - 15, y - 15, x + 15, y + 15, fill="#FCE7B0", outline="")
            relleno = T.AMBAR if (hecho or actual) else T.BLANCO
            borde = T.TINTA if actual else (T.AMBAR if hecho else T.LINEA)
            self.create_oval(x - 10, y - 10, x + 10, y + 10, fill=relleno, outline=borde, width=4)
            self.create_text(x, y + 30, text=E.FLUJO[k], fill=T.TINTA if actual else T.TENUE, font=("Segoe UI", 10, "bold" if actual else "normal"))


class GraficoBarras(tk.Canvas):
    def __init__(self, master, datos: list[tuple[str, float]], alto: int = 220, destacar_ultimo=True):
        super().__init__(master, height=alto, bg=T.BLANCO, highlightthickness=0)
        self.datos, self.alto, self.destacar = datos, alto, destacar_ultimo
        self.bind("<Configure>", lambda e: self.dibujar(e.width))

    def dibujar(self, ancho):
        self.delete("all")
        if not self.datos:
            return
        maximo = max(v for _, v in self.datos) or 1
        n = len(self.datos)
        paso = (ancho - 40) / n
        base = self.alto - 30
        for k, (etq, v) in enumerate(self.datos):
            h = v / maximo * (self.alto - 70)
            x0 = 20 + k * paso + paso * 0.2
            x1 = x0 + paso * 0.6
            color = T.AMBAR if (self.destacar and k == n - 1) else T.TINTA_3
            self.create_rectangle(x0, base - max(h, 2), x1, base, fill=color, outline="")
            self.create_text((x0 + x1) / 2, base + 14, text=etq, fill=T.TENUE, font=("Segoe UI", 10))
            self.create_text((x0 + x1) / 2, base - h - 10, text=f"{v:,.0f}", fill=T.TINTA, font=("Segoe UI", 10, "bold"))
        self.create_line(10, base, ancho - 10, base, fill=T.LINEA)


def tarjeta_kpi(master, valor, texto, color=T.TINTA_3, comando=None):
    f = ctk.CTkFrame(master, fg_color=T.BLANCO, corner_radius=8)
    ctk.CTkFrame(f, width=6, height=4, fg_color=color, corner_radius=0).pack(side="left", fill="y")
    c = ctk.CTkFrame(f, fg_color="transparent")
    c.pack(side="left", fill="both", expand=True, padx=14, pady=10)
    ctk.CTkLabel(c, text=str(valor), font=ctk.CTkFont(size=28, weight="bold"), text_color=T.TINTA, anchor="w").pack(fill="x")
    ctk.CTkLabel(c, text=texto, text_color=T.TENUE, anchor="w", wraplength=150, justify="left").pack(fill="x")
    if comando:
        for w in (f, c, *c.winfo_children()):
            w.bind("<Button-1>", lambda _e: comando())
            w.configure(cursor="hand2")
    return f


def panel(master, titulo: str | None = None):
    f = ctk.CTkFrame(master, fg_color=T.BLANCO, corner_radius=10)
    if titulo:
        ctk.CTkLabel(f, text=titulo, font=ctk.CTkFont(size=17, weight="bold"), text_color=T.TINTA, anchor="w").pack(fill="x", padx=16, pady=(14, 6))
    return f
