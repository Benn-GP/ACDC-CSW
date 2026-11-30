"""Piezas compartidas por los casos de uso: bitácora, permisos y búsqueda segura."""

from sqlalchemy.orm import Session

from src.domain.errores import ReglaError
from src.infrastructure.models import Bitacora, Usuario


def quien(actor: Usuario | None) -> str:
    return actor.email if actor else "Sistema"


def registrar_bitacora(s: Session, actor: Usuario | str | None, accion: str) -> None:
    usuario = actor if isinstance(actor, str) else quien(actor)
    s.add(Bitacora(usuario=usuario, accion=accion[:300]))


def exigir_rol(actor: Usuario | None, *roles: str) -> Usuario:
    if actor is None:
        raise ReglaError("Inicia sesión para continuar.")
    if actor.rol not in roles:
        raise ReglaError("No tienes permiso para realizar esta acción.")
    return actor


def obtener(s: Session, modelo, ident, mensaje: str = "No se encontró el registro."):
    try:
        obj = s.get(modelo, int(ident))
    except (TypeError, ValueError):
        obj = None
    if obj is None:
        raise ReglaError(mensaje)
    return obj
