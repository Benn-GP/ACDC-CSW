"""Servicio externo de notificaciones.

- NotificadorCorreo: envía correos por SMTP si se configuran las variables SMTP_HOST, SMTP_USER, SMTP_PASS.
- NotificadorMemoria: guarda los mensajes en una lista (desarrollo y pruebas).

En las pruebas automatizadas el SMTP se reemplaza por un doble de prueba (pytest-mock), así ninguna
prueba envía correos reales.
"""

import logging
import os
import smtplib
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Protocol

log = logging.getLogger("acdc.notificador")


class Notificador(Protocol):
    def enviar(self, destinatario: str, asunto: str, mensaje: str) -> bool: ...


@dataclass
class NotificadorMemoria:
    enviados: list[tuple[str, str, str]] = field(default_factory=list)

    def enviar(self, destinatario: str, asunto: str, mensaje: str) -> bool:
        if not destinatario:
            return False
        self.enviados.append((destinatario, asunto, mensaje))
        log.info("Aviso a %s: %s", destinatario, asunto)
        return True


@dataclass
class NotificadorCorreo:
    host: str
    usuario: str
    clave: str
    puerto: int = 587
    remitente: str = "ACDC Electronics <no-responder@acdc.pe>"

    def enviar(self, destinatario: str, asunto: str, mensaje: str) -> bool:
        if not destinatario:
            return False
        correo = EmailMessage()
        correo["From"] = self.remitente
        correo["To"] = destinatario
        correo["Subject"] = asunto
        correo.set_content(mensaje)
        try:
            with smtplib.SMTP(self.host, self.puerto, timeout=10) as smtp:
                smtp.starttls()
                smtp.login(self.usuario, self.clave)
                smtp.send_message(correo)
            return True
        except (OSError, smtplib.SMTPException) as e:
            # Un correo que no sale nunca debe romper la operación del taller.
            log.warning("No se pudo enviar el correo a %s: %s", destinatario, e)
            return False


def notificador_desde_entorno() -> Notificador:
    host = os.environ.get("SMTP_HOST")
    if host:
        return NotificadorCorreo(
            host=host,
            usuario=os.environ.get("SMTP_USER", ""),
            clave=os.environ.get("SMTP_PASS", ""),
            puerto=int(os.environ.get("SMTP_PORT", "587")),
        )
    return NotificadorMemoria()
