"""Fixtures compartidas: cada prueba usa su propia base SQLite en memoria que se crea y se destruye."""

import os

import pytest

os.environ.setdefault("ACDC_HASH_ITER", "1000")  # cifrado liviano solo para pruebas

from src.infrastructure.database import crear_motor, crear_tablas, fabrica_sesiones
from src.infrastructure.models import Base, Repuesto, Usuario
from src.infrastructure.notificador import NotificadorMemoria
from src.infrastructure.seguridad import cifrar
from src.use_cases import clientes


@pytest.fixture()
def db_session():
    motor = crear_motor("sqlite:///:memory:")
    crear_tablas(motor)
    s = fabrica_sesiones(motor)()
    yield s
    s.close()
    Base.metadata.drop_all(motor)
    motor.dispose()


@pytest.fixture()
def notificador():
    return NotificadorMemoria()


def _usuario(s, email, rol, nombres):
    u = Usuario(email=email, clave_hash=cifrar("Clave2026"), rol=rol, nombres=nombres, apellidos="Prueba", telefono="984111222")
    s.add(u)
    s.flush()
    return u


@pytest.fixture()
def admin(db_session):
    return _usuario(db_session, "admin@test.pe", "Admin", "Ana")


@pytest.fixture()
def tecnico(db_session):
    return _usuario(db_session, "tec@test.pe", "Tecnico", "Tomás")


@pytest.fixture()
def otro_tecnico(db_session):
    return _usuario(db_session, "tec2@test.pe", "Tecnico", "Teresa")


@pytest.fixture()
def usuario_cliente(db_session):
    u = _usuario(db_session, "cliente@test.pe", "Cliente", "Carla")
    return u


@pytest.fixture()
def cliente(db_session, usuario_cliente):
    c = clientes.registrar_cliente(
        db_session,
        {"nombres": "Carla", "apellidos": "Quispe", "telefono": "984123456", "direccion": "Av. Sol 120, Cusco", "documento": "45678912", "email": "cliente@test.pe"},
    )
    c.usuario_id = usuario_cliente.id
    db_session.flush()
    return c


@pytest.fixture()
def repuesto(db_session):
    r = Repuesto(codigo="REP-001", nombre="Tira LED 43 pulgadas", stock=5, stock_minimo=2, precio=35.0)
    db_session.add(r)
    db_session.flush()
    return r


@pytest.fixture()
def solicitud_valida():
    return {"tipo": "Televisor", "marca": "Samsung", "modelo": "UN43", "tipo_servicio": "Reparación", "prioridad": "Normal", "falla": "Tiene sonido pero no imagen"}


@pytest.fixture()
def orden(db_session, cliente, solicitud_valida, notificador):
    from src.use_cases import servicios  # se importa aquí para que PBI-01 no dependa de PBI-03

    return servicios.registrar_solicitud(db_session, cliente, solicitud_valida, notificador=notificador)


@pytest.fixture()
def en_reparacion(db_session, cliente, solicitud_valida, tecnico, usuario_cliente):
    from src.use_cases import cotizaciones, servicios  # importación diferida: PBI-01 no depende de PBI-03/05

    sv = servicios.registrar_solicitud(db_session, cliente, solicitud_valida)
    servicios.tomar_servicio(db_session, sv.id, tecnico)
    servicios.registrar_recepcion(db_session, sv.id, tecnico)
    cotizaciones.registrar_cotizacion(db_session, sv.id, tecnico, "Fuente de poder dañada", 100)
    cotizaciones.responder_cotizacion(db_session, sv.id, usuario_cliente, True)
    return sv
