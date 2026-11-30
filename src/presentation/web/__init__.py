"""Aplicación web (Flask). Atiende a clientes (portal) y al personal del taller (panel)."""

import os
import secrets
from datetime import date, datetime

from flask import Flask, abort, g, request, session

from src.domain import estados as E
from src.domain.catalogos import EMPRESA
from src.domain.pagos import fin_garantia
from src.infrastructure.arranque import preparar
from src.infrastructure.notificador import notificador_desde_entorno

from .nucleo import usuario_actual


def crear_app(url_bd: str | None = None, prueba: bool = False, notificador=None, con_datos: bool = True) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.update(
        SECRET_KEY=os.environ.get("ACDC_SECRET", "dev-acdc-2026"),
        TESTING=prueba,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.extensions["acdc_fabrica"] = preparar(url_bd, con_datos=con_datos)
    app.extensions["acdc_notificador"] = notificador or notificador_desde_entorno()

    from .rutas_admin import bp as admin_bp
    from .rutas_cliente import bp as cliente_bp
    from .rutas_publicas import bp as publico_bp
    from .rutas_taller import bp as taller_bp

    for bp in (publico_bp, cliente_bp, taller_bp, admin_bp):
        app.register_blueprint(bp)

    @app.before_request
    def _abrir():
        g.db = app.extensions["acdc_fabrica"]()
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        if request.method == "POST" and not app.config["TESTING"]:
            token = request.form.get("csrf") or request.headers.get("X-CSRF")
            if token != session["csrf"]:
                abort(400)

    @app.teardown_request
    def _cerrar(exc):
        db = g.pop("db", None)
        if db is not None:
            if exc is None:
                db.commit()
            else:
                db.rollback()
            db.close()

    @app.context_processor
    def _contexto():
        u = usuario_actual()
        from src.use_cases.reportes import avisos

        return {
            "u": u,
            "EMPRESA": EMPRESA,
            "E": E,
            "csrf": session.get("csrf", ""),
            "avisos_n": len(avisos(g.db, u)) if u else 0,
            "hoy": date.today(),
            "fin_garantia": fin_garantia,
        }

    @app.template_filter("soles")
    def _soles(v):
        return f"S/ {float(v or 0):,.2f}"

    @app.template_filter("fecha")
    def _fecha(v):
        if not v:
            return "—"
        if isinstance(v, datetime):
            return v.strftime("%d/%m/%Y %H:%M")
        if isinstance(v, date):
            return v.strftime("%d/%m/%Y")
        return str(v)

    @app.template_filter("dia")
    def _dia(v):
        return v.strftime("%d/%m/%Y") if v else "—"

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def _error(e):
        from flask import render_template

        mensajes = {
            400: "La página expiró o el formulario no es válido. Vuelve atrás y envíalo otra vez.",
            403: "Tu cuenta no tiene acceso a esta sección.",
            404: "No encontramos esa página u orden.",
        }
        return render_template("error.html", codigo=e.code, mensaje=mensajes.get(e.code, "Ocurrió un error.")), e.code

    @app.get("/salud")
    def salud():
        return {"ok": True}

    return app
