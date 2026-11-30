"""Reglas de agenda de citas del taller."""

from datetime import date

from .catalogos import HORAS_CITA
from .errores import ReglaError


def validar_cita(fecha: str, hora: str, hoy: date) -> date:
    try:
        d = date.fromisoformat((fecha or "").strip())
    except ValueError:
        raise ReglaError("Elige una fecha válida.", "fecha") from None
    if d < hoy:
        raise ReglaError("Elige una fecha desde hoy.", "fecha")
    if (d - hoy).days > 60:
        raise ReglaError("Solo se puede agendar hasta 60 días adelante.", "fecha")
    if d.weekday() == 6:
        raise ReglaError("No atendemos los domingos. Elige de lunes a sábado.", "fecha")
    if hora not in HORAS_CITA:
        raise ReglaError("Elige una de las horas disponibles.", "hora")
    return d


def horas_libres(ocupadas: list[str]) -> list[str]:
    return [h for h in HORAS_CITA if h not in set(ocupadas)]
