"""PBI-01 · Registro y consulta de clientes (y sus equipos)."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from src.domain.catalogos import TIPOS_EQUIPO
from src.domain.errores import ValidacionError
from src.domain.validaciones import Campo, validar, validar_cliente
from src.infrastructure.models import Cliente, Equipo, Usuario

from ._comun import obtener, registrar_bitacora

REGLAS_EQUIPO = {
    "tipo": Campo("Tipo de equipo", tipo="opcion", opciones=TIPOS_EQUIPO),
    "marca": Campo("Marca", minimo=2, maximo=40),
    "modelo": Campo("Modelo", requerido=False, maximo=40),
    "numero_serie": Campo("N.º de serie", requerido=False, maximo=60),
}


def _documento_libre(s: Session, documento: str, excepto_id: int | None = None) -> None:
    if not documento:
        return
    q = select(Cliente).where(Cliente.documento == documento)
    otro = s.scalar(q)
    if otro is not None and otro.id != excepto_id:
        raise ValidacionError({"documento": f"Ese documento ya pertenece a {otro.nombre_completo}."})


def registrar_cliente(s: Session, datos: dict, actor: Usuario | None = None) -> Cliente:
    """Registra un cliente atendido en el taller. Nombres, apellidos, teléfono y dirección son obligatorios."""
    v = validar_cliente(datos)
    _documento_libre(s, v["documento"])
    c = Cliente(
        documento=v["documento"] or None,
        nombres=v["nombres"],
        apellidos=v["apellidos"],
        telefono=v["telefono"],
        email=v["email"].lower(),
        direccion=v["direccion"],
    )
    s.add(c)
    s.flush()
    registrar_bitacora(s, actor, f"Registró al cliente {c.nombre_completo}")
    return c


def actualizar_cliente(s: Session, cliente_id: int, datos: dict, actor: Usuario | None = None) -> Cliente:
    c = obtener(s, Cliente, cliente_id, "Cliente no encontrado.")
    v = validar_cliente(datos)
    _documento_libre(s, v["documento"], c.id)
    c.documento = v["documento"] or None
    c.nombres, c.apellidos, c.telefono = v["nombres"], v["apellidos"], v["telefono"]
    c.email, c.direccion = v["email"].lower(), v["direccion"]
    registrar_bitacora(s, actor, f"Actualizó al cliente {c.nombre_completo}")
    return c


def buscar_clientes(s: Session, texto: str = "", limite: int = 200) -> list[Cliente]:
    q = select(Cliente).order_by(Cliente.nombres, Cliente.apellidos).limit(limite)
    t = (texto or "").strip().lower()
    if t:
        patron = f"%{t}%"
        q = q.where(
            or_(
                func.lower(Cliente.nombres + " " + Cliente.apellidos).like(patron),
                Cliente.documento.like(patron),
                Cliente.telefono.like(patron),
                func.lower(Cliente.email).like(patron),
            )
        )
    return list(s.scalars(q))


def obtener_cliente(s: Session, cliente_id: int) -> Cliente:
    return obtener(s, Cliente, cliente_id, "Cliente no encontrado.")


def cliente_de_usuario(s: Session, usuario: Usuario) -> Cliente:
    c = s.scalar(select(Cliente).where(Cliente.usuario_id == usuario.id))
    if c is None:
        c = Cliente(
            usuario_id=usuario.id, nombres=usuario.nombres, apellidos=usuario.apellidos or "-", telefono=usuario.telefono or "000000000", email=usuario.email, direccion="Cusco"
        )
        s.add(c)
        s.flush()
    return c


def _mismo_equipo(e: Equipo, v: dict) -> bool:
    """Es el mismo equipo si coinciden tipo, marca, modelo y número de serie (sin importar mayúsculas)."""
    return (e.tipo, e.marca.lower(), e.modelo.lower(), e.numero_serie) == (v["tipo"], v["marca"].lower(), v["modelo"].lower(), v["numero_serie"])


def registrar_equipo(s: Session, cliente_id: int, datos: dict) -> Equipo:
    c = obtener(s, Cliente, cliente_id, "Cliente no encontrado.")
    v = validar(datos, REGLAS_EQUIPO)
    existente = next((e for e in c.equipos if _mismo_equipo(e, v)), None)
    if existente:
        return existente
    e = Equipo(tipo=v["tipo"], marca=v["marca"], modelo=v["modelo"], numero_serie=v["numero_serie"])
    c.equipos.append(e)
    s.flush()
    return e
