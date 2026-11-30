"""PBI-10 · Encuesta de satisfacción al cerrar el servicio."""

from sqlalchemy.orm import Session

from src.domain import estados as E
from src.domain.errores import ReglaError
from src.infrastructure.models import Encuesta, Servicio, Usuario

from ._comun import obtener, registrar_bitacora


def calificar(s: Session, servicio_id: int, cliente: Usuario, puntaje, comentario: str = "") -> Encuesta:
    sv = obtener(s, Servicio, servicio_id, "No se encontró la orden de servicio.")
    if sv.cliente.usuario_id != cliente.id:
        raise ReglaError("Esta orden no pertenece a tu cuenta.")
    if sv.estado not in (E.LISTO, E.ENTREGADO):
        raise ReglaError("Podrás calificar cuando el equipo esté listo.")
    try:
        p = int(puntaje)
    except (TypeError, ValueError):
        raise ReglaError("Elige de 1 a 5 estrellas.", "puntaje") from None
    if not 1 <= p <= 5:
        raise ReglaError("Elige de 1 a 5 estrellas.", "puntaje")
    if len(comentario or "") > 300:
        raise ReglaError("El comentario admite hasta 300 caracteres.", "comentario")
    enc = sv.encuesta or Encuesta(servicio=sv, puntaje=p)
    enc.puntaje, enc.comentario = p, (comentario or "").strip()
    s.add(enc)
    registrar_bitacora(s, cliente, f"Calificó {sv.codigo} con {p} estrellas")
    return enc
