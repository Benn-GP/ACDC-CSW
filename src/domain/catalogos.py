"""Catálogos del negocio validados con ACDC Electronics (Cusco)."""

EMPRESA = {
    "nombre": "ACDC Electronics",
    "lema": "Diagnostica. Repara. Entrega.",
    "direccion": "Av. Velasco Astete A16, Urb. Santa Lucía, Wanchaq, Cusco",
    "whatsapp": "51940200565",
    "telefono": "+51 940 200 565",
    "horario": "Lunes a sábado, 10:00 a 20:00",
    "ruc": "10000000000",
}

ROLES = ("Admin", "Tecnico", "Cliente")
ROLES_TALLER = ("Admin", "Tecnico")

TIPOS_EQUIPO = (
    "Televisor",
    "Laptop",
    "PC de escritorio",
    "Celular",
    "Tablet",
    "Lavadora",
    "Refrigeradora",
    "Cocina / horno",
    "Microondas",
    "Equipo de sonido",
    "Instrumentación",
    "Otro",
)
TIPOS_SERVICIO = ("Reparación", "Mantenimiento", "Instalación", "Diagnóstico")
PRIORIDADES = ("Baja", "Normal", "Alta")
METODOS_PAGO = ("Efectivo", "Yape", "Plin", "Transferencia")
CANALES = ("Web", "Taller")
HORAS_CITA = ("10:00", "11:00", "12:00", "15:00", "16:00", "17:00", "18:00")

# Mano de obra referencial (S/) por tipo de equipo. Los repuestos se cotizan aparte.
MANO_OBRA_REFERENCIAL = {
    "Televisor": 50,
    "Laptop": 60,
    "PC de escritorio": 60,
    "Celular": 40,
    "Tablet": 40,
    "Lavadora": 70,
    "Refrigeradora": 80,
}

GARANTIA_DIAS = 90
