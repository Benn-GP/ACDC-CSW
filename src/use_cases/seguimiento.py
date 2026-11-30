"""PBI-04 · Seguimiento de la orden: consulta pública con código y teléfono, y días en el taller."""

from datetime import datetime

from sqlalchemy.orm import Session

from src.domain.errores import ReglaError
from src.infrastructure.models import Servicio

from .servicios import obtener_por_codigo


def _solo_digitos(texto: str | None) -> str:
    """Deja solo los números: '+51 984 123 456' -> '51984123456'."""
    return "".join(ch for ch in (texto or "") if ch.isdigit())


def seguimiento_publico(s: Session, codigo: str, telefono: str) -> Servicio:
    """Consulta sin cuenta: código de orden + últimos 4 dígitos del teléfono del cliente."""
    sv = obtener_por_codigo(s, codigo)
    digitos = _solo_digitos(telefono)
    if sv is None or len(digitos) < 4 or not _solo_digitos(sv.cliente.telefono).endswith(digitos[-4:]):
        raise ReglaError("No encontramos una orden con ese código y teléfono. Revisa tu ticket.")
    return sv


def dias_en_taller(sv: Servicio, hoy: datetime | None = None) -> int:
    hoy = hoy or datetime.now()
    return max((hoy - sv.fecha_solicitud).days, 0)
