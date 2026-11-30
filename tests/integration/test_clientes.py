"""PBI-01 · Registro de clientes y equipos (integración con ORM)."""

import pytest

from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.models import Bitacora, Cliente
from src.use_cases import clientes

DATOS = {"nombres": "Luis", "apellidos": "Mamani", "telefono": "951222333", "direccion": "Jr. Puno 300, Cusco", "documento": "70112233"}


def test_registrar_cliente_persiste_y_deja_bitacora(db_session, admin):
    c = clientes.registrar_cliente(db_session, DATOS, admin)
    db_session.commit()
    guardado = db_session.get(Cliente, c.id)
    assert guardado.nombre_completo == "Luis Mamani"
    assert db_session.query(Bitacora).filter(Bitacora.accion.like("%Luis Mamani%")).count() == 1


def test_registrar_cliente_rechaza_documento_duplicado(db_session):
    clientes.registrar_cliente(db_session, DATOS)
    with pytest.raises(ValidacionError) as e:
        clientes.registrar_cliente(db_session, {**DATOS, "nombres": "Otro"})
    assert "documento" in e.value.errores


def test_registrar_cliente_sin_datos_obligatorios(db_session):
    with pytest.raises(ValidacionError):
        clientes.registrar_cliente(db_session, {"nombres": "Luis"})
    assert db_session.query(Cliente).count() == 0


def test_actualizar_y_buscar_cliente(db_session):
    c = clientes.registrar_cliente(db_session, DATOS)
    clientes.actualizar_cliente(db_session, c.id, {**DATOS, "telefono": "999888777"})
    assert clientes.buscar_clientes(db_session, "99988")[0].id == c.id
    assert clientes.buscar_clientes(db_session, "mamani")[0].id == c.id
    assert clientes.buscar_clientes(db_session, "") == [c]
    assert clientes.obtener_cliente(db_session, c.id) is c
    with pytest.raises(ReglaError):
        clientes.obtener_cliente(db_session, 999)


def test_registrar_equipo_no_duplica(db_session):
    c = clientes.registrar_cliente(db_session, DATOS)
    e1 = clientes.registrar_equipo(db_session, c.id, {"tipo": "Laptop", "marca": "HP", "modelo": "15"})
    e2 = clientes.registrar_equipo(db_session, c.id, {"tipo": "Laptop", "marca": "hp", "modelo": "15"})
    assert e1.id == e2.id
    assert e1.descripcion == "Laptop HP 15"
    with pytest.raises(ValidacionError):
        clientes.registrar_equipo(db_session, c.id, {"tipo": "Nave", "marca": "X"})
