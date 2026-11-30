"""PBI-08 · Inventario de repuestos con alerta de stock mínimo."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from src.domain.errores import ReglaError, ValidacionError
from src.domain.validaciones import Campo, numero, validar
from src.infrastructure.models import DetalleRepuesto, Repuesto, Usuario

from ._comun import exigir_rol, obtener, registrar_bitacora

REGLAS_REPUESTO = {
    "nombre": Campo("Nombre del repuesto", minimo=3, maximo=80),
    "descripcion": Campo("Descripción", requerido=False, maximo=120),
    "categoria": Campo("Categoría", requerido=False, maximo=30),
    "stock": Campo("Stock", tipo="entero", valor_min=0, valor_max=100000),
    "stock_minimo": Campo("Stock mínimo", tipo="entero", valor_min=0, valor_max=100000),
    "precio": Campo("Precio unitario", tipo="num", valor_min=0, valor_max=100000),
}


def _siguiente_codigo(s: Session) -> str:
    n = (s.scalar(select(func.max(Repuesto.id))) or 0) + 1
    while s.scalar(select(Repuesto).where(Repuesto.codigo == f"REP-{n:03d}")):
        n += 1
    return f"REP-{n:03d}"


def guardar_repuesto(s: Session, admin: Usuario, datos: dict, repuesto_id: int | None = None) -> Repuesto:
    exigir_rol(admin, "Admin")
    v = validar(datos, REGLAS_REPUESTO)
    q = select(Repuesto).where(func.lower(Repuesto.nombre) == v["nombre"].lower())
    duplicado = s.scalar(q)
    if duplicado is not None and duplicado.id != (int(repuesto_id) if repuesto_id else None):
        raise ValidacionError({"nombre": "Ya existe un repuesto con ese nombre."})
    r = obtener(s, Repuesto, repuesto_id, "Repuesto no encontrado.") if repuesto_id else Repuesto(codigo=_siguiente_codigo(s))
    r.nombre, r.descripcion = v["nombre"], v["descripcion"]
    r.categoria = v["categoria"] or "General"
    r.stock, r.stock_minimo, r.precio = int(numero(v["stock"])), int(numero(v["stock_minimo"])), round(numero(v["precio"]), 2)
    s.add(r)
    registrar_bitacora(s, admin, f"Guardó el repuesto {r.nombre}")
    s.flush()
    return r


def ajustar_stock(s: Session, admin: Usuario, repuesto_id: int, cantidad: int, motivo: str = "") -> Repuesto:
    """Ingreso (+) o salida (−) manual de stock, por ejemplo al recibir una compra."""
    exigir_rol(admin, "Admin")
    r = obtener(s, Repuesto, repuesto_id, "Repuesto no encontrado.")
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        raise ReglaError("La cantidad debe ser un número entero.") from None
    if cantidad == 0:
        raise ReglaError("La cantidad no puede ser 0.")
    if r.stock + cantidad < 0:
        raise ReglaError(f"No hay suficiente stock: quedan {r.stock}.")
    r.stock += cantidad
    registrar_bitacora(s, admin, f"Ajuste de stock {r.nombre}: {cantidad:+d}. {motivo}".strip())
    return r


def eliminar_repuesto(s: Session, admin: Usuario, repuesto_id: int) -> None:
    exigir_rol(admin, "Admin")
    r = obtener(s, Repuesto, repuesto_id, "Repuesto no encontrado.")
    usado = s.scalar(select(func.count()).select_from(DetalleRepuesto).where(DetalleRepuesto.repuesto_id == r.id))
    if usado:
        raise ReglaError("Este repuesto ya se usó en cotizaciones; no se puede eliminar. Pon su stock en 0.")
    s.delete(r)
    registrar_bitacora(s, admin, f"Eliminó el repuesto {r.nombre}")


def listar_repuestos(s: Session, texto: str = "", solo_bajo: bool = False) -> list[Repuesto]:
    q = select(Repuesto).order_by((Repuesto.stock <= Repuesto.stock_minimo).desc(), Repuesto.nombre)
    if texto:
        p = f"%{texto.strip().lower()}%"
        q = q.where(or_(func.lower(Repuesto.nombre).like(p), func.lower(Repuesto.categoria).like(p), func.lower(Repuesto.codigo).like(p)))
    if solo_bajo:
        q = q.where(Repuesto.stock <= Repuesto.stock_minimo)
    return list(s.scalars(q))
