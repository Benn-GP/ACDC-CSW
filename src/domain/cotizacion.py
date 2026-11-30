"""Cálculo de cotizaciones: mano de obra + repuestos usados. Sin recargos ocultos."""

from dataclasses import dataclass

from .errores import ReglaError


@dataclass(frozen=True)
class LineaRepuesto:
    nombre: str
    cantidad: int
    precio_unitario: float
    stock_disponible: int | None = None

    @property
    def subtotal(self) -> float:
        return round(self.cantidad * self.precio_unitario, 2)


@dataclass(frozen=True)
class Cotizacion:
    mano_obra: float
    total_repuestos: float
    total: float


def validar_linea(linea: LineaRepuesto) -> None:
    if linea.cantidad <= 0:
        raise ReglaError(f"La cantidad de «{linea.nombre}» debe ser mayor que 0.", "repuestos")
    if linea.precio_unitario < 0:
        raise ReglaError(f"El precio de «{linea.nombre}» no puede ser negativo.", "repuestos")
    if linea.stock_disponible is not None and linea.cantidad > linea.stock_disponible:
        raise ReglaError(
            f"Solo quedan {linea.stock_disponible} unidades de «{linea.nombre}».",
            "repuestos",
        )


def cotizar(mano_obra: float, lineas: list[LineaRepuesto] | None = None) -> Cotizacion:
    """Total = mano de obra + Σ(cantidad × precio). Valores límite: 0 se acepta, negativos no."""
    lineas = lineas or []
    if mano_obra is None or mano_obra < 0:
        raise ReglaError("La mano de obra no puede ser negativa.", "mano_obra")
    if mano_obra > 100_000:
        raise ReglaError("La mano de obra parece demasiado alta. Revisa el monto.", "mano_obra")
    for linea in lineas:
        validar_linea(linea)
    total_rep = round(sum(linea.subtotal for linea in lineas), 2)
    total = round(mano_obra + total_rep, 2)
    if total <= 0:
        raise ReglaError("La cotización debe ser mayor que S/ 0.00.", "mano_obra")
    return Cotizacion(round(mano_obra, 2), total_rep, total)
