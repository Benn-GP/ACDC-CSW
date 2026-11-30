"""PBI-10 · Control de calidad y entrega con garantía (solo con el pago completo y confirmado)."""

from datetime import date

from sqlalchemy.orm import Session

from src.domain import estados as E
from src.domain.errores import ReglaError
from src.domain.pagos import puede_entregar
from src.infrastructure.models import Servicio, Usuario
from src.infrastructure.notificador import Notificador

from ._comun import exigir_rol
from .servicios import _avisar, _cambiar_estado, _exigir_tecnico_asignado, obtener_servicio


def terminar_reparacion(s: Session, servicio_id: int, actor: Usuario, pruebas_ok: bool, limpieza_ok: bool, nota: str = "", notificador: Notificador | None = None) -> Servicio:
    sv = obtener_servicio(s, servicio_id)
    _exigir_tecnico_asignado(sv, actor)
    if not (pruebas_ok and limpieza_ok):
        raise ReglaError("Marca las pruebas funcionales y la limpieza antes de terminar.", "pruebas")
    _cambiar_estado(s, sv, E.LISTO, actor, f"Control de calidad aprobado. {nota}".strip())
    _avisar(notificador, sv, "Tu equipo está listo", f"Tu {sv.equipo.descripcion} está listo. Saldo a pagar: S/ {sv.saldo:.2f}.")
    return sv


def entregar(s: Session, servicio_id: int, actor: Usuario, hoy: date | None = None) -> Servicio:
    exigir_rol(actor, "Admin", "Tecnico")
    sv = obtener_servicio(s, servicio_id)
    puede_entregar(sv.estado, sv.total, sv.pagado)
    sv.fecha_entrega = hoy or date.today()
    _cambiar_estado(s, sv, E.ENTREGADO, actor, f"Entregado con garantía de {sv.garantia_dias} días")
    return sv
