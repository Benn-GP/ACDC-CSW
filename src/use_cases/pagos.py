"""PBI-06 · Registro y verificación de pagos (Efectivo, Yape, Plin, transferencia)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.errores import ReglaError, ValidacionError
from src.domain.pagos import validar_pago
from src.domain.validaciones import numero
from src.infrastructure.models import Pago, Servicio, Usuario
from src.infrastructure.notificador import Notificador

from ._comun import exigir_rol, obtener, registrar_bitacora


def registrar_pago(s: Session, servicio_id: int, actor: Usuario, monto, metodo: str, operacion: str = "", notificador: Notificador | None = None) -> Pago:
    """El cliente informa un pago digital (queda «Verificando»). Si lo registra el taller, queda verificado al instante."""
    sv = obtener(s, Servicio, servicio_id, "No se encontró la orden de servicio.")
    if actor.rol == "Cliente" and sv.cliente.usuario_id != actor.id:
        raise ReglaError("Esta orden no pertenece a tu cuenta.")
    try:
        m = round(numero(monto), 2)
    except ValueError:
        raise ValidacionError({"monto": "El monto debe ser un número."}) from None
    try:
        validar_pago(sv.estado, sv.total, sv.pagado + sv.en_verificacion, m, metodo, operacion)
    except ReglaError as e:
        raise ValidacionError({e.campo or "monto": str(e)}) from None
    personal = actor.rol in ("Admin", "Tecnico")
    p = Pago(
        servicio=sv,
        monto=m,
        metodo=metodo,
        numero_operacion=(operacion or "").strip()[:30],
        estado="Verificado" if personal else "Verificando",
        verificado_por=actor.email if personal else "",
    )
    s.add(p)
    registrar_bitacora(s, actor, f"Pago {metodo} de S/ {m:.2f} para {sv.codigo} ({p.estado})")
    s.flush()
    if personal and notificador and sv.cliente.email:
        notificador.enviar(sv.cliente.email, f"[{sv.codigo}] Pago recibido", f"Recibimos tu pago de S/ {m:.2f}. Saldo: S/ {sv.saldo:.2f}.")
    return p


def verificar_pago(s: Session, pago_id: int, admin: Usuario, aprobar: bool, notificador: Notificador | None = None) -> Pago:
    exigir_rol(admin, "Admin")
    p = obtener(s, Pago, pago_id, "Pago no encontrado.")
    if p.estado != "Verificando":
        raise ReglaError("Ese pago ya fue procesado.")
    p.estado = "Verificado" if aprobar else "Rechazado"
    p.verificado_por = admin.email
    registrar_bitacora(s, admin, f"{'Verificó' if aprobar else 'Rechazó'} el pago de S/ {p.monto:.2f} de {p.servicio.codigo}")
    if notificador and p.servicio.cliente.email:
        texto = "Confirmamos tu pago." if aprobar else "No pudimos confirmar tu pago. Revisa el número de operación y regístralo otra vez."
        notificador.enviar(p.servicio.cliente.email, f"[{p.servicio.codigo}] Pago {p.estado.lower()}", texto)
    return p


def pagos_por_estado(s: Session, estado: str | None = "Verificando") -> list[Pago]:
    q = select(Pago).order_by(Pago.fecha.desc())
    if estado:
        q = q.where(Pago.estado == estado)
    return list(s.scalars(q))


def pagos_de_cliente(s: Session, cliente_id: int) -> list[Pago]:
    return list(s.scalars(select(Pago).join(Servicio).where(Servicio.cliente_id == cliente_id).order_by(Pago.fecha.desc())))
