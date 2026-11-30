"""Pasos ATDD del flujo crítico 1 (PBI-03)."""

import re

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from src.domain.errores import ReglaError
from src.infrastructure.models import Servicio
from src.use_cases import clientes, servicios

scenarios("features/registrar_solicitud.feature")


@pytest.fixture()
def ctx():
    return {}


@given(parsers.parse('un cliente registrado con teléfono "{telefono}"'), target_fixture="cli")
def cliente_registrado(db_session, telefono):
    return clientes.registrar_cliente(db_session, {"nombres": "Rosa", "apellidos": "Huamán", "telefono": telefono, "direccion": "Av. Cultura 1020", "email": "rosa@test.pe"})


def _registrar(db_session, cli, ctx, notificador, tipo, marca, falla):
    datos = {"tipo": tipo, "marca": marca, "tipo_servicio": "Reparación", "prioridad": "Normal", "falla": falla}
    try:
        ctx["orden"] = servicios.registrar_solicitud(db_session, cli, datos, notificador=notificador)
    except ReglaError as e:
        ctx["error"] = e


@given(parsers.parse('registró un "{tipo}" marca "{marca}" con la falla "{falla}"'))
@when(parsers.parse('registra un "{tipo}" marca "{marca}" con la falla "{falla}"'))
def registra(db_session, cli, ctx, notificador, tipo, marca, falla):
    _registrar(db_session, cli, ctx, notificador, tipo, marca, falla)


@then(parsers.parse('el sistema crea la orden en estado "{estado}"'))
def orden_creada(ctx, estado):
    assert ctx["orden"].estado == estado


@then(parsers.parse('le entrega un código con el formato "{formato}"'))
def codigo_formato(ctx, formato):
    assert re.fullmatch(r"OS-\d{4}-\d{4}", ctx["orden"].codigo), formato


@then("el cliente recibe un aviso con su código")
def aviso(ctx, notificador):
    assert any(ctx["orden"].codigo in asunto for _, asunto, _ in notificador.enviados)


@then(parsers.parse('el sistema rechaza el registro con el mensaje "{texto}"'))
def rechazo(ctx, texto):
    assert texto in str(ctx["error"].errores["falla"])


@then("no se crea ninguna orden")
def sin_orden(db_session):
    assert db_session.query(Servicio).count() == 0
