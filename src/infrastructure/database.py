"""Conexión a la base de datos.

Por defecto usa SQLite en data/acdc.db (o la ruta de la variable DATABASE_URL). Gracias a SQLAlchemy,
cambiar a PostgreSQL solo requiere cambiar DATABASE_URL (p. ej. postgresql+psycopg://...).
"""

import os
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .models import Base

URL_POR_DEFECTO = "sqlite:///data/acdc.db"


def url_base_datos() -> str:
    return os.environ.get("DATABASE_URL", URL_POR_DEFECTO)


def crear_motor(url: str | None = None) -> Engine:
    url = url or url_base_datos()
    es_sqlite = url.startswith("sqlite")
    opciones: dict = {}
    if es_sqlite:
        opciones["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url:
            opciones["poolclass"] = StaticPool  # misma BD en memoria para todos los hilos de prueba
        else:
            ruta = url.split("///", 1)[-1]
            carpeta = os.path.dirname(ruta)
            if carpeta:
                os.makedirs(carpeta, exist_ok=True)
    motor = create_engine(url, future=True, **opciones)
    if es_sqlite:

        @event.listens_for(motor, "connect")
        def _activar_fk(conexion, _):  # pragma: no cover - detalle del driver
            cur = conexion.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

    return motor


def crear_tablas(motor: Engine) -> None:
    Base.metadata.create_all(motor)


def fabrica_sesiones(motor: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=motor, expire_on_commit=False, future=True)


@contextmanager
def transaccion(fabrica: sessionmaker[Session]):
    """Abre una sesión; confirma si todo sale bien y revierte si ocurre un error."""
    s = fabrica()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()
