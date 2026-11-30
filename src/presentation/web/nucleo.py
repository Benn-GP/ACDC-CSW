"""Piezas compartidas de la web: sesión, permisos y manejo uniforme de errores de negocio."""

from functools import wraps

from flask import abort, flash, g, redirect, request, session, url_for

from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.models import Usuario

INICIO = {"Cliente": "cliente.panel", "Tecnico": "taller.inicio", "Admin": "taller.inicio"}


def usuario_actual() -> Usuario | None:
    if "uid" not in session or "db" not in g:
        return None
    if "_u" not in g:
        u = g.db.get(Usuario, session["uid"])
        g._u = u if u and u.activo else None
    return g._u


def requiere(*roles):
    def deco(f):
        @wraps(f)
        def envoltura(*a, **k):
            u = usuario_actual()
            if u is None:
                flash("Ingresa a tu cuenta para continuar.", "info")
                return redirect(url_for("publico.login", siguiente=request.path))
            if roles and u.rol not in roles:
                abort(403)
            return f(*a, **k)

        return envoltura

    return deco


def notificador():
    from flask import current_app

    return current_app.extensions["acdc_notificador"]


def ejecutar(funcion, exito: str | None = None):
    """Ejecuta un caso de uso; confirma y avisa si sale bien, o revierte y devuelve los errores por campo."""
    try:
        resultado = funcion()
        g.db.commit()
        if exito:
            flash(exito, "ok")
        return True, resultado, {}
    except ValidacionError as e:
        g.db.rollback()
        flash("Revisa los campos marcados en rojo.", "error")
        return False, None, e.errores
    except ReglaError as e:
        g.db.rollback()
        flash(str(e), "error")
        return False, None, {e.campo: str(e)} if e.campo else {}


def volver(destino: str | None = None):
    return redirect(destino or request.referrer or request.url)
