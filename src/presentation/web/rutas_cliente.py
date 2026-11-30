"""Portal del cliente: registrar equipos, seguir reparaciones, aprobar, pagar, calificar y agendar."""

from datetime import date, timedelta

from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from src.domain import estados as E
from src.domain.catalogos import HORAS_CITA, METODOS_PAGO, PRIORIDADES, TIPOS_EQUIPO, TIPOS_SERVICIO
from src.use_cases import citas, clientes, cotizaciones, encuestas, pagos, servicios

from .nucleo import ejecutar, notificador, requiere, usuario_actual

bp = Blueprint("cliente", __name__, url_prefix="/cliente")


def _cliente():
    return clientes.cliente_de_usuario(g.db, usuario_actual())


def _mi_orden(sid):
    sv = servicios.obtener_servicio(g.db, sid)
    if sv.cliente.usuario_id != usuario_actual().id:
        abort(404)
    return sv


@bp.get("/")
@requiere("Cliente")
def panel():
    c = _cliente()
    ordenes = servicios.listar_servicios(g.db, cliente_id=c.id)
    activas = [x for x in ordenes if E.es_activo(x.estado)]
    proxima = next(iter(x for x in citas.citas_de_cliente(g.db, c.id)[::-1] if x.estado == "Confirmada" and x.fecha >= date.today()), None)
    return render_template("cliente/panel.html", c=c, activas=activas, recientes=ordenes[:6], proxima=proxima, por_aprobar=[x for x in activas if x.estado == E.ESPERA])


@bp.route("/solicitar", methods=["GET", "POST"])
@requiere("Cliente")
def solicitar():
    c = _cliente()
    errores, val = {}, {"tipo_servicio": "Reparación", "prioridad": "Normal"}
    if request.method == "POST":
        val = request.form.to_dict()
        ok, sv, errores = ejecutar(lambda: servicios.registrar_solicitud(g.db, c, val, usuario_actual(), "Web", notificador()))
        if ok:
            return redirect(url_for("cliente.orden", sid=sv.id, nueva=1))
    return render_template("cliente/solicitar.html", c=c, err=errores, val=val, tipos=TIPOS_EQUIPO, servicios=TIPOS_SERVICIO, prioridades=PRIORIDADES)


@bp.get("/ordenes")
@requiere("Cliente")
def ordenes():
    est = request.args.get("estado", "")
    lista = servicios.listar_servicios(g.db, cliente_id=_cliente().id, estado=est or None)
    return render_template("cliente/ordenes.html", lista=lista, est=est)


@bp.route("/ordenes/<int:sid>", methods=["GET", "POST"])
@requiere("Cliente")
def orden(sid):
    sv = _mi_orden(sid)
    u = usuario_actual()
    errores = {}
    if request.method == "POST":
        a, f = request.form.get("accion"), request.form
        acciones = {
            "aprobar": (lambda: cotizaciones.responder_cotizacion(g.db, sid, u, True, notificador()), "Aprobaste la cotización. Empezamos la reparación."),
            "rechazar": (lambda: cotizaciones.responder_cotizacion(g.db, sid, u, False, notificador()), "Registramos que no deseas la reparación. Puedes recoger tu equipo."),
            "pagar": (lambda: pagos.registrar_pago(g.db, sid, u, f.get("monto"), f.get("metodo", ""), f.get("operacion", "")), "Pago informado. El taller lo confirmará en breve."),
            "calificar": (lambda: encuestas.calificar(g.db, sid, u, f.get("puntaje"), f.get("comentario", "")), "Gracias por tu calificación."),
            "cancelar": (lambda: servicios.cancelar(g.db, sid, u, f.get("motivo", "")), "Orden cancelada."),
        }
        if a not in acciones:
            abort(400)
        ok, _, errores = ejecutar(*acciones[a])
        if ok:
            return redirect(url_for("cliente.orden", sid=sid))
    return render_template("cliente/orden.html", sv=sv, err=errores, metodos=METODOS_PAGO, nueva=request.args.get("nueva"), form=request.form)


@bp.route("/citas", methods=["GET", "POST"])
@requiere("Cliente")
def mis_citas():
    c = _cliente()
    errores, val = {}, {}
    if request.method == "POST":
        if request.form.get("accion") == "cancelar":
            ejecutar(lambda: citas.cambiar_estado_cita(g.db, request.form.get("id"), usuario_actual(), "Cancelada"), "Cita cancelada.")
            return redirect(url_for("cliente.mis_citas"))
        val = request.form.to_dict()
        ok, _, errores = ejecutar(
            lambda: citas.agendar_cita(g.db, c, val.get("fecha", ""), val.get("hora", ""), val.get("motivo", ""), actor=usuario_actual()), "Cita confirmada. Te esperamos."
        )
        if ok:
            return redirect(url_for("cliente.mis_citas"))
    fecha_sel = request.values.get("fecha") or ""
    libres = None
    if fecha_sel:
        try:
            libres = citas.horas_disponibles(g.db, date.fromisoformat(fecha_sel))
        except ValueError:
            libres = None
    return render_template(
        "cliente/citas.html",
        lista=citas.citas_de_cliente(g.db, c.id),
        horas=HORAS_CITA,
        libres=libres,
        err=errores,
        val=val or {"fecha": fecha_sel},
        min_fecha=date.today().isoformat(),
        max_fecha=(date.today() + timedelta(days=60)).isoformat(),
    )
