"""Códigos legibles para órdenes y comprobantes."""

import re
from urllib.parse import quote

PATRON_ORDEN = re.compile(r"^OS-\d{4}-\d{4,}$")


def codigo_orden(anio: int, correlativo: int) -> str:
    """OS-2026-0007: fácil de dictar por teléfono y de escribir en el ticket."""
    if correlativo < 1:
        raise ValueError("El correlativo empieza en 1.")
    return f"OS-{anio}-{correlativo:04d}"


def es_codigo_orden(texto: str) -> bool:
    return bool(PATRON_ORDEN.match((texto or "").strip().upper()))


def normalizar_codigo(texto: str) -> str:
    return (texto or "").strip().upper()


def enlace_whatsapp(telefono: str, mensaje: str) -> str:
    """Enlace wa.me para que el taller avise al cliente desde su propio WhatsApp (sin API externa)."""
    digitos = re.sub(r"\D", "", telefono or "")
    if len(digitos) == 9:  # celular peruano sin código de país
        digitos = "51" + digitos
    return f"https://wa.me/{digitos}?text={quote(mensaje)}"
