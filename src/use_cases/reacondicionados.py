"""PBI-09 · Catálogo de equipos reacondicionados (economía circular)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.domain.errores import ReglaError
from src.domain.validaciones import Campo, numero, validar
from src.infrastructure.models import EquipoReacondicionado, SolicitudReacondicionado, Usuario

from ._comun import exigir_rol, obtener, registrar_bitacora

REGLAS_EQUIPO = {
    "nombre": Campo("Nombre del equipo", minimo=4, maximo=80),
    "categoria": Campo("Categoría", minimo=2, maximo=30),
    "marca": Campo("Marca", requerido=False, maximo=40),
    "modelo": Campo("Modelo", requerido=False, maximo=40),
    "descripcion": Campo("Descripción", minimo=10, maximo=300),
    "precio": Campo("Precio", tipo="num", valor_min=1, valor_max=100000),
    "precio_referencial": Campo("Precio de un equipo nuevo", tipo="num", requerido=False, valor_min=0, valor_max=200000),
    "stock": Campo("Stock", tipo="entero", valor_min=0, valor_max=1000),
    "garantia_dias": Campo("Garantía (días)", tipo="entero", valor_min=0, valor_max=730),
}
REGLAS_SOLICITUD = {
    "nombre": Campo("Nombre completo", minimo=3, maximo=80),
    "email": Campo("Correo", tipo="email"),
    "telefono": Campo("Teléfono", tipo="tel"),
    "mensaje": Campo("Mensaje", requerido=False, maximo=300),
}


def guardar_equipo(s: Session, admin: Usuario, datos: dict, equipo_id: int | None = None) -> EquipoReacondicionado:
    exigir_rol(admin, "Admin")
    v = validar(datos, REGLAS_EQUIPO)
    if equipo_id:
        e = obtener(s, EquipoReacondicionado, equipo_id, "Equipo no encontrado.")
    else:
        n = (s.scalar(select(func.max(EquipoReacondicionado.id))) or 0) + 1
        e = EquipoReacondicionado(codigo=f"EQ-{n:03d}", precio=0)
    e.nombre, e.categoria, e.marca, e.modelo, e.descripcion = v["nombre"], v["categoria"], v["marca"], v["modelo"], v["descripcion"]
    e.precio = round(numero(v["precio"]), 2)
    e.precio_referencial = round(numero(v["precio_referencial"] or 0), 2)
    e.stock, e.garantia_dias = int(numero(v["stock"])), int(numero(v["garantia_dias"]))
    e.estado_tecnico = (datos.get("estado_tecnico") or e.estado_tecnico or "Operativo certificado")[:60]
    s.add(e)
    registrar_bitacora(s, admin, f"Guardó el equipo reacondicionado {e.nombre}")
    s.flush()
    return e


def cambiar_publicacion(s: Session, admin: Usuario, equipo_id: int, publicado: bool) -> EquipoReacondicionado:
    exigir_rol(admin, "Admin")
    e = obtener(s, EquipoReacondicionado, equipo_id, "Equipo no encontrado.")
    e.publicado = publicado
    registrar_bitacora(s, admin, f"{'Publicó' if publicado else 'Ocultó'} {e.nombre}")
    return e


def publicados(s: Session) -> list[EquipoReacondicionado]:
    q = select(EquipoReacondicionado).where(EquipoReacondicionado.publicado.is_(True), EquipoReacondicionado.stock > 0)
    return list(s.scalars(q.order_by(EquipoReacondicionado.precio)))


def todos(s: Session) -> list[EquipoReacondicionado]:
    return list(s.scalars(select(EquipoReacondicionado).order_by(EquipoReacondicionado.creado_en.desc())))


def solicitar_informacion(s: Session, equipo_id: int, datos: dict) -> SolicitudReacondicionado:
    e = obtener(s, EquipoReacondicionado, equipo_id, "Ese equipo ya no está disponible.")
    if not e.publicado or e.stock <= 0:
        raise ReglaError("Ese equipo ya no está disponible.")
    v = validar(datos, REGLAS_SOLICITUD)
    sol = SolicitudReacondicionado(equipo=e, nombre=v["nombre"], email=v["email"].lower(), telefono=v["telefono"], mensaje=v["mensaje"] or f"Estoy interesado en {e.nombre}")
    s.add(sol)
    registrar_bitacora(s, v["email"], f"Pidió información de {e.codigo}")
    s.flush()
    return sol


def solicitudes(s: Session, solo_pendientes: bool = False) -> list[SolicitudReacondicionado]:
    q = select(SolicitudReacondicionado).order_by(SolicitudReacondicionado.fecha.desc())
    if solo_pendientes:
        q = q.where(SolicitudReacondicionado.estado == "Pendiente")
    return list(s.scalars(q))


def atender_solicitud(s: Session, admin: Usuario, solicitud_id: int) -> SolicitudReacondicionado:
    exigir_rol(admin, "Admin")
    sol = obtener(s, SolicitudReacondicionado, solicitud_id, "Solicitud no encontrada.")
    sol.estado = "Atendida"
    registrar_bitacora(s, admin, f"Atendió la solicitud de {sol.nombre}")
    return sol
