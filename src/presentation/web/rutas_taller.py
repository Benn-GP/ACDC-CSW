"""Panel del taller (técnicos y administración): órdenes, recepción, clientes, inventario y agenda."""

from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from src.domain import estados as E
from src.domain.catalogos import METODOS_PAGO, PRIORIDADES, TIPOS_EQUIPO, TIPOS_SERVICIO
from src.domain.codigos import enlace_whatsapp
from src.use_cases import auth, citas, clientes, cotizaciones, entregas, inventario, pagos, reportes, seguimiento, servicios

from .nucleo import ejecutar, notificador, requiere, usuario_actual

bp = Blueprint("taller", __name__, url_prefix="/taller")
PERSONAL = ("Admin", "Tecnico")


@bp.get("/")
@requiere(*PERSONAL)
def inicio():
    u = usuario_actual()
    if u.rol == "Admin":
        return render_template(
            "taller/tablero.html",
            k=reportes.resumen(g.db),
            por_estado=reportes.servicios_por_estado(g.db),
            meses=reportes.ingresos_por_mes(g.db),
            tipos=reportes.equipos_mas_atendidos(g.db),
            recientes=servicios.listar_servicios(g.db)[:7],
            agenda=citas.agenda(g.db)[:5],
        )
    vista = request.args.get("vista", "mios")
    cuentas = {v: len(servicios.cola_tecnico(g.db, u, v)) for v in ("mios", "recibir", "listos")}
    return render_template("taller/cola.html", lista=servicios.cola_tecnico(g.db, u, vista), vista=vista, cuentas=cuentas)


@bp.get("/ordenes")
@requiere(*PERSONAL)
def ordenes():
    f = request.args
    lista = servicios.listar_servicios(
        g.db,
        estado=f.get("estado") or None,
        texto=f.get("q", ""),
        solo_activos=f.get("activos") == "1",
        sin_tecnico=f.get("sin_tecnico") == "1",
        tecnico_id=int(f["tecnico"]) if f.get("tecnico", "").isdigit() else None,
    )
    return render_template("taller/ordenes.html", lista=lista, f=f, tecnicos=auth.tecnicos(g.db))


@bp.route("/ordenes/<int:sid>", methods=["GET", "POST"])
@requiere(*PERSONAL)
def orden(sid):
    u = usuario_actual()
    sv = servicios.obtener_servicio(g.db, sid)
    errores = {}
    if request.method == "POST":
        f, a, n = request.form, request.form.get("accion"), notificador()
        repuestos = [(k[4:], v) for k, v in f.items() if k.startswith("rep_") and v.strip() not in ("", "0")]
        acciones = {
            "tomar": (lambda: servicios.tomar_servicio(g.db, sid, u), "La orden ahora es tuya. Registra la recepción para empezar."),
            "asignar": (lambda: servicios.asignar_tecnico(g.db, sid, f.get("tecnico_id", ""), u), "Técnico asignado."),
            "recepcion": (
                lambda: servicios.registrar_recepcion(g.db, sid, u, ", ".join(f.getlist("accesorios")) or f.get("otros", ""), f.get("observaciones", "")),
                "Recepción registrada. El equipo pasó a diagnóstico.",
            ),
            "cotizar": (lambda: cotizaciones.registrar_cotizacion(g.db, sid, u, f.get("diagnostico", ""), f.get("mano_obra", ""), repuestos, n), "Cotización enviada al cliente."),
            "aprobar_tel": (lambda: cotizaciones.responder_cotizacion(g.db, sid, u, True, n), "Aprobación registrada. Empieza la reparación."),
            "rechazar_tel": (lambda: cotizaciones.responder_cotizacion(g.db, sid, u, False, n), "Rechazo registrado. La orden quedó cancelada."),
            "rehacer": (lambda: cotizaciones.rehacer_diagnostico(g.db, sid, u, f.get("motivo", "")), "La orden volvió a diagnóstico."),
            "terminar": (
                lambda: entregas.terminar_reparacion(g.db, sid, u, bool(f.get("pruebas")), bool(f.get("limpieza")), f.get("nota", ""), n),
                "Reparación terminada. Avisamos al cliente.",
            ),
            "pago": (lambda: pagos.registrar_pago(g.db, sid, u, f.get("monto"), f.get("metodo", ""), f.get("operacion", ""), n), "Pago registrado y confirmado."),
            "entregar": (lambda: entregas.entregar(g.db, sid, u), "Equipo entregado. La garantía empieza hoy."),
            "cancelar": (lambda: servicios.cancelar(g.db, sid, u, f.get("motivo", "")), "Orden cancelada."),
            "prioridad": (lambda: servicios.cambiar_prioridad(g.db, sid, u, f.get("prioridad", "")), "Prioridad actualizada."),
        }
        if a not in acciones:
            abort(400)
        ok, _, errores = ejecutar(*acciones[a])
        if ok:
            return redirect(url_for("taller.orden", sid=sid))
    mensaje = f"Hola {sv.cliente.nombres}, te escribimos de ACDC Electronics por tu orden {sv.codigo} ({sv.equipo.descripcion}). Estado: {sv.estado}."
    if sv.estado == E.LISTO:
        mensaje += f" Ya puedes recogerlo. Saldo: S/ {sv.saldo:.2f}."
    return render_template(
        "taller/orden.html",
        sv=sv,
        err=errores,
        form=request.form,
        repuestos=inventario.listar_repuestos(g.db),
        tecnicos=auth.tecnicos(g.db),
        metodos=METODOS_PAGO,
        prioridades=PRIORIDADES,
        whatsapp=enlace_whatsapp(sv.cliente.telefono, mensaje),
        dias=seguimiento.dias_en_taller(sv),
    )


@bp.route("/recepcion", methods=["GET", "POST"])
@requiere(*PERSONAL)
def recepcion():
    """Atención en mostrador: buscar o registrar al cliente y abrir la orden en un solo paso."""
    u = usuario_actual()
    errores, val = {}, {"tipo_servicio": "Reparación", "prioridad": "Normal"}
    q = request.args.get("q", "")
    elegido = clientes.obtener_cliente(g.db, request.values["cliente_id"]) if request.values.get("cliente_id", "").isdigit() else None
    if request.method == "POST":
        val = request.form.to_dict()

        ok, sv, errores = ejecutar(lambda: servicios.recepcion_en_mostrador(g.db, val, u, elegido.id if elegido else None, notificador()))
        if ok:
            return redirect(url_for("taller.orden", sid=sv.id, ticket=1))
    encontrados = clientes.buscar_clientes(g.db, q, 8) if q else []
    return render_template(
        "taller/recepcion.html", err=errores, val=val, q=q, encontrados=encontrados, elegido=elegido, tipos=TIPOS_EQUIPO, servicios=TIPOS_SERVICIO, prioridades=PRIORIDADES
    )


@bp.route("/clientes", methods=["GET", "POST"])
@requiere(*PERSONAL)
def lista_clientes():
    errores, val = {}, {}
    if request.method == "POST":
        val = request.form.to_dict()
        ok, c, errores = ejecutar(lambda: clientes.registrar_cliente(g.db, val, usuario_actual()), "Cliente registrado.")
        if ok:
            return redirect(url_for("taller.cliente", cid=c.id))
    q = request.args.get("q", "")
    return render_template("taller/clientes.html", lista=clientes.buscar_clientes(g.db, q), q=q, err=errores, val=val, abrir=bool(errores))


@bp.route("/clientes/<int:cid>", methods=["GET", "POST"])
@requiere(*PERSONAL)
def cliente(cid):
    c = clientes.obtener_cliente(g.db, cid)
    errores = {}
    if request.method == "POST":
        ok, _, errores = ejecutar(lambda: clientes.actualizar_cliente(g.db, cid, request.form.to_dict(), usuario_actual()), "Datos del cliente actualizados.")
        if ok:
            return redirect(url_for("taller.cliente", cid=cid))
    val = (
        request.form.to_dict()
        if errores
        else {"nombres": c.nombres, "apellidos": c.apellidos, "telefono": c.telefono, "direccion": c.direccion, "documento": c.documento or "", "email": c.email}
    )
    return render_template("taller/cliente.html", c=c, err=errores, val=val, ordenes=servicios.listar_servicios(g.db, cliente_id=cid))


@bp.route("/inventario", methods=["GET", "POST"])
@requiere(*PERSONAL)
def repuestos():
    u = usuario_actual()
    errores, val = {}, {}
    editar = request.values.get("editar", "")
    if request.method == "POST":
        if u.rol != "Admin":
            abort(403)
        f, a = request.form, request.form.get("accion")
        if a == "ajustar":
            ejecutar(lambda: inventario.ajustar_stock(g.db, u, f.get("id"), f.get("cantidad"), f.get("motivo", "")), "Stock actualizado.")
            return redirect(url_for("taller.repuestos"))
        if a == "eliminar":
            ejecutar(lambda: inventario.eliminar_repuesto(g.db, u, f.get("id")), "Repuesto eliminado.")
            return redirect(url_for("taller.repuestos"))
        val = f.to_dict()
        ok, _, errores = ejecutar(lambda: inventario.guardar_repuesto(g.db, u, val, f.get("id") or None), "Repuesto guardado.")
        if ok:
            return redirect(url_for("taller.repuestos"))
    elif editar.isdigit():
        from src.infrastructure.models import Repuesto

        r = g.db.get(Repuesto, int(editar))
        if r:
            val = {"id": r.id, "nombre": r.nombre, "descripcion": r.descripcion, "categoria": r.categoria, "stock": r.stock, "stock_minimo": r.stock_minimo, "precio": r.precio}
    lista = inventario.listar_repuestos(g.db, request.args.get("q", ""), request.args.get("bajo") == "1")
    return render_template("taller/inventario.html", lista=lista, err=errores, val=val, abrir=bool(val or errores))


@bp.route("/agenda", methods=["GET", "POST"])
@requiere(*PERSONAL)
def agenda():
    if request.method == "POST":
        ejecutar(lambda: citas.cambiar_estado_cita(g.db, request.form.get("id"), usuario_actual(), request.form.get("estado", "")), "Cita actualizada.")
        return redirect(url_for("taller.agenda"))
    return render_template("taller/agenda.html", lista=citas.agenda(g.db))
