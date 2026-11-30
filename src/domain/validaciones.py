"""Validación de datos de entrada. Los mensajes están escritos para la persona que usa el sistema."""

import re
from dataclasses import dataclass
from datetime import date

from .errores import ValidacionError

CORREO = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
TELEFONO = re.compile(r"^\+?[0-9 ]{7,15}$")
DNI = re.compile(r"^\d{8}$")
RUC = re.compile(r"^(10|15|17|20)\d{9}$")


@dataclass(frozen=True)
class Campo:
    """Regla de un campo de formulario."""

    etiqueta: str
    tipo: str = "texto"  # texto | email | tel | documento | num | entero | opcion | fecha
    requerido: bool = True
    minimo: int | None = None  # longitud mínima (texto)
    maximo: int | None = None  # longitud máxima (texto)
    valor_min: float | None = None
    valor_max: float | None = None
    opciones: tuple = ()


def _texto(v) -> str:
    return "" if v is None else str(v).strip()


def numero(v) -> float:
    """Convierte '12,50' o '12.5' a float; lanza ValueError si no es número."""
    return float(_texto(v).replace(",", "."))


def validar_campo(valor, regla: Campo) -> tuple[str | None, str]:
    """Devuelve (mensaje_de_error | None, valor_limpio)."""
    v = _texto(valor)
    et = regla.etiqueta
    if not v:
        return (f"Completa «{et}»." if regla.requerido else None), v
    if regla.minimo and len(v) < regla.minimo:
        return f"«{et}» necesita al menos {regla.minimo} caracteres.", v
    if regla.maximo and len(v) > regla.maximo:
        return f"«{et}» admite hasta {regla.maximo} caracteres.", v
    t = regla.tipo
    if t == "email" and not CORREO.match(v):
        return "Escribe un correo válido, por ejemplo nombre@correo.com.", v
    if t == "tel" and not TELEFONO.match(v):
        return "Escribe un teléfono válido: solo números, de 7 a 15 dígitos.", v
    if t == "documento" and not (DNI.match(v) or RUC.match(v)):
        return "El documento debe ser un DNI de 8 dígitos o un RUC de 11 dígitos.", v
    if t == "opcion" and v not in regla.opciones:
        return f"Elige una opción válida en «{et}».", v
    if t in ("num", "entero"):
        try:
            n = numero(v)
        except ValueError:
            return f"«{et}» debe ser un número.", v
        if t == "entero" and n != int(n):
            return f"«{et}» debe ser un número entero.", v
        if regla.valor_min is not None and n < regla.valor_min:
            return f"«{et}» no puede ser menor que {regla.valor_min:g}.", v
        if regla.valor_max is not None and n > regla.valor_max:
            return f"«{et}» no puede ser mayor que {regla.valor_max:g}.", v
    if t == "fecha":
        try:
            date.fromisoformat(v)
        except ValueError:
            return f"«{et}» debe ser una fecha válida (AAAA-MM-DD).", v
    return None, v


def validar(datos: dict, reglas: dict[str, Campo]) -> dict[str, str]:
    """Valida todo el formulario. Devuelve los valores limpios o lanza ValidacionError con todos los errores."""
    errores, limpios = {}, {}
    for nombre, regla in reglas.items():
        err, v = validar_campo((datos or {}).get(nombre), regla)
        limpios[nombre] = v
        if err:
            errores[nombre] = err
    if errores:
        raise ValidacionError(errores)
    return limpios


def clave_segura(clave: str) -> str | None:
    """Mensaje de error si la contraseña es débil; None si es aceptable."""
    c = clave or ""
    if len(c) < 8:
        return "La contraseña necesita al menos 8 caracteres."
    if not (any(x.isdigit() for x in c) and any(x.isalpha() for x in c)):
        return "Combina letras y números para que la contraseña sea segura."
    return None


REGLAS_CLIENTE = {
    "nombres": Campo("Nombres", minimo=2, maximo=60),
    "apellidos": Campo("Apellidos", minimo=2, maximo=60),
    "telefono": Campo("Teléfono", tipo="tel"),
    "direccion": Campo("Dirección", minimo=5, maximo=120),
    "documento": Campo("DNI o RUC", tipo="documento", requerido=False),
    "email": Campo("Correo", tipo="email", requerido=False, maximo=120),
}


def validar_cliente(datos: dict) -> dict[str, str]:
    """Regla del PBI-01: nombre, apellidos, teléfono y dirección son obligatorios."""
    return validar(datos, REGLAS_CLIENTE)
