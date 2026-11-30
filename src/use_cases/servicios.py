"""★ PBI-03 · Órdenes de servicio: registro (web y mostrador), asignación, recepción, consultas y cancelación.

La cotización está en cotizaciones.py (PBI-05), la entrega en entregas.py (PBI-10)
y el seguimiento público en seguimiento.py (PBI-04).
"""

from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from src.domain import estados as E
from src.domain.catalogos import GARANTIA_DIAS, PRIORIDADES, TIPOS_SERVICIO
from src.domain.codigos import codigo_orden, normalizar_codigo
from src.domain.errores import ReglaError, ValidacionError
from src.domain.validaciones import Campo, validar, validar_cliente
from src.infrastructure.models import Cliente, Cotizacion, HistorialEstado, Servicio, Usuario
from src.infrastructure.notificador import Notificador

from ._comun import exigir_rol, obtener, quien, registrar_bitacora
from .clientes import REGLAS_EQUIPO, registrar_cliente, registrar_equipo

REGLAS_SOLICITUD = {
    "tipo_servicio": Campo("Tipo de servicio", tipo="opcion", opciones=TIPOS_SERVICIO),
    "prioridad": Campo("Prioridad", tipo="opcion", opciones=PRIORIDADES),
    "falla": Campo("Falla o requerimiento", minimo=10, maximo=500),
}


# ---------------------------------------------------------------- utilidades
def siguiente_codigo(s: Session, anio: int | None = None) -> str:
    anio = anio or date.today().year
    prefijo = f"OS-{anio}-"
    ultimo = s.scalar(select(func.max(Servicio.codigo)).where(Servicio.codigo.like(prefijo + "%")))
    n = int(ultimo.rsplit("-", 1)[1]) + 1 if ultimo else 1
    return codigo_orden(anio, n)


def _avisar(notificador: Notificador | None, servicio: Servicio, asunto: str, mensaje: str) -> None:
    if notificador and servicio.cliente.email:
        notificador.enviar(servicio.cliente.email, f"[{servicio.codigo}] {asunto}", f"Hola {servicio.cliente.nombres}:\n\n{mensaje}\n\nACDC Electronics")


def _cambiar_estado(s: Session, sv: Servicio, destino: str, actor: Usuario | None, nota: str = "") -> None:
    E.validar_transicion(sv.estado, destino)
    s.add(HistorialEstado(servicio=sv, estado_anterior=sv.estado, estado_nuevo=destino, usuario=quien(actor), nota=nota[:500]))
    registrar_bitacora(s, actor, f"{sv.codigo}: {sv.estado} → {destino}")
    sv.estado = destino


def _exigir_tecnico_asignado(sv: Servicio, actor: Usuario) -> None:
    exigir_rol(actor, "Tecnico", "Admin")
    if actor.rol == "Tecnico" and sv.tecnico_id != actor.id:
        raise ReglaError("Toma este equipo primero para poder trabajarlo.")


def obtener_servicio(s: Session, servicio_id: int) -> Servicio:
    return obtener(s, Servicio, servicio_id, "No se encontró la orden de servicio.")


def obtener_por_codigo(s: Session, codigo: str) -> Servicio | None:
    return s.scalar(select(Servicio).where(Servicio.codigo == normalizar_codigo(codigo)))


# ---------------------------------------------------------------- ★ PBI-03
def registrar_solicitud(
    s: Session,
    cliente: Cliente,
    datos: dict,
    actor: Usuario | None = None,
    canal: str = "Web",
    notificador: Notificador | None = None,
) -> Servicio:
    """Registra el equipo del cliente y abre la orden en estado «Registrado» con un código OS-AAAA-NNNN."""
    errores = {}
    try:
        v = validar(datos, REGLAS_SOLICITUD)
    except ValidacionError as e:
        errores.update(e.errores)
        v = {}
    equipo = None
    if datos.get("equipo_id"):
        equipo = next((e for e in cliente.equipos if str(e.id) == str(datos["equipo_id"])), None)
        if equipo is None:
            errores["equipo_id"] = "Ese equipo no pertenece al cliente."
    else:
        try:
            equipo = registrar_equipo(s, cliente.id, datos)
        except ValidacionError as e:
            errores.update(e.errores)
    if errores:
        raise ValidacionError(errores)
    sv = Servicio(
        codigo=siguiente_codigo(s),
        cliente=cliente,
        equipo=equipo,
        tipo_servicio=v["tipo_servicio"],
        prioridad=v["prioridad"],
        falla=v["falla"],
        canal=canal if canal in ("Web", "Taller") else "Web",
        accesorios=(datos.get("accesorios") or "")[:200],
        diagnostico_chatbot=(datos.get("diagnostico_chatbot") or "")[:200],
        acepta_reacondicionado=bool(datos.get("acepta_reacondicionado")),
        estado=E.REGISTRADO,
        garantia_dias=GARANTIA_DIAS,
    )
    s.add(sv)
    s.flush()
    s.add(HistorialEstado(servicio=sv, estado_nuevo=E.REGISTRADO, usuario=quien(actor), nota=f"Solicitud registrada ({sv.canal})"))
    registrar_bitacora(s, actor, f"Nueva orden {sv.codigo}: {equipo.descripcion}")
    _avisar(notificador, sv, "Recibimos tu solicitud", f"Registramos tu {equipo.descripcion}. Tu código de seguimiento es {sv.codigo}.")
    return sv


def recepcion_en_mostrador(s: Session, datos: dict, actor: Usuario, cliente_id: int | None = None, notificador: Notificador | None = None) -> Servicio:
    """Atención en el taller: registra (si hace falta) al cliente y abre su orden en una sola operación.
    Valida todo el formulario a la vez para mostrar todos los errores juntos."""
    exigir_rol(actor, "Admin", "Tecnico")
    errores: dict[str, str] = {}
    if not cliente_id:
        try:
            validar_cliente(datos)
        except ValidacionError as e:
            errores.update(e.errores)
    reglas = dict(REGLAS_SOLICITUD)
    if not datos.get("equipo_id"):
        reglas.update(REGLAS_EQUIPO)
    try:
        validar(datos, reglas)
    except ValidacionError as e:
        errores.update(e.errores)
    if errores:
        raise ValidacionError(errores)
    cliente = obtener(s, Cliente, cliente_id, "Cliente no encontrado.") if cliente_id else registrar_cliente(s, datos, actor)
    return registrar_solicitud(s, cliente, datos, actor, "Taller", notificador)


# ---------------------------------------------------------------- asignación y recepción
def asignar_tecnico(s: Session, servicio_id: int, tecnico_id: int, admin: Usuario) -> Servicio:
    exigir_rol(admin, "Admin")
    sv = obtener_servicio(s, servicio_id)
    if not E.es_activo(sv.estado):
        raise ReglaError("Esta orden ya está cerrada.")
    t = s.get(Usuario, int(tecnico_id)) if str(tecnico_id).isdigit() else None
    if t is None or t.rol != "Tecnico" or not t.activo:
        raise ReglaError("Elige un técnico activo de la lista.")
    sv.tecnico_id = t.id
    sv.tecnico = t
    registrar_bitacora(s, admin, f"Asignó {sv.codigo} a {t.nombre_completo}")
    return sv


def tomar_servicio(s: Session, servicio_id: int, tecnico: Usuario) -> Servicio:
    exigir_rol(tecnico, "Tecnico")
    sv = obtener_servicio(s, servicio_id)
    if sv.estado != E.REGISTRADO:
        raise ReglaError("Solo se pueden tomar órdenes recién registradas.")
    if sv.tecnico_id and sv.tecnico_id != tecnico.id:
        raise ReglaError("Este equipo ya lo tomó otro técnico.")
    sv.tecnico_id, sv.tecnico = tecnico.id, tecnico
    registrar_bitacora(s, tecnico, f"Tomó la orden {sv.codigo}")
    return sv


def registrar_recepcion(s: Session, servicio_id: int, actor: Usuario, accesorios: str = "", observaciones: str = "") -> Servicio:
    """Checklist de recepción: deja constancia de cómo llegó el equipo y lo pasa a diagnóstico."""
    sv = obtener_servicio(s, servicio_id)
    if actor.rol == "Admin" and sv.tecnico_id is None:
        raise ReglaError("Asigna un técnico antes de pasar el equipo a diagnóstico.")
    _exigir_tecnico_asignado(sv, actor)
    if len(observaciones or "") > 300:
        raise ReglaError("Las observaciones admiten hasta 300 caracteres.", "observaciones")
    sv.accesorios = (accesorios or sv.accesorios or "")[:200]
    sv.observaciones = (observaciones or "").strip()
    _cambiar_estado(s, sv, E.DIAGNOSTICO, actor, f"Recepción: {sv.accesorios or 'sin accesorios'}. {sv.observaciones}".strip())
    return sv


def _devolver_stock(cot: Cotizacion) -> None:
    for d in cot.detalle:
        d.repuesto.stock += d.cantidad


def cancelar(s: Session, servicio_id: int, actor: Usuario, motivo: str) -> Servicio:
    sv = obtener_servicio(s, servicio_id)
    if actor.rol == "Cliente":
        if sv.cliente.usuario_id != actor.id:
            raise ReglaError("Esta orden no pertenece a tu cuenta.")
        if sv.estado != E.REGISTRADO:
            raise ReglaError("Solo puedes cancelar mientras el equipo no ha sido revisado. Llama al taller.")
    else:
        exigir_rol(actor, "Admin", "Tecnico")
    if len((motivo or "").strip()) < 5:
        raise ReglaError("Escribe el motivo de la cancelación (mínimo 5 caracteres).", "motivo")
    cot = sv.cotizacion
    if cot is not None and cot.estado == "Pendiente":
        cot.estado = "Rechazada"
        _devolver_stock(cot)
    _cambiar_estado(s, sv, E.CANCELADO, actor, motivo.strip())
    return sv


def cambiar_prioridad(s: Session, servicio_id: int, actor: Usuario, prioridad: str) -> Servicio:
    exigir_rol(actor, "Admin", "Tecnico")
    if prioridad not in PRIORIDADES:
        raise ReglaError("Prioridad no válida.")
    sv = obtener_servicio(s, servicio_id)
    sv.prioridad = prioridad
    registrar_bitacora(s, actor, f"Prioridad de {sv.codigo}: {prioridad}")
    return sv


# ---------------------------------------------------------------- consultas
ORDEN_PRIORIDAD = {"Alta": 0, "Normal": 1, "Baja": 2}


def listar_servicios(
    s: Session,
    estado: str | None = None,
    tecnico_id: int | None = None,
    cliente_id: int | None = None,
    texto: str = "",
    solo_activos: bool = False,
    sin_tecnico: bool = False,
) -> list[Servicio]:
    q = select(Servicio).join(Cliente).order_by(Servicio.fecha_solicitud.desc())
    if estado:
        q = q.where(Servicio.estado == estado)
    if solo_activos:
        q = q.where(Servicio.estado.in_(E.ACTIVOS))
    if tecnico_id:
        q = q.where(Servicio.tecnico_id == tecnico_id)
    if sin_tecnico:
        q = q.where(Servicio.tecnico_id.is_(None))
    if cliente_id:
        q = q.where(Servicio.cliente_id == cliente_id)
    t = (texto or "").strip().lower()
    if t:
        p = f"%{t}%"
        q = q.where(
            or_(func.lower(Servicio.codigo).like(p), func.lower(Cliente.nombres + " " + Cliente.apellidos).like(p), func.lower(Servicio.falla).like(p), Cliente.telefono.like(p))
        )
    return list(s.scalars(q))


def cola_tecnico(s: Session, tecnico: Usuario, vista: str = "mios") -> list[Servicio]:
    """Vistas de trabajo: mis equipos, por recibir (sin técnico) y listos para entregar."""
    if vista == "recibir":
        q = select(Servicio).where(Servicio.estado == E.REGISTRADO, or_(Servicio.tecnico_id.is_(None), Servicio.tecnico_id == tecnico.id))
    elif vista == "listos":
        q = select(Servicio).where(Servicio.estado == E.LISTO, Servicio.tecnico_id == tecnico.id)
    else:
        q = select(Servicio).where(Servicio.tecnico_id == tecnico.id, Servicio.estado.in_(E.ACTIVOS))
    lista = list(s.scalars(q))
    return sorted(lista, key=lambda x: (ORDEN_PRIORIDAD.get(x.prioridad, 1), x.fecha_solicitud))
