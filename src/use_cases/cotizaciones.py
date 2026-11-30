"""★ PBI-05 · Diagnóstico, cotización (mano de obra + repuestos) y respuesta del cliente."""

from sqlalchemy.orm import Session

from src.domain import estados as E
from src.domain.cotizacion import LineaRepuesto, cotizar
from src.domain.errores import ReglaError, ValidacionError
from src.domain.validaciones import numero
from src.infrastructure.models import Cotizacion, DetalleRepuesto, Repuesto, Servicio, Usuario, ahora
from src.infrastructure.notificador import Notificador

from ._comun import exigir_rol
from .servicios import _avisar, _cambiar_estado, _devolver_stock, _exigir_tecnico_asignado, obtener_servicio


def registrar_cotizacion(
    s: Session,
    servicio_id: int,
    actor: Usuario,
    diagnostico: str,
    mano_obra,
    repuestos: list[tuple[int, int]] | None = None,
    notificador: Notificador | None = None,
) -> Cotizacion:
    """El técnico registra el diagnóstico y la cotización. Los repuestos se reservan del inventario."""
    sv = obtener_servicio(s, servicio_id)
    _exigir_tecnico_asignado(sv, actor)
    errores = {}
    diag = (diagnostico or "").strip()
    if len(diag) < 10:
        errores["diagnostico"] = "Describe el diagnóstico con al menos 10 caracteres."
    try:
        mo = numero(mano_obra)
    except ValueError:
        errores["mano_obra"] = "La mano de obra debe ser un número."
        mo = 0.0
    lineas, filas = [], []
    for rep_id, cant in repuestos or []:
        try:
            cant = int(cant)
        except (TypeError, ValueError):
            errores["repuestos"] = "Las cantidades deben ser números enteros."
            continue
        if cant == 0:
            continue
        r = s.get(Repuesto, int(rep_id))
        if r is None:
            errores["repuestos"] = "Uno de los repuestos ya no existe."
            continue
        lineas.append(LineaRepuesto(r.nombre, cant, r.precio, r.stock))
        filas.append((r, cant))
    if errores:
        raise ValidacionError(errores)
    E.validar_transicion(sv.estado, E.ESPERA)
    try:
        resultado = cotizar(mo, lineas)
    except ReglaError as e:
        raise ValidacionError({e.campo or "mano_obra": str(e)}) from None
    cot = Cotizacion(
        servicio=sv,
        tecnico_id=actor.id,
        diagnostico=diag,
        mano_obra=resultado.mano_obra,
        total_repuestos=resultado.total_repuestos,
        total=resultado.total,
    )
    for r, cant in filas:
        cot.detalle.append(DetalleRepuesto(repuesto=r, cantidad=cant, precio_unitario=r.precio))
        r.stock -= cant
    s.add(cot)
    _cambiar_estado(s, sv, E.ESPERA, actor, f"Diagnóstico: {diag[:120]} · Total S/ {resultado.total:.2f}")
    _avisar(notificador, sv, "Cotización lista", f"Diagnóstico: {diag}\nTotal: S/ {resultado.total:.2f}\nIngresa a tu cuenta para aprobarla o rechazarla.")
    s.flush()
    return cot


def responder_cotizacion(s: Session, servicio_id: int, actor: Usuario, aprobar: bool, notificador: Notificador | None = None) -> Servicio:
    """El cliente (o el taller en su nombre, por teléfono) aprueba o rechaza la cotización."""
    sv = obtener_servicio(s, servicio_id)
    if actor.rol == "Cliente" and (sv.cliente.usuario_id != actor.id):
        raise ReglaError("Esta orden no pertenece a tu cuenta.")
    exigir_rol(actor, "Cliente", "Admin", "Tecnico")
    cot = sv.cotizacion
    if sv.estado != E.ESPERA or cot is None or cot.estado != "Pendiente":
        raise ReglaError("Esta cotización ya fue respondida.")
    cot.respondida_en = ahora()
    if aprobar:
        cot.estado = "Aprobada"
        _cambiar_estado(s, sv, E.REPARACION, actor, f"Cotización aprobada por S/ {cot.total:.2f}")
        _avisar(notificador, sv, "Reparación en curso", "Aprobaste la cotización. Ya estamos reparando tu equipo.")
    else:
        cot.estado = "Rechazada"
        _devolver_stock(cot)
        _cambiar_estado(s, sv, E.CANCELADO, actor, "Cotización rechazada: el equipo se devuelve sin reparar")
        _avisar(notificador, sv, "Cotización rechazada", "Registramos que no deseas la reparación. Puedes recoger tu equipo en el taller.")
    return sv


def rehacer_diagnostico(s: Session, servicio_id: int, actor: Usuario, motivo: str) -> Servicio:
    """Si el cliente pide otra opción, la cotización pendiente se anula y vuelve a diagnóstico."""
    sv = obtener_servicio(s, servicio_id)
    _exigir_tecnico_asignado(sv, actor)
    cot = sv.cotizacion
    if sv.estado != E.ESPERA or cot is None:
        raise ReglaError("Solo se puede rehacer una cotización pendiente.")
    cot.estado = "Rechazada"
    _devolver_stock(cot)
    _cambiar_estado(s, sv, E.DIAGNOSTICO, actor, f"Nueva revisión: {motivo or 'a pedido del cliente'}")
    return sv
