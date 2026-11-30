"""PBI-04 · Seguimiento de la orden: consulta pública con código y teléfono, y días en el taller."""

from datetime import datetime

from sqlalchemy.orm import Session

from src.domain.errores import ReglaError
from src.infrastructure.models import Servicio

from .servicios import obtener_por_codigo


def seguimiento_publico(s: Session, codigo: str, telefono: str) -> Servicio:
    """Consulta sin cuenta: código de orden + últimos 4 dígitos del teléfono del cliente."""
    sv = obtener_por_codigo(s, codigo)
    digitos = "".join(ch for ch in (telefono or "") if ch.isdigit())
    if sv is None or len(digitos) < 4 or not "".join(ch for ch in sv.cliente.telefono if ch.isdigit()).endswith(digitos[-4:]):
        raise ReglaError("No encontramos una orden con ese código y teléfono. Revisa tu ticket.")
    return sv


def dias_en_taller(sv: Servicio, hoy: datetime | None = None) -> int:
    hoy = hoy or datetime.now()
    return max((hoy - sv.fecha_solicitud).days, 0)
