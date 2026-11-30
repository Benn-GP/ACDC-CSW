"""Ciclo de vida de una orden de servicio técnico.

Registrado → En diagnóstico → Esperando aprobación → En reparación → Listo para entrega → Entregado
Cualquier orden sin reparar puede cancelarse. Si el cliente rechaza la cotización, la orden se cancela
y el equipo se devuelve sin reparar.
"""

from .errores import ReglaError

REGISTRADO = "Registrado"
DIAGNOSTICO = "En diagnóstico"
ESPERA = "Esperando aprobación"
REPARACION = "En reparación"
LISTO = "Listo para entrega"
ENTREGADO = "Entregado"
CANCELADO = "Cancelado"

FLUJO = (REGISTRADO, DIAGNOSTICO, ESPERA, REPARACION, LISTO, ENTREGADO)
TODOS = FLUJO + (CANCELADO,)
ACTIVOS = (REGISTRADO, DIAGNOSTICO, ESPERA, REPARACION, LISTO)

TRANSICIONES = {
    REGISTRADO: (DIAGNOSTICO, CANCELADO),
    DIAGNOSTICO: (ESPERA, CANCELADO),
    ESPERA: (REPARACION, DIAGNOSTICO, CANCELADO),
    REPARACION: (LISTO,),
    LISTO: (ENTREGADO,),
    ENTREGADO: (),
    CANCELADO: (),
}

# Texto de ayuda que ve el cliente en cada etapa.
DESCRIPCION = {
    REGISTRADO: "Recibimos tu solicitud. Un técnico revisará el equipo pronto.",
    DIAGNOSTICO: "El técnico está revisando el equipo para encontrar la falla.",
    ESPERA: "Te enviamos la cotización. Apruébala para empezar la reparación.",
    REPARACION: "Estamos reparando tu equipo.",
    LISTO: "Tu equipo está listo. Pasa a recogerlo al taller.",
    ENTREGADO: "Equipo entregado. Tiene garantía de 90 días.",
    CANCELADO: "La orden fue cancelada.",
}

# Color de etiqueta para las interfaces (web y escritorio usan la misma paleta).
COLOR = {
    REGISTRADO: "#64748B",
    DIAGNOSTICO: "#F59E0B",
    ESPERA: "#F97316",
    REPARACION: "#0EA5E9",
    LISTO: "#22C55E",
    ENTREGADO: "#1E3A8A",
    CANCELADO: "#EF4444",
}


def puede_pasar(origen: str, destino: str) -> bool:
    return destino in TRANSICIONES.get(origen, ())


def validar_transicion(origen: str, destino: str) -> None:
    if origen not in TRANSICIONES:
        raise ReglaError(f"Estado desconocido: «{origen}».")
    if not puede_pasar(origen, destino):
        raise ReglaError(f"No se puede pasar de «{origen}» a «{destino}».")


def progreso(estado: str) -> int:
    """Porcentaje de avance (0–100) para la barra de seguimiento."""
    if estado not in FLUJO:
        return 0
    return round(FLUJO.index(estado) / (len(FLUJO) - 1) * 100)


def es_activo(estado: str) -> bool:
    return estado in ACTIVOS
