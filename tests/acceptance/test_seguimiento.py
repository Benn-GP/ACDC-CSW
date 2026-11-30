"""Pasos ATDD del seguimiento sin cuenta (PBI-04)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from src.domain.errores import ReglaError
from src.use_cases import clientes, seguimiento, servicios

scenarios("features/seguimiento.feature")


@pytest.fixture()
def ctx():
    return {}


@given(parsers.parse('una orden registrada para un cliente con teléfono "{telefono}"'), target_fixture="orden_cliente")
def orden_registrada(db_session, telefono):
    c = clientes.registrar_cliente(db_session, {"nombres": "Rosa", "apellidos": "Huamán", "telefono": telefono, "direccion": "Av. Cultura 1020"})
    datos = {"tipo": "Celular", "marca": "Xiaomi", "tipo_servicio": "Reparación", "prioridad": "Normal", "falla": "No carga la batería"}
    return servicios.registrar_solicitud(db_session, c, datos)


@when(parsers.parse('consulta el seguimiento con su código y los dígitos "{digitos}"'))
def consulta(db_session, orden_cliente, ctx, digitos):
    try:
        ctx["orden"] = seguimiento.seguimiento_publico(db_session, orden_cliente.codigo, digitos)
    except ReglaError as e:
        ctx["error"] = e


@then(parsers.parse('ve que su orden está en estado "{estado}"'))
def ve_estado(ctx, estado):
    assert ctx["orden"].estado == estado


@then(parsers.parse('el sistema responde "{texto}"'))
def responde(ctx, texto):
    assert texto in str(ctx["error"])
