"""Prepara la base de datos para cualquier interfaz (web o escritorio)."""

from sqlalchemy.orm import Session, sessionmaker

from .database import crear_motor, crear_tablas, fabrica_sesiones, transaccion
from .seed import sembrar


def preparar(url: str | None = None, con_datos: bool = True) -> sessionmaker[Session]:
    motor = crear_motor(url)
    crear_tablas(motor)
    fabrica = fabrica_sesiones(motor)
    if con_datos:
        with transaccion(fabrica) as s:
            sembrar(s)
    return fabrica
