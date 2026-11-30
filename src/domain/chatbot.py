"""Asistente de diagnóstico preliminar por reglas (sin IA externa).

Orienta al cliente sobre la posible falla antes de registrar la solicitud.
"""

from .catalogos import EMPRESA, MANO_OBRA_REFERENCIAL

MENU = ["Diagnóstico preliminar", "Consultar estado", "Ver precios", "Horarios y ubicación"]

SINTOMAS = {
    "no enciende": "Posible falla en la fuente de poder o el circuito de encendido. Suele repararse.",
    "no carga": "Posible falla en el puerto o circuito de carga, o batería agotada.",
    "pantalla negra": "Posible falla en la retroiluminación (tiras LED) o en el cable de video.",
    "rayas": "Posible falla en el panel o en el cable flex de video.",
    "se calienta": "Probable suciedad en el ventilador o pasta térmica seca: requiere mantenimiento.",
    "lenta": "Puede ser el disco o falta de memoria. Un cambio a SSD suele resolverlo.",
    "no enfría": "Posible falta de gas refrigerante o falla del termostato.",
    "no centrifuga": "Posible falla en la correa, el motor o la tarjeta de control.",
    "no suena": "Posible falla en el amplificador o en los parlantes.",
    "mojado": "Apágalo, no lo cargues y tráelo cuanto antes: la humedad avanza rápido.",
}


def _r(respuesta, opciones=None, accion=None):
    return {"respuesta": respuesta, "opciones": opciones or [], "accion": accion}


def responder(mensaje: str) -> dict:
    m = (mensaje or "").strip().lower()
    if not m or any(x in m for x in ("hola", "inicio", "menu", "menú", "volver")):
        return _r("Hola, soy el asistente de ACDC. ¿En qué te ayudo?", MENU)
    for sintoma, texto in SINTOMAS.items():
        if sintoma in m:
            return _r(texto + " Te recomendamos registrar la solicitud.", ["Registrar solicitud", "Volver al menú"], "sugerir_registro")
    if "horario" in m or "ubicaci" in m or "dónde" in m or "donde" in m:
        return _r(f"Atendemos {EMPRESA['horario'].lower()} en {EMPRESA['direccion']}. WhatsApp: {EMPRESA['telefono']}.", ["Volver al menú"])
    if "precio" in m or "cuánto" in m or "cuanto" in m:
        lista = ", ".join(f"{k} S/ {v}" for k, v in list(MANO_OBRA_REFERENCIAL.items())[:4])
        return _r(f"Mano de obra referencial: {lista}. Los repuestos se cotizan después del diagnóstico.", ["Registrar solicitud", "Volver al menú"])
    if "estado" in m or "seguimiento" in m or "código" in m or "codigo" in m:
        return _r("Puedes ver el estado con el código de tu orden (OS-AAAA-0000).", [], "consultar_estado")
    if "registrar" in m or "solicitud" in m:
        return _r("Te llevo al formulario para registrar tu equipo.", [], "abrir_formulario")
    if "diagn" in m or "falla" in m:
        return _r("¿Qué le pasa a tu equipo?", ["No enciende", "No carga", "Pantalla negra", "Se calienta", "Está lenta", "No enfría"])
    return _r("No te entendí. Elige una opción.", MENU)
