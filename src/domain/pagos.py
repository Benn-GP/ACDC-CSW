"""Reglas de pago y entrega."""

from datetime import date, timedelta

from . import estados as E
from .catalogos import METODOS_PAGO
from .errores import ReglaError

ESTADOS_PAGABLES = (E.REPARACION, E.LISTO)


def validar_pago(estado_servicio: str, total: float, pagado: float, monto: float, metodo: str, operacion: str = "") -> None:
    """Un pago es válido si la orden está aprobada, el monto cubre lo pendiente y hay número de operación
    cuando el pago es digital."""
    if estado_servicio not in ESTADOS_PAGABLES:
        raise ReglaError("Solo se paga cuando la cotización fue aprobada.", "orden")
    if metodo not in METODOS_PAGO:
        raise ReglaError("Elige un método de pago válido.", "metodo")
    pendiente = round(total - pagado, 2)
    if pendiente <= 0:
        raise ReglaError("Esta orden ya está pagada.", "orden")
    if monto <= 0:
        raise ReglaError("El monto debe ser mayor que 0.", "monto")
    if round(monto, 2) > pendiente:
        raise ReglaError(f"El monto supera lo pendiente (S/ {pendiente:.2f}).", "monto")
    if metodo != "Efectivo" and len((operacion or "").strip()) < 4:
        raise ReglaError("Escribe el número de operación (mínimo 4 caracteres).", "operacion")


def puede_entregar(estado_servicio: str, total: float, pagado_verificado: float) -> None:
    E.validar_transicion(estado_servicio, E.ENTREGADO)
    if round(pagado_verificado, 2) < round(total, 2):
        faltan = round(total - pagado_verificado, 2)
        raise ReglaError(f"No se puede entregar: falta confirmar S/ {faltan:.2f} de pago.")


def fin_garantia(fecha_entrega: date, dias: int) -> date:
    return fecha_entrega + timedelta(days=dias)


def en_garantia(fecha_entrega: date | None, dias: int, hoy: date) -> bool:
    if fecha_entrega is None:
        return False
    return fecha_entrega <= hoy <= fin_garantia(fecha_entrega, dias)
