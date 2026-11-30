"""Aplicación de escritorio para el personal del taller (CustomTkinter).

Comparte la base de datos y los casos de uso con la web: lo que se registra aquí lo ve el cliente
en su cuenta, y lo que el cliente aprueba en la web aparece aquí.
"""

import tkinter as tk
from contextlib import contextmanager

import customtkinter as ctk

from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.database import transaccion
from src.infrastructure.models import Usuario
from src.infrastructure.notificador import notificador_desde_entorno
from src.use_cases import auth, reportes

from . import tema as T
from .componentes import Consejo, Toast, confirmar, estilo_tablas


class App(ctk.CTk):
    def __init__(self, fabrica, url_web: str = "http://127.0.0.1:5000"):
        ctk.set_appearance_mode("light")
        super().__init__(fg_color=T.PAPEL)
        self.fabrica = fabrica
        self.url_web = url_web
        self.notificador = notificador_desde_entorno()
        self.uid: int | None = None
        self.rol = ""
        self.nombre = ""
        self.title("ACDC Electronics · Panel del taller")
        self.geometry("1320x820")
        self.minsize(1080, 680)
        estilo_tablas()
        self.F = T.fuentes()
        self.vista_actual = None
        self.botones_menu: dict[str, ctk.CTkButton] = {}
        self.mostrar_login()

    # ------------------------------------------------------------ acceso a datos
    @contextmanager
    def sesion(self):
        with transaccion(self.fabrica) as s:
            yield s, (s.get(Usuario, self.uid) if self.uid else None)

    def consultar(self, fn):
        """Lee datos dentro de una sesión. `fn(s, actor)` debe devolver datos simples (no objetos ORM)."""
        with self.sesion() as (s, actor):
            return fn(s, actor)

    def ejecutar(self, fn, exito: str | None = None, formulario=None):
        """Ejecuta un caso de uso y muestra el resultado. Devuelve (ok, resultado)."""
        try:
            with self.sesion() as (s, actor):
                resultado = fn(s, actor)
            if formulario is not None:
                formulario.mostrar_errores({})
            if exito:
                self.toast(exito, "ok")
            return True, resultado
        except ValidacionError as e:
            if formulario is not None:
                formulario.mostrar_errores(e.errores)
            self.toast(e.errores.get(next(iter(e.errores)), str(e)) if len(e.errores) == 1 else "Revisa los campos marcados en rojo.", "error")
        except ReglaError as e:
            self.toast(str(e), "error")
        return False, None

    def toast(self, texto: str, tipo: str = "ok"):
        Toast(self, texto, tipo)

    # ------------------------------------------------------------ inicio de sesión
    def limpiar(self):
        for w in self.winfo_children():
            if not isinstance(w, ctk.CTkToplevel):
                w.destroy()

    def mostrar_login(self):
        self.limpiar()
        self.uid = None
        cont = ctk.CTkFrame(self, fg_color=T.PAPEL)
        cont.pack(fill="both", expand=True)
        cont.grid_columnconfigure(0, weight=5)
        cont.grid_columnconfigure(1, weight=4)
        cont.grid_rowconfigure(0, weight=1)

        izq = ctk.CTkFrame(cont, fg_color=T.TINTA, corner_radius=0)
        izq.grid(row=0, column=0, sticky="nsew")
        marco = ctk.CTkFrame(izq, fg_color="transparent")
        marco.place(relx=0.1, rely=0.5, anchor="w", relwidth=0.8)
        self._logo(marco, 64).pack(anchor="w")
        ctk.CTkLabel(marco, text="ACDC Electronics", font=ctk.CTkFont(size=40, weight="bold"), text_color=T.BLANCO, anchor="w").pack(fill="x", pady=(18, 4))
        ctk.CTkLabel(marco, text="Panel del taller", font=ctk.CTkFont(size=20), text_color=T.AMBAR, anchor="w").pack(fill="x")
        ctk.CTkLabel(
            marco,
            text="Recibe equipos en mostrador, diagnostica, cotiza y entrega.\nEl cliente ve cada cambio en su cuenta web y recibe un aviso.",
            font=ctk.CTkFont(size=15),
            text_color="#C3D0E4",
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(20, 0))

        der = ctk.CTkFrame(cont, fg_color=T.PAPEL, corner_radius=0)
        der.grid(row=0, column=1, sticky="nsew")
        caja = ctk.CTkFrame(der, fg_color=T.BLANCO, corner_radius=12)
        caja.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.78)
        ctk.CTkLabel(caja, text="Ingresar", font=self.F["titulo"], text_color=T.TINTA, anchor="w").pack(fill="x", padx=28, pady=(26, 2))
        ctk.CTkLabel(caja, text="Usa tu cuenta de técnico o administrador.", text_color=T.TENUE, anchor="w").pack(fill="x", padx=28)
        ctk.CTkLabel(caja, text="Correo", font=self.F["negrita"], anchor="w").pack(fill="x", padx=28, pady=(18, 2))
        email = ctk.CTkEntry(caja, height=40, border_color=T.LINEA, placeholder_text="tecnico@acdc.pe")
        email.pack(fill="x", padx=28)
        ctk.CTkLabel(caja, text="Contraseña", font=self.F["negrita"], anchor="w").pack(fill="x", padx=28, pady=(12, 2))
        clave = ctk.CTkEntry(caja, height=40, border_color=T.LINEA, show="•")
        clave.pack(fill="x", padx=28)
        error = ctk.CTkLabel(caja, text="", text_color=T.FALLA, anchor="w", wraplength=360, justify="left")
        error.pack(fill="x", padx=28, pady=(6, 0))

        def entrar(_e=None):
            try:
                with transaccion(self.fabrica) as s:
                    u = auth.iniciar_sesion(s, email.get(), clave.get())
                    datos = (u.id, u.rol, u.nombre_completo, u.nombres)
            except ReglaError as e:
                error.configure(text=str(e))
                clave.delete(0, "end")
                return
            if datos[1] == "Cliente":
                error.configure(text=f"Esta aplicación es para el personal del taller. Como cliente, ingresa desde la web: {self.url_web}")
                return
            self.uid, self.rol, self.nombre = datos[0], datos[1], datos[2]
            self.mostrar_principal()
            self.toast(f"Hola, {datos[3]}. Buen turno.", "ok")

        T.boton(caja, "Ingresar", entrar, "tinta", height=42).pack(fill="x", padx=28, pady=(10, 8))
        ctk.CTkLabel(
            caja, text="Demostración: admin@acdc.pe / Admin2026\ntecnico@acdc.pe / Tecnico2026", text_color=T.TENUE, font=self.F["chica"], justify="left", anchor="w"
        ).pack(fill="x", padx=28, pady=(4, 24))
        email.bind("<Return>", lambda _e: clave.focus_set())
        clave.bind("<Return>", entrar)
        email.focus_set()

    def _logo(self, master, t=40):
        c = tk.Canvas(master, width=t, height=t, bg=T.TINTA, highlightthickness=0)
        r = t * 0.22
        c.create_polygon(r, 0, t - r, 0, t, r, t, t - r, t - r, t, r, t, 0, t - r, 0, r, fill=T.AMBAR, outline=T.AMBAR, smooth=True)
        k = t / 40
        c.create_polygon(22.5 * k, 6 * k, 11 * k, 22 * k, 18.5 * k, 22 * k, 17 * k, 34 * k, 29 * k, 17.5 * k, 21.5 * k, 17.5 * k, fill=T.TINTA, outline="")
        return c

    # ------------------------------------------------------------ estructura principal
    def mostrar_principal(self):
        self.limpiar()
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        lateral = ctk.CTkFrame(self, fg_color=T.TINTA, corner_radius=0, width=240)
        lateral.grid(row=0, column=0, sticky="ns")
        lateral.grid_propagate(False)
        marca = ctk.CTkFrame(lateral, fg_color="transparent")
        marca.pack(fill="x", padx=14, pady=(16, 18))
        self._logo(marca, 38).pack(side="left")
        ctk.CTkLabel(marca, text="ACDC\nPanel del taller", justify="left", text_color=T.BLANCO, font=self.F["negrita"]).pack(side="left", padx=10)

        from . import vistas

        menu = [("inicio", "Tablero" if self.rol == "Admin" else "Mi cola de trabajo", vistas.VistaTablero if self.rol == "Admin" else vistas.VistaCola)]
        menu += [
            ("recepcion", "Recepción en mostrador", vistas.VistaRecepcion),
            ("ordenes", "Órdenes de servicio", vistas.VistaOrdenes),
            ("clientes", "Clientes", vistas.VistaClientes),
            ("inventario", "Inventario", vistas.VistaInventario),
            ("agenda", "Agenda de citas", vistas.VistaAgenda),
        ]
        if self.rol == "Admin":
            menu += [("pagos", "Pagos por verificar", vistas.VistaPagos), ("reportes", "Reportes", vistas.VistaReportes)]
        self.vistas = {clave: clase for clave, _, clase in menu}
        self.botones_menu = {}
        for i, (clave, texto, _) in enumerate(menu):
            if i == 6:
                ctk.CTkLabel(lateral, text="Administración", text_color="#8EA3C4", anchor="w", font=self.F["chica"]).pack(fill="x", padx=22, pady=(14, 2))
            b = ctk.CTkButton(
                lateral,
                text=texto,
                anchor="w",
                height=40,
                corner_radius=6,
                fg_color="transparent",
                hover_color=T.TINTA_2,
                text_color="#D8E1EF",
                font=self.F["normal"],
                command=lambda c=clave: self.navegar(c),
            )
            b.pack(fill="x", padx=10, pady=2)
            self.botones_menu[clave] = b

        pie = ctk.CTkFrame(lateral, fg_color="transparent")
        pie.pack(side="bottom", fill="x", padx=14, pady=14)
        self.lbl_avisos = ctk.CTkLabel(pie, text="", text_color=T.AMBAR, anchor="w", wraplength=200, justify="left", font=self.F["chica"])
        self.lbl_avisos.pack(fill="x")
        ctk.CTkLabel(pie, text=self.nombre, text_color=T.BLANCO, anchor="w", font=self.F["negrita"]).pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(pie, text="Administración" if self.rol == "Admin" else "Técnico", text_color="#9FB2D0", anchor="w").pack(fill="x")
        ctk.CTkButton(pie, text="Cerrar sesión", fg_color="transparent", border_width=1, border_color=T.TINTA_3, hover_color=T.TINTA_2, command=self.salir).pack(
            fill="x", pady=(10, 0)
        )

        self.contenedor = ctk.CTkFrame(self, fg_color=T.PAPEL, corner_radius=0)
        self.contenedor.grid(row=0, column=1, sticky="nsew")
        self.navegar("inicio")

    def navegar(self, clave: str, **kw):
        for k, b in self.botones_menu.items():
            b.configure(fg_color=T.TINTA_2 if k == clave else "transparent", text_color=T.BLANCO if k == clave else "#D8E1EF")
        if self.vista_actual is not None:
            self.vista_actual.destroy()
        self.vista_actual = self.vistas[clave](self.contenedor, self, **kw)
        self.vista_actual.pack(fill="both", expand=True)
        self.actualizar_avisos()

    def actualizar_avisos(self):
        lista = self.consultar(lambda s, a: [x["titulo"] + ": " + x["mensaje"] for x in reportes.avisos(s, a)])
        self.lbl_avisos.configure(text="\n".join("• " + x for x in lista[:3]))

    def salir(self):
        if confirmar(self, "Cerrar sesión", "Vas a cerrar tu sesión en este equipo.", "Cerrar sesión"):
            self.vista_actual = None
            self.mostrar_login()

    def consejo(self, master, texto):
        return Consejo(master, texto)
