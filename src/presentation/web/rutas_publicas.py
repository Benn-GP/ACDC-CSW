"""Portada, seguimiento sin cuenta, catálogo reacondicionado, asistente y cuentas."""

from flask import Blueprint, abort, flash, g, jsonify, redirect, render_template, request, session, url_for

from src.domain import chatbot
from src.domain.errores import ReglaError
from src.use_cases import auth, reacondicionados, reportes, servicios
from src.use_cases import seguimiento as seg

from .nucleo import INICIO, ejecutar, requiere, usuario_actual

bp = Blueprint("publico", __name__)


@bp.get("/")
def portada():
    r = reportes.resumen(g.db)
    return render_template("portada.html", equipos=reacondicionados.publicados(g.db)[:3], kpi=r)


@bp.route("/seguimiento", methods=["GET", "POST"])
def seguimiento():
    sv, err = None, None
    codigo = (request.values.get("codigo") or "").strip()
    telefono = (request.values.get("telefono") or "").strip()
    if codigo:
        try:
            sv = seg.seguimiento_publico(g.db, codigo, telefono)
        except ReglaError as e:
            err = str(e)
    return render_template("seguimiento.html", sv=sv, err=err, codigo=codigo, telefono=telefono)


@bp.route("/reacondicionados", methods=["GET", "POST"])
def catalogo():
    errores, val = {}, {}
    if request.method == "POST":
        val = request.form.to_dict()
        ok, _, errores = ejecutar(
            lambda: reacondicionados.solicitar_informacion(g.db, request.form.get("equipo_id"), val), "Solicitud enviada. Te contactaremos por WhatsApp o correo."
        )
        if ok:
            return redirect(url_for("publico.catalogo"))
    u = usuario_actual()
    if u and not val:
        val = {"nombre": u.nombre_completo, "email": u.email, "telefono": u.telefono}
    return render_template("catalogo.html", equipos=reacondicionados.publicados(g.db), err=errores, val=val, abierto=request.form.get("equipo_id"))


@bp.post("/asistente")
def asistente():
    return jsonify(chatbot.responder((request.get_json(silent=True) or {}).get("mensaje", "")))


@bp.route("/ingresar", methods=["GET", "POST"])
def login():
    if usuario_actual():
        return redirect(url_for(INICIO[usuario_actual().rol]))
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "")
        try:
            u = auth.iniciar_sesion(g.db, email, request.form.get("clave", ""))
            g.db.commit()
            session.clear()
            session["uid"] = u.id
            flash(f"Hola, {u.nombres}. Qué bueno verte.", "ok")
            sig = request.args.get("siguiente", "")
            return redirect(sig if sig.startswith("/") and not sig.startswith("//") else url_for(INICIO[u.rol]))
        except ReglaError as e:
            g.db.commit()  # guarda el intento fallido en la bitácora
            flash(str(e), "error")
    return render_template("login.html", email=email)


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if usuario_actual():
        return redirect(url_for(INICIO[usuario_actual().rol]))
    errores, val = {}, {}
    if request.method == "POST":
        val = request.form.to_dict()
        ok, u, errores = ejecutar(lambda: auth.registrar_cuenta(g.db, val))
        if ok:
            session.clear()
            session["uid"] = u.id
            flash("Cuenta creada. Ya puedes registrar tu primer equipo.", "ok")
            return redirect(url_for("cliente.panel"))
        val.pop("clave", None)
        val.pop("confirmar", None)
    return render_template("registro.html", err=errores, val=val)


@bp.post("/salir")
def salir():
    session.clear()
    flash("Cerraste sesión.", "ok")
    return redirect(url_for("publico.portada"))


@bp.route("/perfil", methods=["GET", "POST"])
@requiere()
def perfil():
    u = usuario_actual()
    errores = {}
    if request.method == "POST":
        if request.form.get("accion") == "clave":
            ok, _, errores = ejecutar(lambda: auth.cambiar_clave(g.db, u, request.form.get("actual", ""), request.form.get("nueva", "")), "Contraseña actualizada.")
        else:
            ok, _, errores = ejecutar(lambda: auth.actualizar_perfil(g.db, u, request.form.to_dict()), "Datos actualizados.")
        if ok:
            return redirect(url_for("publico.perfil"))
    val = {"nombres": u.nombres, "apellidos": u.apellidos, "telefono": u.telefono, "direccion": u.cliente.direccion if u.cliente else ""}
    if request.method == "POST" and request.form.get("accion") != "clave":
        val = request.form.to_dict()
    return render_template("perfil.html", err=errores, val=val)


@bp.get("/avisos")
@requiere()
def avisos():
    return render_template("avisos.html", lista=reportes.avisos(g.db, usuario_actual()))


@bp.get("/ticket/<int:sid>")
@requiere()
def ticket(sid):
    """Ticket de recepción / comprobante imprimible."""
    u = usuario_actual()
    sv = servicios.obtener_servicio(g.db, sid)
    if u.rol == "Cliente" and sv.cliente.usuario_id != u.id:
        abort(404)
    return render_template("ticket.html", sv=sv)
