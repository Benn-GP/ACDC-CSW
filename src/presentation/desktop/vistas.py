"""Pantallas de la app de escritorio."""

import webbrowser
from datetime import date
from tkinter import filedialog

import customtkinter as ctk

from src.domain import estados as E
from src.domain.catalogos import METODOS_PAGO, PRIORIDADES, TIPOS_EQUIPO, TIPOS_SERVICIO
from src.domain.codigos import enlace_whatsapp
from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.models import Repuesto
from src.use_cases import auth, citas, clientes, cotizaciones, entregas, inventario, pagos, reportes, seguimiento, servicios

from . import tema as T
from .componentes import Dialogo, Formulario, GraficoBarras, Tabla, Tooltip, Traza, confirmar, etiqueta_estado, panel, tarjeta_kpi
from .ticket import abrir_ticket


def soles(v) -> str:
    return f"S/ {float(v or 0):,.2f}"


def fila_orden(x) -> tuple:
    return (
        x.id,
        (
            x.codigo,
            x.fecha_solicitud.strftime("%d/%m/%Y"),
            x.cliente.nombre_completo,
            x.equipo.descripcion,
            x.estado,
            x.prioridad,
            x.tecnico.nombres if x.tecnico else "—",
            soles(x.total) if x.total else "—",
        ),
        (x.estado,),
    )


COLUMNAS_ORDEN = [
    ("codigo", "Código", 110),
    ("fecha", "Fecha", 90),
    ("cliente", "Cliente", 170),
    ("equipo", "Equipo", 190),
    ("estado", "Estado", 165),
    ("prioridad", "Prioridad", 80),
    ("tecnico", "Técnico", 100),
    ("total", "Total", 90),
]


class Vista(ctk.CTkScrollableFrame):
    """Base de todas las pantallas: título, subtítulo, botón de ayuda y área de contenido."""

    titulo = ""
    subtitulo = ""
    ayuda = ""

    def __init__(self, master, app, **kw):
        super().__init__(master, fg_color=T.PAPEL, corner_radius=0)
        self.app = app
        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(fill="x", padx=26, pady=(22, 10))
        izq = ctk.CTkFrame(cab, fg_color="transparent")
        izq.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(izq, text=self.titulo, font=app.F["titulo"], text_color=T.TINTA, anchor="w").pack(fill="x")
        if self.subtitulo:
            ctk.CTkLabel(izq, text=self.subtitulo, text_color=T.TENUE, anchor="w").pack(fill="x")
        self.acciones = ctk.CTkFrame(cab, fg_color="transparent")
        self.acciones.pack(side="right")
        if self.ayuda:
            b = T.boton(self.acciones, "¿Cómo funciona?", self.mostrar_ayuda, "sec", width=150)
            b.pack(side="right", padx=(8, 0))
        self.cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        self.cuerpo.pack(fill="both", expand=True, padx=26, pady=(0, 26))
        self.construir(**kw)

    def construir(self, **kw):
        pass

    def mostrar_ayuda(self):
        d = Dialogo(self.app, f"Ayuda: {self.titulo}", 520, 380)
        ctk.CTkLabel(d.cuerpo, text=self.titulo, font=self.app.F["subtitulo"], text_color=T.TINTA, anchor="w").pack(fill="x")
        ctk.CTkLabel(d.cuerpo, text=self.ayuda, justify="left", anchor="w", wraplength=460, text_color=T.TEXTO).pack(fill="x", pady=10)
        d.boton("Entendido", d.destroy)

    def abrir_orden(self, sid):
        DetalleOrden(self.app, int(sid), al_cerrar=self.refrescar)

    def refrescar(self):
        pass


# ===================================================================== tablero (administración)
class VistaTablero(Vista):
    titulo = "Tablero del taller"
    ayuda = (
        "• Los recuadros de color son atajos: haz clic para ver la lista filtrada.\n"
        "• «Recepción en mostrador» abre una orden para el cliente que llega al taller.\n"
        "• Los pagos informados por Yape o Plin esperan tu confirmación en «Pagos por verificar».\n"
        "• En «Reportes» puedes exportar todas las órdenes a Excel."
    )

    def construir(self):
        self.subtitulo = date.today().strftime("%d/%m/%Y")
        T.boton(self.acciones, "Nueva orden en mostrador", lambda: self.app.navegar("recepcion")).pack(side="right")
        datos = self.app.consultar(
            lambda s, a: {
                "k": reportes.resumen(s),
                "meses": reportes.ingresos_por_mes(s),
                "estados": reportes.servicios_por_estado(s),
                "recientes": [fila_orden(x) for x in servicios.listar_servicios(s)[:10]],
            }
        )
        k = datos["k"]
        fila = ctk.CTkFrame(self.cuerpo, fg_color="transparent")
        fila.pack(fill="x", pady=(0, 14))
        kpis = [
            (k["activos"], "órdenes en el taller", T.TINTA_3, lambda: self.app.navegar("ordenes", activos=True)),
            (k["sin_tecnico"], "sin técnico asignado", T.FALLA if k["sin_tecnico"] else T.TINTA_3, lambda: self.app.navegar("ordenes", sin_tecnico=True)),
            (k["por_aprobar"], "esperan aprobación", T.AMBAR, lambda: self.app.navegar("ordenes", estado=E.ESPERA)),
            (k["listos"], "listos para entregar", T.OK, lambda: self.app.navegar("ordenes", estado=E.LISTO)),
            (k["pagos_por_verificar"], "pagos por verificar", T.AMBAR, lambda: self.app.navegar("pagos")),
            (k["stock_bajo"], "repuestos con stock bajo", T.FALLA if k["stock_bajo"] else T.TINTA_3, lambda: self.app.navegar("inventario", solo_bajo=True)),
        ]
        for i, (v, t, c, cmd) in enumerate(kpis):
            fila.grid_columnconfigure(i, weight=1, uniform="k")
            tarjeta_kpi(fila, v, t, c, cmd).grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))

        medio = ctk.CTkFrame(self.cuerpo, fg_color="transparent")
        medio.pack(fill="x", pady=(0, 14))
        medio.grid_columnconfigure(0, weight=3)
        medio.grid_columnconfigure(1, weight=2)
        p1 = panel(medio, f"Ingresos confirmados  ·  este mes {soles(k['ingresos_mes'])}  ·  por cobrar {soles(k['por_cobrar'])}")
        p1.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        GraficoBarras(p1, datos["meses"]).pack(fill="x", padx=12, pady=(0, 12))
        p2 = panel(medio, "Órdenes por estado")
        p2.grid(row=0, column=1, sticky="nsew")
        maximo = max(datos["estados"].values()) or 1
        for e, n in datos["estados"].items():
            f = ctk.CTkFrame(p2, fg_color="transparent")
            f.pack(fill="x", padx=16, pady=3)
            ctk.CTkLabel(f, text=e, width=150, anchor="w").pack(side="left")
            barra = ctk.CTkProgressBar(f, progress_color=E.COLOR[e], fg_color=T.PAPEL, height=12)
            barra.set(n / maximo)
            barra.pack(side="left", fill="x", expand=True, padx=8)
            ctk.CTkLabel(f, text=str(n), width=30, font=self.app.F["negrita"]).pack(side="left")

        p3 = panel(self.cuerpo, "Últimas órdenes (doble clic para abrir)")
        p3.pack(fill="x")
        self.tabla = Tabla(p3, COLUMNAS_ORDEN, self.abrir_orden, alto=8)
        self.tabla.pack(fill="x", padx=8, pady=(0, 8))
        self.tabla.cargar(datos["recientes"])

    def refrescar(self):
        self.app.navegar("inicio")


# ===================================================================== cola del técnico
class VistaCola(Vista):
    titulo = "Mi cola de trabajo"
    subtitulo = "Ordenada por urgencia y antigüedad. Doble clic para abrir una orden."
    ayuda = (
        "• «Por recibir»: órdenes nuevas sin técnico. Ábrela y pulsa «Tomar orden».\n"
        "• «Mis equipos»: lo que tienes en diagnóstico o reparación.\n"
        "• En cada orden aparece solo el siguiente paso que corresponde: recepción, cotización, control de calidad o entrega.\n"
        "• El cliente recibe un aviso en cada cambio de estado."
    )

    def construir(self, vista="mios"):
        T.boton(self.acciones, "Nueva orden en mostrador", lambda: self.app.navegar("recepcion")).pack(side="right")
        self.app.consejo(self.cuerpo, "Empieza por «Por recibir» para tomar equipos nuevos. Las órdenes de prioridad alta aparecen primero.").pack(fill="x", pady=(0, 10))
        self.vista = vista
        self.selector = ctk.CTkSegmentedButton(
            self.cuerpo,
            values=["Mis equipos", "Por recibir", "Listos para entregar"],
            command=self._cambiar,
            selected_color=T.TINTA,
            selected_hover_color=T.TINTA_2,
            unselected_color=T.BLANCO,
            unselected_hover_color=T.PAPEL,
            text_color=T.TEXTO,
            height=36,
        )
        self.selector.pack(anchor="w", pady=(0, 10))
        self.tabla = Tabla(self.cuerpo, COLUMNAS_ORDEN, self.abrir_orden, alto=16)
        self.tabla.pack(fill="both", expand=True)
        self.refrescar()

    def _cambiar(self, texto):
        self.vista = {"Mis equipos": "mios", "Por recibir": "recibir", "Listos para entregar": "listos"}[texto]
        self.refrescar()

    def refrescar(self):
        self.selector.set({"mios": "Mis equipos", "recibir": "Por recibir", "listos": "Listos para entregar"}[self.vista])
        self.tabla.cargar(self.app.consultar(lambda s, a: [fila_orden(x) for x in servicios.cola_tecnico(s, a, self.vista)]))
        self.app.actualizar_avisos()


# ===================================================================== órdenes
class VistaOrdenes(Vista):
    titulo = "Órdenes de servicio"
    subtitulo = "Doble clic en una fila para abrir la orden."
    ayuda = "• Busca por código, nombre del cliente, teléfono o falla.\n• Combina el filtro de estado con «Solo en el taller» o «Sin técnico».\n• Doble clic (o Enter) abre la orden con todas sus acciones."

    def construir(self, estado="", activos=False, sin_tecnico=False):
        T.boton(self.acciones, "Nueva orden en mostrador", lambda: self.app.navegar("recepcion")).pack(side="right")
        filtros = panel(self.cuerpo)
        filtros.pack(fill="x", pady=(0, 10))
        self.q = ctk.CTkEntry(filtros, placeholder_text="Buscar código, cliente, teléfono o falla", height=36, width=320, border_color=T.LINEA)
        self.q.pack(side="left", padx=12, pady=12)
        self.q.bind("<Return>", lambda _e: self.refrescar())
        self.estado = ctk.CTkOptionMenu(
            filtros,
            values=["Todos los estados", *E.TODOS],
            fg_color=T.BLANCO,
            button_color=T.LINEA,
            button_hover_color=T.AMBAR_2,
            text_color=T.TEXTO,
            command=lambda _v: self.refrescar(),
        )
        self.estado.set(estado or "Todos los estados")
        self.estado.pack(side="left", padx=6)
        self.activos = ctk.BooleanVar(value=activos)
        self.sin_tec = ctk.BooleanVar(value=sin_tecnico)
        ctk.CTkCheckBox(filtros, text="Solo en el taller", variable=self.activos, command=self.refrescar, fg_color=T.TINTA).pack(side="left", padx=10)
        ctk.CTkCheckBox(filtros, text="Sin técnico", variable=self.sin_tec, command=self.refrescar, fg_color=T.TINTA).pack(side="left", padx=4)
        T.boton(filtros, "Buscar", self.refrescar, "tinta", width=90).pack(side="left", padx=10)
        self.contador = ctk.CTkLabel(self.cuerpo, text="", text_color=T.TENUE, anchor="w")
        self.contador.pack(fill="x")
        self.tabla = Tabla(self.cuerpo, COLUMNAS_ORDEN, self.abrir_orden, alto=17)
        self.tabla.pack(fill="both", expand=True)
        self.refrescar()

    def refrescar(self):
        est = self.estado.get()
        filas = self.app.consultar(
            lambda s, a: [
                fila_orden(x)
                for x in servicios.listar_servicios(
                    s, estado=None if est.startswith("Todos") else est, texto=self.q.get(), solo_activos=self.activos.get(), sin_tecnico=self.sin_tec.get()
                )
            ]
        )
        self.contador.configure(text=f"{len(filas)} orden{'es' if len(filas) != 1 else ''}")
        self.tabla.cargar(filas)


class DetalleOrden(Dialogo):
    """Ficha de una orden con el siguiente paso según su estado y el rol del usuario."""

    def __init__(self, app, sid: int, al_cerrar=None):
        super().__init__(app, "Orden de servicio", 1000, 720)
        self.app, self.sid, self.al_cerrar = app, sid, al_cerrar
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.boton("Cerrar", self.cerrar, "sec")
        self.boton("Imprimir ticket", lambda: abrir_ticket(self.app, self.sid), "sec")
        self.boton("Avisar por WhatsApp", self.whatsapp, "sec")
        self.dibujar()

    def cerrar(self):
        self.destroy()
        if self.al_cerrar:
            self.al_cerrar()

    def whatsapp(self):
        url = self.app.consultar(
            lambda s, a: (
                lambda x: enlace_whatsapp(
                    x.cliente.telefono,
                    f"Hola {x.cliente.nombres}, te escribimos de ACDC Electronics por tu orden {x.codigo} ({x.equipo.descripcion}). Estado: {x.estado}."
                    + (f" Ya puedes recogerlo. Saldo: S/ {x.saldo:.2f}." if x.estado == E.LISTO else ""),
                )
            )(servicios.obtener_servicio(s, self.sid))
        )
        webbrowser.open(url)

    def _datos(self, s, a):
        x = servicios.obtener_servicio(s, self.sid)
        c = x.cotizacion
        alcanzado = next((E.FLUJO.index(h.estado_nuevo) for h in reversed(x.historial) if h.estado_nuevo in E.FLUJO), 0)
        return {
            "codigo": x.codigo,
            "equipo": x.equipo.descripcion,
            "estado": x.estado,
            "alcanzado": alcanzado,
            "cliente": x.cliente.nombre_completo,
            "telefono": x.cliente.telefono,
            "email": x.cliente.email,
            "direccion": x.cliente.direccion,
            "falla": x.falla,
            "accesorios": x.accesorios,
            "observaciones": x.observaciones,
            "prioridad": x.prioridad,
            "tecnico_id": x.tecnico_id,
            "tecnico": x.tecnico.nombre_completo if x.tecnico else "Sin asignar",
            "total": x.total,
            "pagado": x.pagado,
            "verificando": x.en_verificacion,
            "saldo": x.saldo,
            "cot": None
            if c is None
            else {"diag": c.diagnostico, "mo": c.mano_obra, "estado": c.estado, "lineas": [(d.cantidad, d.repuesto.nombre, d.subtotal) for d in c.detalle], "total": c.total},
            "pagos": [(p.fecha.strftime("%d/%m %H:%M"), p.metodo, p.monto, p.estado) for p in x.pagos],
            "historial": [(h.fecha.strftime("%d/%m/%Y %H:%M"), h.estado_nuevo, h.nota, h.usuario) for h in reversed(x.historial)],
            "dias": seguimiento.dias_en_taller(x),
            "repuestos": [(r.id, r.nombre, r.stock, r.precio) for r in inventario.listar_repuestos(s)],
            "tecnicos": [(t.id, t.nombre_completo) for t in auth.tecnicos(s)],
            "yo": a.id,
            "rol": a.rol,
        }

    def dibujar(self):
        for w in self.cuerpo.winfo_children():
            w.destroy()
        d = self.app.consultar(self._datos)
        self.title(f"{d['codigo']} · {d['equipo']}")
        F = self.app.F
        cab = ctk.CTkFrame(self.cuerpo, fg_color="transparent")
        cab.pack(fill="x")
        ctk.CTkLabel(cab, text=f"{d['codigo']}  ·  {d['equipo']}", font=F["titulo"], text_color=T.TINTA, anchor="w").pack(side="left")
        etiqueta_estado(cab, d["estado"]).pack(side="right")
        ctk.CTkLabel(self.cuerpo, text=f"{d['cliente']}  ·  {d['telefono']}  ·  {d['dias']} días en el taller  ·  técnico: {d['tecnico']}", text_color=T.TENUE, anchor="w").pack(
            fill="x"
        )
        Traza(self.cuerpo, d["estado"], d["alcanzado"]).pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(self.cuerpo, text=E.DESCRIPCION[d["estado"]], text_color=T.TENUE, anchor="w").pack(fill="x", pady=(0, 8))

        cols = ctk.CTkFrame(self.cuerpo, fg_color="transparent")
        cols.pack(fill="both", expand=True)
        cols.grid_columnconfigure(0, weight=3)
        cols.grid_columnconfigure(1, weight=2)
        izq = ctk.CTkFrame(cols, fg_color="transparent")
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        der = ctk.CTkFrame(cols, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew")

        paso = ctk.CTkFrame(izq, fg_color=T.PAPEL, corner_radius=10, border_width=2, border_color=T.AMBAR)
        paso.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(paso, text="Siguiente paso", font=F["subtitulo"], text_color=T.TINTA, anchor="w").pack(fill="x", padx=14, pady=(10, 4))
        self._siguiente_paso(paso, d)

        if d["cot"]:
            c = d["cot"]
            p = ctk.CTkFrame(izq, fg_color=T.PAPEL, corner_radius=10)
            p.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(p, text=f"Cotización ({c['estado'].lower()})", font=F["subtitulo"], text_color=T.TINTA, anchor="w").pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(p, text=c["diag"], wraplength=520, justify="left", anchor="w").pack(fill="x", padx=14)
            lineas = [f"Mano de obra: {soles(c['mo'])}"] + [f"{n} × {nom}: {soles(sub)}" for n, nom, sub in c["lineas"]]
            ctk.CTkLabel(p, text="\n".join(lineas) + f"\nTotal: {soles(c['total'])}", justify="left", anchor="w", font=F["normal"]).pack(fill="x", padx=14, pady=(4, 12))

        if d["total"]:
            p = ctk.CTkFrame(izq, fg_color=T.PAPEL, corner_radius=10)
            p.pack(fill="x")
            ctk.CTkLabel(p, text="Pagos", font=F["subtitulo"], text_color=T.TINTA, anchor="w").pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(p, text=f"Total {soles(d['total'])}   Confirmado {soles(d['pagado'])}   Saldo {soles(d['saldo'])}", anchor="w", font=F["negrita"]).pack(fill="x", padx=14)
            for f_, met, monto, est in d["pagos"]:
                ctk.CTkLabel(p, text=f"{f_}  {met}  {soles(monto)}  ({est})", text_color=T.TENUE, anchor="w").pack(fill="x", padx=14)
            pendiente = round(d["total"] - d["pagado"] - d["verificando"], 2)
            if d["estado"] in (E.REPARACION, E.LISTO) and pendiente > 0:
                fila = ctk.CTkFrame(p, fg_color="transparent")
                fila.pack(fill="x", padx=14, pady=(6, 12))
                monto = ctk.CTkEntry(fila, width=110, border_color=T.LINEA)
                monto.insert(0, f"{pendiente:.2f}")
                monto.pack(side="left")
                metodo = ctk.CTkOptionMenu(fila, values=list(METODOS_PAGO), width=140, fg_color=T.BLANCO, button_color=T.LINEA, button_hover_color=T.AMBAR_2, text_color=T.TEXTO)
                metodo.pack(side="left", padx=6)
                op = ctk.CTkEntry(fila, width=140, placeholder_text="N.º operación", border_color=T.LINEA)
                op.pack(side="left")
                T.boton(
                    fila,
                    "Registrar pago recibido",
                    lambda: self._accion(
                        lambda s, a: pagos.registrar_pago(s, self.sid, a, monto.get(), metodo.get(), op.get(), self.app.notificador), "Pago registrado y confirmado."
                    ),
                    "tinta",
                ).pack(side="left", padx=6)
            else:
                ctk.CTkLabel(p, text="").pack(pady=2)

        info = ctk.CTkFrame(der, fg_color=T.PAPEL, corner_radius=10)
        info.pack(fill="x", pady=(0, 10))
        texto = f"Cliente: {d['cliente']}\nTeléfono: {d['telefono']}\n{d['email'] or 'Sin correo'}\n{d['direccion']}\n\nFalla reportada:\n{d['falla']}"
        if d["accesorios"]:
            texto += f"\n\nAccesorios: {d['accesorios']}"
        if d["observaciones"]:
            texto += f"\nRecepción: {d['observaciones']}"
        ctk.CTkLabel(info, text=texto, justify="left", anchor="w", wraplength=330).pack(fill="x", padx=14, pady=12)

        if E.es_activo(d["estado"]):
            g = ctk.CTkFrame(der, fg_color=T.PAPEL, corner_radius=10)
            g.pack(fill="x", pady=(0, 10))
            ctk.CTkLabel(g, text="Gestión", font=F["subtitulo"], text_color=T.TINTA, anchor="w").pack(fill="x", padx=14, pady=(10, 4))
            if d["rol"] == "Admin" and d["tecnicos"]:
                nombres = {n: i for i, n in d["tecnicos"]}
                fila = ctk.CTkFrame(g, fg_color="transparent")
                fila.pack(fill="x", padx=14, pady=2)
                tec = ctk.CTkOptionMenu(fila, values=list(nombres), fg_color=T.BLANCO, button_color=T.LINEA, button_hover_color=T.AMBAR_2, text_color=T.TEXTO)
                tec.set(d["tecnico"] if d["tecnico"] in nombres else list(nombres)[0])
                tec.pack(side="left", fill="x", expand=True)
                T.boton(
                    fila, "Asignar", lambda: self._accion(lambda s, a: servicios.asignar_tecnico(s, self.sid, nombres[tec.get()], a), "Técnico asignado."), "sec", width=90
                ).pack(side="left", padx=6)
            fila = ctk.CTkFrame(g, fg_color="transparent")
            fila.pack(fill="x", padx=14, pady=4)
            pri = ctk.CTkOptionMenu(fila, values=list(PRIORIDADES), fg_color=T.BLANCO, button_color=T.LINEA, button_hover_color=T.AMBAR_2, text_color=T.TEXTO)
            pri.set(d["prioridad"])
            pri.pack(side="left", fill="x", expand=True)
            T.boton(
                fila, "Cambiar prioridad", lambda: self._accion(lambda s, a: servicios.cambiar_prioridad(s, self.sid, a, pri.get()), "Prioridad actualizada."), "sec", width=150
            ).pack(side="left", padx=6)
            if E.puede_pasar(d["estado"], E.CANCELADO):
                T.boton(g, "Cancelar orden", self._cancelar, "peligro").pack(anchor="w", padx=14, pady=(4, 12))

        h = ctk.CTkFrame(der, fg_color=T.PAPEL, corner_radius=10)
        h.pack(fill="x")
        ctk.CTkLabel(h, text="Historial", font=F["subtitulo"], text_color=T.TINTA, anchor="w").pack(fill="x", padx=14, pady=(10, 4))
        for fecha, est, nota, usuario in d["historial"]:
            ctk.CTkLabel(h, text=f"● {est}", text_color=E.COLOR.get(est, T.TINTA), font=F["negrita"], anchor="w").pack(fill="x", padx=14)
            ctk.CTkLabel(h, text=f"{nota}\n{fecha} · {usuario}", text_color=T.TENUE, font=F["chica"], anchor="w", justify="left", wraplength=320).pack(
                fill="x", padx=28, pady=(0, 6)
            )

    # ------------------------------------------------------------ pasos
    def _accion(self, fn, exito, formulario=None):
        ok, _ = self.app.ejecutar(fn, exito, formulario)
        if ok:
            self.dibujar()
        return ok

    def _siguiente_paso(self, m, d):
        est, propio = d["estado"], d["tecnico_id"] == d["yo"]
        puede = propio or d["rol"] == "Admin"
        cont = ctk.CTkFrame(m, fg_color="transparent")
        cont.pack(fill="x", padx=14, pady=(0, 12))
        nota = lambda t: ctk.CTkLabel(cont, text=t, anchor="w", justify="left", wraplength=540).pack(fill="x", pady=(0, 6))  # noqa: E731

        if est == E.REGISTRADO:
            if d["rol"] == "Tecnico" and not d["tecnico_id"]:
                nota("Esta orden no tiene técnico. Tómala para empezar a trabajarla.")
                T.boton(cont, "Tomar orden", lambda: self._accion(lambda s, a: servicios.tomar_servicio(s, self.sid, a), "La orden ahora es tuya.")).pack(anchor="w")
            elif puede:
                nota("Registra cómo llegó el equipo. Esto protege al cliente y al taller.")
                marcas = {}
                fila = ctk.CTkFrame(cont, fg_color="transparent")
                fila.pack(fill="x")
                for i, acc in enumerate(["Cargador", "Cable de poder", "Batería", "Control remoto", "Funda o estuche", "Chip / memoria"]):
                    v = ctk.BooleanVar(value=acc in (d["accesorios"] or ""))
                    ctk.CTkCheckBox(fila, text=acc, variable=v, fg_color=T.TINTA).grid(row=i // 3, column=i % 3, sticky="w", padx=4, pady=3)
                    marcas[acc] = v
                obs = ctk.CTkTextbox(cont, height=70, border_width=2, border_color=T.LINEA, fg_color=T.BLANCO)
                obs.pack(fill="x", pady=6)
                Tooltip(obs, "Estado físico: rayones, golpes, piezas faltantes, contraseña de acceso…")
                T.boton(
                    cont,
                    "Registrar recepción y pasar a diagnóstico",
                    lambda: self._accion(
                        lambda s, a: servicios.registrar_recepcion(s, self.sid, a, ", ".join(k for k, v in marcas.items() if v.get()), obs.get("1.0", "end").strip()),
                        "Recepción registrada. El equipo pasó a diagnóstico.",
                    ),
                ).pack(anchor="w")
            else:
                nota(f"Esta orden la tiene {d['tecnico']}.")
        elif est == E.DIAGNOSTICO:
            if not puede:
                nota(f"En diagnóstico con {d['tecnico']}.")
                return
            f = Formulario(cont, 2)
            f.pack(fill="x")
            f.area("diagnostico", "Diagnóstico técnico (en palabras que el cliente entienda)", alto=70)
            mo = f.texto("mano_obra", "Mano de obra (S/)", placeholder="60.00")
            ctk.CTkLabel(cont, text="Repuestos a usar (escribe la cantidad):", font=self.app.F["negrita"], anchor="w").pack(fill="x", pady=(6, 2))
            lista = ctk.CTkScrollableFrame(cont, height=150, fg_color=T.BLANCO)
            lista.pack(fill="x")
            cantidades = {}
            total = ctk.CTkLabel(cont, text="", font=self.app.F["negrita"], anchor="w")

            def recalcular(_e=None):
                try:
                    m_o = float((mo.get() or "0").replace(",", "."))
                except ValueError:
                    m_o = 0
                rep = sum((int(e.get()) if e.get().isdigit() else 0) * precio for (e, precio) in cantidades.values())
                total.configure(text=f"Repuestos {soles(rep)}   ·   Total cotización {soles(m_o + rep)}")

            for rid, nombre, stock, precio in d["repuestos"]:
                fila = ctk.CTkFrame(lista, fg_color="transparent")
                fila.pack(fill="x")
                ctk.CTkLabel(fila, text=nombre, anchor="w", width=260).pack(side="left")
                ctk.CTkLabel(fila, text=f"stock {stock}", text_color=T.FALLA if stock <= 1 else T.TENUE, width=70).pack(side="left")
                ctk.CTkLabel(fila, text=soles(precio), width=90).pack(side="left")
                e = ctk.CTkEntry(fila, width=60, border_color=T.LINEA, state="normal" if stock else "disabled")
                e.pack(side="left", padx=4, pady=2)
                e.bind("<KeyRelease>", recalcular)
                cantidades[rid] = (e, precio)
            mo.bind("<KeyRelease>", recalcular)
            total.pack(fill="x", pady=6)
            recalcular()
            T.boton(
                cont,
                "Enviar cotización al cliente",
                lambda: self._accion(
                    lambda s, a: cotizaciones.registrar_cotizacion(
                        s,
                        self.sid,
                        a,
                        f.valores()["diagnostico"],
                        f.valores()["mano_obra"],
                        [(rid, e.get()) for rid, (e, _) in cantidades.items() if e.get().strip()],
                        self.app.notificador,
                    ),
                    "Cotización enviada al cliente.",
                    f,
                ),
            ).pack(anchor="w")
        elif est == E.ESPERA:
            nota(f"El cliente tiene la cotización de {soles(d['total'])}. Si responde por teléfono o en persona, registra su decisión:")
            fila = ctk.CTkFrame(cont, fg_color="transparent")
            fila.pack(fill="x")
            T.boton(fila, "El cliente aprobó", lambda: self._responder(True), "ok").pack(side="left")
            T.boton(fila, "El cliente no aprobó", lambda: self._responder(False), "peligro").pack(side="left", padx=8)
            if puede:
                T.boton(fila, "Volver a diagnóstico", self._rehacer, "sec").pack(side="left")
        elif est == E.REPARACION:
            if not puede:
                nota(f"En reparación con {d['tecnico']}.")
                return
            nota("Antes de marcarlo como listo, completa el control de calidad:")
            pr, li = ctk.BooleanVar(), ctk.BooleanVar()
            ctk.CTkCheckBox(cont, text="Pruebas funcionales realizadas (uso real por al menos 15 min)", variable=pr, fg_color=T.TINTA).pack(anchor="w", pady=2)
            ctk.CTkCheckBox(cont, text="Limpieza y ensamblaje completo, sin piezas sueltas", variable=li, fg_color=T.TINTA).pack(anchor="w", pady=2)
            nt = ctk.CTkEntry(cont, placeholder_text="Nota para el cliente (opcional)", border_color=T.LINEA)
            nt.pack(fill="x", pady=6)
            T.boton(
                cont,
                "Marcar como listo para entrega",
                lambda: self._accion(
                    lambda s, a: entregas.terminar_reparacion(s, self.sid, a, pr.get(), li.get(), nt.get(), self.app.notificador), "Reparación terminada. Avisamos al cliente."
                ),
            ).pack(anchor="w")
        elif est == E.LISTO:
            if d["saldo"] > 0:
                nota(f"Falta cobrar {soles(d['saldo'])}. Registra el pago abajo antes de entregar.")
            else:
                nota("Pago completo. Entrega el equipo y pide al cliente que firme el ticket.")
            b = T.boton(cont, "Entregar equipo", self._entregar, "ok")
            b.pack(anchor="w")
            if d["saldo"] > 0:
                b.configure(state="disabled")
        elif est == E.ENTREGADO:
            nota("Equipo entregado. La garantía de 90 días está vigente desde la fecha de entrega.")
        else:
            nota("Orden cancelada. No hay acciones pendientes.")

    def _responder(self, aprobar):
        texto = "Registrarás que el cliente aprobó la cotización." if aprobar else "La orden se cancelará y los repuestos vuelven al stock."
        if confirmar(self, "Respuesta del cliente", texto, "Registrar"):
            self._accion(lambda s, a: cotizaciones.responder_cotizacion(s, self.sid, a, aprobar, self.app.notificador), "Respuesta registrada.")

    def _rehacer(self):
        self._accion(lambda s, a: cotizaciones.rehacer_diagnostico(s, self.sid, a, "Nueva revisión a pedido del cliente"), "La orden volvió a diagnóstico.")

    def _entregar(self):
        if confirmar(self, "Entregar equipo", "Se registrará la entrega y empieza la garantía de 90 días.", "Registrar entrega"):
            self._accion(lambda s, a: entregas.entregar(s, self.sid, a), "Equipo entregado.")

    def _cancelar(self):
        d = Dialogo(self, "Cancelar orden", 460, 260)
        ctk.CTkLabel(d.cuerpo, text="¿Por qué se cancela la orden?", font=self.app.F["negrita"], anchor="w").pack(fill="x")
        motivo = ctk.CTkEntry(d.cuerpo, border_color=T.LINEA, placeholder_text="Ej.: el cliente ya no desea la reparación")
        motivo.pack(fill="x", pady=8)

        def ok():
            if self._accion(lambda s, a: servicios.cancelar(s, self.sid, a, motivo.get()), "Orden cancelada."):
                d.destroy()

        d.boton("Cancelar orden", ok, "tinta")
        d.boton("Volver", d.destroy, "sec")


# ===================================================================== recepción en mostrador
class VistaRecepcion(Vista):
    titulo = "Recepción en mostrador"
    subtitulo = "Para clientes que llegan al taller, tengan o no cuenta en la web."
    ayuda = (
        "1. Busca al cliente por DNI, nombre o teléfono y selecciónalo en la lista.\n"
        "2. Si es nuevo, deja la búsqueda vacía y completa sus datos (nombres, apellidos, teléfono y dirección son obligatorios).\n"
        "3. Registra el equipo y la falla que cuenta el cliente.\n"
        "4. Al crear la orden se genera el código y puedes imprimir el ticket."
    )

    def construir(self):
        self.cliente_id = None
        p1 = panel(self.cuerpo, "1. Cliente")
        p1.pack(fill="x", pady=(0, 12))
        fila = ctk.CTkFrame(p1, fg_color="transparent")
        fila.pack(fill="x", padx=14)
        self.q = ctk.CTkEntry(fila, placeholder_text="Buscar por DNI, nombre o teléfono", height=36, border_color=T.LINEA)
        self.q.pack(side="left", fill="x", expand=True)
        self.q.bind("<Return>", lambda _e: self.buscar())
        T.boton(fila, "Buscar", self.buscar, "sec", width=100).pack(side="left", padx=8)
        self.resultados = Tabla(p1, [("nombre", "Cliente", 220), ("doc", "DNI/RUC", 110), ("tel", "Teléfono", 110), ("dir", "Dirección", 240)], self.elegir, alto=4)
        self.resultados.pack(fill="x", padx=8)
        self.lbl_elegido = ctk.CTkLabel(p1, text="Ningún cliente elegido: se registrará uno nuevo con los datos de abajo.", text_color=T.TENUE, anchor="w")
        self.lbl_elegido.pack(fill="x", padx=14, pady=(0, 6))
        self.form_cliente = Formulario(p1, 3)
        self.form_cliente.pack(fill="x", padx=8, pady=(0, 12))
        for n, et, kw in [
            ("nombres", "Nombres", {}),
            ("apellidos", "Apellidos", {}),
            ("documento", "DNI o RUC (opcional)", {}),
            ("telefono", "Celular", {}),
            ("direccion", "Dirección", {}),
            ("email", "Correo (opcional)", {"ayuda": "Si lo deja, recibirá avisos por correo."}),
        ]:
            self.form_cliente.texto(n, et, **kw)

        p2 = panel(self.cuerpo, "2. Equipo y falla")
        p2.pack(fill="x")
        self.form = Formulario(p2, 4)
        self.form.pack(fill="x", padx=8)
        self.form.opcion("tipo", "Tipo de equipo", TIPOS_EQUIPO)
        self.form.texto("marca", "Marca")
        self.form.texto("modelo", "Modelo (opcional)")
        self.form.texto("numero_serie", "N.º de serie (opcional)")
        self.form.opcion("tipo_servicio", "Tipo de servicio", TIPOS_SERVICIO)
        self.form.opcion("prioridad", "Prioridad", PRIORIDADES, "Normal")
        self.form.texto("accesorios", "Accesorios que deja", placeholder="Cargador, control remoto…")
        self.form.area("falla", "Falla que reporta el cliente", alto=80)
        T.boton(p2, "Crear orden e imprimir ticket", self.crear, "tinta").pack(anchor="w", padx=14, pady=(6, 16))

    def buscar(self):
        filas = self.app.consultar(
            lambda s, a: [(c.id, (c.nombre_completo, c.documento or "—", c.telefono, c.direccion), ()) for c in clientes.buscar_clientes(s, self.q.get(), 8)]
        )
        self.resultados.cargar(filas)
        if not filas:
            self.app.toast("No encontramos ese cliente. Registra sus datos en el formulario.", "info")

    def elegir(self, cid):
        self.cliente_id = int(cid)
        nombre = self.app.consultar(lambda s, a: clientes.obtener_cliente(s, self.cliente_id).nombre_completo)
        self.lbl_elegido.configure(text=f"Cliente elegido: {nombre}. (Doble clic en otro para cambiarlo.)", text_color=T.OK)
        self.form_cliente.pack_forget()

    def crear(self):
        datos = {**self.form_cliente.valores(), **self.form.valores()}

        def _crear(s, a):
            sv = servicios.recepcion_en_mostrador(s, datos, a, self.cliente_id, self.app.notificador)
            return sv.id, sv.codigo

        try:
            with self.app.sesion() as (s, a):
                sid, codigo = _crear(s, a)
        except ValidacionError as e:
            self.form_cliente.mostrar_errores(e.errores)
            self.form.mostrar_errores(e.errores)
            self.app.toast("Revisa los campos marcados en rojo.", "error")
            return
        except ReglaError as e:
            self.app.toast(str(e), "error")
            return
        self.form_cliente.mostrar_errores({})
        self.form.mostrar_errores({})
        d = Dialogo(self.app, "Orden creada", 460, 250)
        ctk.CTkLabel(d.cuerpo, text=codigo, font=ctk.CTkFont(size=34, weight="bold"), text_color=T.TINTA).pack(pady=(8, 4))
        ctk.CTkLabel(d.cuerpo, text="Entrega el ticket al cliente: con este código y su teléfono sigue el equipo en la web.", wraplength=400, text_color=T.TEXTO).pack()
        d.boton("Abrir orden", lambda: (d.destroy(), DetalleOrden(self.app, sid)), "sec")
        d.boton("Imprimir ticket", lambda: abrir_ticket(self.app, sid), "tinta")
        self.app.navegar("recepcion")


# ===================================================================== clientes
class VistaClientes(Vista):
    titulo = "Clientes"
    subtitulo = "Doble clic para ver o editar un cliente."
    ayuda = "• Busca por nombre, DNI, teléfono o correo.\n• «Registrar cliente» guarda solo sus datos; para abrir una orden usa «Recepción en mostrador».\n• En la ficha del cliente ves su historial de órdenes."

    def construir(self):
        T.boton(self.acciones, "Registrar cliente", lambda: self.editar(None)).pack(side="right")
        f = panel(self.cuerpo)
        f.pack(fill="x", pady=(0, 10))
        self.q = ctk.CTkEntry(f, placeholder_text="Buscar cliente", height=36, width=360, border_color=T.LINEA)
        self.q.pack(side="left", padx=12, pady=12)
        self.q.bind("<Return>", lambda _e: self.refrescar())
        T.boton(f, "Buscar", self.refrescar, "tinta", width=90).pack(side="left")
        self.tabla = Tabla(
            self.cuerpo,
            [("n", "Cliente", 220), ("d", "DNI/RUC", 110), ("t", "Teléfono", 110), ("dir", "Dirección", 260), ("eq", "Órdenes", 70), ("w", "Cuenta web", 90)],
            self.editar,
            alto=17,
        )
        self.tabla.pack(fill="both", expand=True)
        self.refrescar()

    def refrescar(self):
        self.tabla.cargar(
            self.app.consultar(
                lambda s, a: [
                    (c.id, (c.nombre_completo, c.documento or "—", c.telefono, c.direccion, len(c.servicios), "Sí" if c.usuario_id else "No"), ())
                    for c in clientes.buscar_clientes(s, self.q.get())
                ]
            )
        )

    def editar(self, cid):
        datos = (
            self.app.consultar(
                lambda s, a: (
                    lambda c: (
                        {"nombres": c.nombres, "apellidos": c.apellidos, "documento": c.documento or "", "telefono": c.telefono, "direccion": c.direccion, "email": c.email},
                        [fila_orden(x) for x in servicios.listar_servicios(s, cliente_id=c.id)],
                    )
                )(clientes.obtener_cliente(s, int(cid)))
            )
            if cid
            else ({}, [])
        )
        d = Dialogo(self.app, "Cliente" if cid else "Registrar cliente", 820, 620 if cid else 420)
        f = Formulario(d.cuerpo, 2)
        f.pack(fill="x")
        for n, et in [
            ("nombres", "Nombres"),
            ("apellidos", "Apellidos"),
            ("documento", "DNI o RUC (opcional)"),
            ("telefono", "Teléfono"),
            ("direccion", "Dirección"),
            ("email", "Correo (opcional)"),
        ]:
            f.texto(n, et, datos[0].get(n, ""))
        if cid:
            ctk.CTkLabel(d.cuerpo, text="Órdenes del cliente", font=self.app.F["subtitulo"], text_color=T.TINTA, anchor="w").pack(fill="x", pady=(10, 0))
            t = Tabla(d.cuerpo, COLUMNAS_ORDEN, lambda sid: DetalleOrden(self.app, int(sid)), alto=6)
            t.pack(fill="x")
            t.cargar(datos[1])

        def guardar():
            fn = (lambda s, a: clientes.actualizar_cliente(s, int(cid), f.valores(), a)) if cid else (lambda s, a: clientes.registrar_cliente(s, f.valores(), a) and None)
            ok, _ = self.app.ejecutar(fn, "Cliente guardado.", f)
            if ok:
                d.destroy()
                self.refrescar()

        d.boton("Guardar", guardar)
        d.boton("Cerrar", d.destroy, "sec")


# ===================================================================== inventario
class VistaInventario(Vista):
    titulo = "Inventario de repuestos"
    subtitulo = "En rojo: repuestos en su stock mínimo o debajo."
    ayuda = "• Los repuestos se descuentan solos al cotizar y vuelven si el cliente rechaza.\n• Usa «Ingreso / salida» para compras o mermas (números negativos para salidas).\n• Solo la administración puede crear o editar repuestos."

    def construir(self, solo_bajo=False):
        if self.app.rol == "Admin":
            T.boton(self.acciones, "Agregar repuesto", lambda: self.editar(None)).pack(side="right")
            T.boton(self.acciones, "Ingreso / salida", self.ajustar, "sec").pack(side="right", padx=8)
        f = panel(self.cuerpo)
        f.pack(fill="x", pady=(0, 10))
        self.q = ctk.CTkEntry(f, placeholder_text="Buscar repuesto", height=36, width=320, border_color=T.LINEA)
        self.q.pack(side="left", padx=12, pady=12)
        self.q.bind("<Return>", lambda _e: self.refrescar())
        self.bajo = ctk.BooleanVar(value=solo_bajo)
        ctk.CTkCheckBox(f, text="Solo stock bajo", variable=self.bajo, command=self.refrescar, fg_color=T.TINTA).pack(side="left", padx=8)
        T.boton(f, "Buscar", self.refrescar, "tinta", width=90).pack(side="left")
        self.tabla = Tabla(
            self.cuerpo,
            [("c", "Código", 90), ("n", "Repuesto", 260), ("cat", "Categoría", 120), ("s", "Stock", 70), ("m", "Mínimo", 70), ("p", "Precio", 90)],
            self.editar if self.app.rol == "Admin" else None,
            alto=17,
        )
        self.tabla.pack(fill="both", expand=True)
        self.refrescar()

    def refrescar(self):
        self.tabla.cargar(
            self.app.consultar(
                lambda s, a: [
                    (r.id, (r.codigo, r.nombre, r.categoria, r.stock, r.stock_minimo, soles(r.precio)), ("alerta",) if r.stock_bajo else ())
                    for r in inventario.listar_repuestos(s, self.q.get(), self.bajo.get())
                ]
            )
        )

    def editar(self, rid):
        v = (
            self.app.consultar(
                lambda s, a: (
                    lambda r: {"nombre": r.nombre, "categoria": r.categoria, "descripcion": r.descripcion, "stock": r.stock, "stock_minimo": r.stock_minimo, "precio": r.precio}
                )(s.get(Repuesto, int(rid)))
            )
            if rid
            else {}
        )
        d = Dialogo(self.app, "Editar repuesto" if rid else "Agregar repuesto", 560, 430)
        f = Formulario(d.cuerpo, 2)
        f.pack(fill="x")
        f.texto("nombre", "Nombre", v.get("nombre", ""), ancho_completo=True)
        f.texto("categoria", "Categoría", v.get("categoria", ""))
        f.texto("precio", "Precio unitario (S/)", v.get("precio", ""))
        f.texto("stock", "Stock", v.get("stock", ""))
        f.texto("stock_minimo", "Stock mínimo", v.get("stock_minimo", ""), ayuda="Te avisamos cuando el stock llegue a este número.")
        f.texto("descripcion", "Descripción", v.get("descripcion", ""), ancho_completo=True)

        def guardar():
            ok, _ = self.app.ejecutar(lambda s, a: inventario.guardar_repuesto(s, a, f.valores(), rid) and None, "Repuesto guardado.", f)
            if ok:
                d.destroy()
                self.refrescar()

        d.boton("Guardar", guardar)
        d.boton("Cancelar", d.destroy, "sec")

    def ajustar(self):
        rid = self.tabla.seleccion()
        if not rid:
            self.app.toast("Primero selecciona un repuesto en la tabla.", "info")
            return
        d = Dialogo(self.app, "Ingreso / salida de stock", 440, 300)
        f = Formulario(d.cuerpo, 1)
        f.pack(fill="x")
        f.texto("cantidad", "Cantidad (negativa para salidas)")
        f.texto("motivo", "Motivo", placeholder="Compra a proveedor, merma…")

        def guardar():
            v = f.valores()
            ok, _ = self.app.ejecutar(lambda s, a: inventario.ajustar_stock(s, a, rid, v["cantidad"], v["motivo"]) and None, "Stock actualizado.")
            if ok:
                d.destroy()
                self.refrescar()

        d.boton("Guardar movimiento", guardar)
        d.boton("Cancelar", d.destroy, "sec")


# ===================================================================== pagos
class VistaPagos(Vista):
    titulo = "Pagos por verificar"
    subtitulo = "Pagos de Yape, Plin o transferencia que informaron los clientes."
    ayuda = "• Busca el número de operación en la app del banco o billetera.\n• Si aparece, selecciona la fila y pulsa «Confirmar pago».\n• Si no, pulsa «Rechazar»: el cliente podrá registrarlo de nuevo."

    def construir(self):
        T.boton(self.acciones, "Confirmar pago", lambda: self.procesar(True), "ok").pack(side="right")
        T.boton(self.acciones, "Rechazar", lambda: self.procesar(False), "peligro").pack(side="right", padx=8)
        self.tabla = Tabla(
            self.cuerpo, [("f", "Fecha", 130), ("o", "Orden", 110), ("c", "Cliente", 200), ("m", "Método", 110), ("op", "N.º operación", 130), ("monto", "Monto", 100)], alto=17
        )
        self.tabla.pack(fill="both", expand=True)
        self.refrescar()

    def refrescar(self):
        filas = self.app.consultar(
            lambda s, a: [
                (p.id, (p.fecha.strftime("%d/%m/%Y %H:%M"), p.servicio.codigo, p.servicio.cliente.nombre_completo, p.metodo, p.numero_operacion or "—", soles(p.monto)), ())
                for p in pagos.pagos_por_estado(s)
            ]
        )
        self.tabla.cargar(filas)
        if not filas:
            self.app.toast("No hay pagos pendientes de verificar.", "info")

    def procesar(self, aprobar):
        pid = self.tabla.seleccion()
        if not pid:
            self.app.toast("Selecciona un pago de la lista.", "info")
            return
        if not aprobar and not confirmar(self.app, "Rechazar pago", "El cliente recibirá un aviso para registrarlo de nuevo.", "Rechazar pago"):
            return
        ok, _ = self.app.ejecutar(lambda s, a: pagos.verificar_pago(s, pid, a, aprobar, self.app.notificador) and None, "Pago confirmado." if aprobar else "Pago rechazado.")
        if ok:
            self.refrescar()
            self.app.actualizar_avisos()


# ===================================================================== agenda
class VistaAgenda(Vista):
    titulo = "Agenda de citas"
    subtitulo = "Citas confirmadas desde hoy. Los clientes agendan desde su cuenta web."

    def construir(self):
        T.boton(self.acciones, "Marcar atendida", lambda: self.cambiar("Atendida"), "ok").pack(side="right")
        T.boton(self.acciones, "Cancelar cita", lambda: self.cambiar("Cancelada"), "peligro").pack(side="right", padx=8)
        self.tabla = Tabla(self.cuerpo, [("f", "Fecha", 110), ("h", "Hora", 70), ("c", "Cliente", 220), ("t", "Teléfono", 120), ("m", "Motivo", 320)], alto=17)
        self.tabla.pack(fill="both", expand=True)
        self.refrescar()

    def refrescar(self):
        self.tabla.cargar(
            self.app.consultar(lambda s, a: [(c.id, (c.fecha.strftime("%d/%m/%Y"), c.hora, c.cliente.nombre_completo, c.cliente.telefono, c.motivo), ()) for c in citas.agenda(s)])
        )

    def cambiar(self, estado):
        cid = self.tabla.seleccion()
        if not cid:
            self.app.toast("Selecciona una cita.", "info")
            return
        ok, _ = self.app.ejecutar(lambda s, a: citas.cambiar_estado_cita(s, cid, a, estado) and None, f"Cita {estado.lower()}.")
        if ok:
            self.refrescar()


# ===================================================================== reportes
class VistaReportes(Vista):
    titulo = "Reportes"
    subtitulo = "Ingresos confirmados, rendimiento del equipo y exportación."

    def construir(self):
        T.boton(self.acciones, "Exportar órdenes a Excel (CSV)", self.exportar).pack(side="right")
        d = self.app.consultar(lambda s, a: {"k": reportes.resumen(s), "meses": reportes.ingresos_por_mes(s, 12), "tec": reportes.rendimiento_tecnicos(s)})
        fila = ctk.CTkFrame(self.cuerpo, fg_color="transparent")
        fila.pack(fill="x", pady=(0, 12))
        for i, (v, t, c) in enumerate(
            [
                (soles(d["k"]["ingresos_total"]), "ingresos confirmados", T.OK),
                (soles(d["k"]["por_cobrar"]), "por cobrar", T.AMBAR),
                (d["k"]["total_servicios"], "órdenes", T.TINTA_3),
                (d["k"]["satisfaccion"] or "—", "satisfacción / 5", T.TINTA_3),
            ]
        ):
            fila.grid_columnconfigure(i, weight=1, uniform="k")
            tarjeta_kpi(fila, v, t, c).grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
        p = panel(self.cuerpo, "Ingresos de los últimos 12 meses")
        p.pack(fill="x", pady=(0, 12))
        GraficoBarras(p, d["meses"], 240).pack(fill="x", padx=12, pady=(0, 12))
        p2 = panel(self.cuerpo, "Rendimiento por técnico")
        p2.pack(fill="x")
        t = Tabla(p2, [("t", "Técnico", 220), ("a", "En curso", 90), ("e", "Entregados", 90), ("f", "Cobrado", 120), ("s", "Satisfacción", 100)], alto=6)
        t.pack(fill="x", padx=8, pady=(0, 8))
        t.cargar([(i, (x["tecnico"], x["activos"], x["entregados"], soles(x["facturado"]), x["satisfaccion"] or "—"), ()) for i, x in enumerate(d["tec"])])

    def exportar(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=f"ordenes_acdc_{date.today()}.csv", filetypes=[("CSV para Excel", "*.csv")])
        if not ruta:
            return
        contenido = self.app.consultar(lambda s, a: reportes.exportar_servicios_csv(s))
        with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
            f.write(contenido)
        self.app.toast(f"Archivo guardado en {ruta}", "ok")
