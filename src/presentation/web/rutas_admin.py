"""Administración: pagos, usuarios, reacondicionados, reportes y bitácora."""

from datetime import date

from flask import Blueprint, Response, g, redirect, render_template, request, url_for

from src.domain.catalogos import ROLES
from src.infrastructure.models import EquipoReacondicionado
from src.use_cases import auth, pagos, reacondicionados, reportes

from .nucleo import ejecutar, notificador, requiere, usuario_actual

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/pagos", methods=["GET", "POST"])
@requiere("Admin")
def lista_pagos():
    if request.method == "POST":
        aprobar = request.form.get("accion") == "confirmar"
        ejecutar(
            lambda: pagos.verificar_pago(g.db, request.form.get("id"), usuario_actual(), aprobar, notificador()),
            "Pago confirmado." if aprobar else "Pago rechazado. El cliente podrá registrarlo otra vez.",
        )
        return redirect(url_for("admin.lista_pagos"))
    est = request.args.get("estado", "Verificando")
    return render_template("admin/pagos.html", lista=pagos.pagos_por_estado(g.db, None if est == "todos" else est), est=est)


@bp.route("/usuarios", methods=["GET", "POST"])
@requiere("Admin")
def usuarios():
    u = usuario_actual()
    errores, val = {}, {}
    if request.method == "POST":
        f, a = request.form, request.form.get("accion")
        if a == "rol":
            ejecutar(lambda: auth.cambiar_rol(g.db, u, f.get("id"), f.get("rol", "")), "Rol actualizado.")
            return redirect(url_for("admin.usuarios"))
        if a == "activo":
            ejecutar(lambda: auth.cambiar_activo(g.db, u, f.get("id"), f.get("valor") == "1"), "Cuenta actualizada.")
            return redirect(url_for("admin.usuarios"))
        val = f.to_dict()
        ok, _, errores = ejecutar(lambda: auth.crear_personal(g.db, u, val), "Usuario creado. Comparte la contraseña inicial en persona.")
        if ok:
            return redirect(url_for("admin.usuarios"))
        val.pop("clave", None)
    rol = request.args.get("rol", "")
    return render_template("admin/usuarios.html", lista=auth.listar_usuarios(g.db, rol or None), rol=rol, roles=ROLES, err=errores, val=val, abrir=bool(errores))


@bp.route("/reacondicionados", methods=["GET", "POST"])
@requiere("Admin")
def reacond():
    u = usuario_actual()
    errores, val = {}, {}
    if request.method == "POST":
        f, a = request.form, request.form.get("accion")
        if a == "publicar":
            ejecutar(lambda: reacondicionados.cambiar_publicacion(g.db, u, f.get("id"), f.get("valor") == "1"), "Publicación actualizada.")
            return redirect(url_for("admin.reacond"))
        if a == "atender":
            ejecutar(lambda: reacondicionados.atender_solicitud(g.db, u, f.get("id")), "Solicitud marcada como atendida.")
            return redirect(url_for("admin.reacond"))
        val = f.to_dict()
        ok, _, errores = ejecutar(lambda: reacondicionados.guardar_equipo(g.db, u, val, f.get("id") or None), "Equipo guardado.")
        if ok:
            return redirect(url_for("admin.reacond"))
    elif request.args.get("editar", "").isdigit():
        e = g.db.get(EquipoReacondicionado, int(request.args["editar"]))
        if e:
            val = {
                k: getattr(e, k)
                for k in ("id", "nombre", "categoria", "marca", "modelo", "descripcion", "estado_tecnico", "precio", "precio_referencial", "stock", "garantia_dias")
            }
    return render_template(
        "admin/reacondicionados.html", lista=reacondicionados.todos(g.db), solicitudes=reacondicionados.solicitudes(g.db), err=errores, val=val, abrir=bool(val or errores)
    )


@bp.get("/reportes")
@requiere("Admin")
def reportes_vista():
    return render_template(
        "admin/reportes.html",
        k=reportes.resumen(g.db),
        meses=reportes.ingresos_por_mes(g.db, 12),
        tecnicos=reportes.rendimiento_tecnicos(g.db),
        tipos=reportes.equipos_mas_atendidos(g.db, 10),
        por_estado=reportes.servicios_por_estado(g.db),
    )


@bp.get("/reportes/servicios.csv")
@requiere("Admin")
def exportar():
    contenido = "﻿" + reportes.exportar_servicios_csv(g.db)  # BOM para que Excel lea las tildes
    return Response(contenido, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename=servicios_{date.today()}.csv"})


@bp.get("/bitacora")
@requiere("Admin")
def bitacora():
    q = request.args.get("q", "")
    return render_template("admin/bitacora.html", lista=reportes.bitacora(g.db, q), q=q)
