"""PBI-07 · Agenda de citas para dejar o recoger equipos."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.domain.citas import horas_libres, validar_cita
from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.models import Cita, Cliente, Usuario

from ._comun import exigir_rol, obtener, registrar_bitacora


def horas_disponibles(s: Session, fecha: date) -> list[str]:
    ocupadas = s.scalars(select(Cita.hora).where(Cita.fecha == fecha, Cita.estado == "Confirmada"))
    return horas_libres(list(ocupadas))


def agendar_cita(s: Session, cliente: Cliente, fecha: str, hora: str, motivo: str, hoy: date | None = None, actor: Usuario | None = None) -> Cita:
    hoy = hoy or date.today()
    try:
        d = validar_cita(fecha, hora, hoy)
    except ReglaError as e:
        raise ValidacionError({e.campo or "fecha": str(e)}) from None
    m = (motivo or "").strip()
    if len(m) < 5:
        raise ValidacionError({"motivo": "Cuéntanos el motivo de la cita (mínimo 5 caracteres)."})
    if hora not in horas_disponibles(s, d):
        raise ValidacionError({"hora": "Ese horario ya está ocupado. Elige otra hora."})
    c = Cita(cliente=cliente, fecha=d, hora=hora, motivo=m[:120])
    s.add(c)
    registrar_bitacora(s, actor, f"Cita {d.isoformat()} {hora} para {cliente.nombre_completo}")
    s.flush()
    return c


def cambiar_estado_cita(s: Session, cita_id: int, actor: Usuario, estado: str) -> Cita:
    c = obtener(s, Cita, cita_id, "Cita no encontrada.")
    if estado not in ("Cancelada", "Atendida"):
        raise ReglaError("Estado de cita no válido.")
    if actor.rol == "Cliente":
        if c.cliente.usuario_id != actor.id or estado != "Cancelada":
            raise ReglaError("No puedes modificar esta cita.")
    else:
        exigir_rol(actor, "Admin", "Tecnico")
    if c.estado != "Confirmada":
        raise ReglaError("La cita ya no está confirmada.")
    c.estado = estado
    registrar_bitacora(s, actor, f"Cita {c.fecha} {c.hora}: {estado}")
    return c


def citas_de_cliente(s: Session, cliente_id: int) -> list[Cita]:
    return list(s.scalars(select(Cita).where(Cita.cliente_id == cliente_id).order_by(Cita.fecha.desc(), Cita.hora)))


def agenda(s: Session, desde: date | None = None) -> list[Cita]:
    desde = desde or date.today()
    return list(s.scalars(select(Cita).where(Cita.fecha >= desde, Cita.estado == "Confirmada").order_by(Cita.fecha, Cita.hora)))
