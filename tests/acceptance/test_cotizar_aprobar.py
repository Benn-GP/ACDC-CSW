"""Pasos ATDD del flujo crítico 2 (PBI-05)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from src.domain.errores import ReglaError
from src.infrastructure.models import Repuesto
from src.use_cases import cotizaciones, servicios

scenarios("features/cotizar_aprobar.feature")


@pytest.fixture()
def ctx():
    return {}


@given("una orden en diagnóstico asignada al técnico", target_fixture="orden")
def orden_en_diagnostico(db_session, cliente, tecnico, solicitud_valida):
    sv = servicios.registrar_solicitud(db_session, cliente, solicitud_valida)
    servicios.tomar_servicio(db_session, sv.id, tecnico)
    servicios.registrar_recepcion(db_session, sv.id, tecnico, "Control remoto")
    return sv


@given(parsers.parse('un repuesto "{nombre}" con stock {stock:d} y precio {precio:d}'), target_fixture="rep")
def un_repuesto(db_session, nombre, stock, precio):
    r = Repuesto(codigo="REP-100", nombre=nombre, stock=stock, stock_minimo=1, precio=precio)
    db_session.add(r)
    db_session.flush()
    return r


@when(parsers.parse("el técnico cotiza mano de obra {mo:d} y {cant:d} unidades del repuesto"))
def cotiza(db_session, orden, tecnico, rep, ctx, mo, cant):
    try:
        ctx["cot"] = cotizaciones.registrar_cotizacion(db_session, orden.id, tecnico, "Tiras LED quemadas en el panel", mo, [(rep.id, cant)])
    except ReglaError as e:
        ctx["error"] = e


@then(parsers.parse("la cotización suma S/ {total:f}"))
def suma(ctx, total):
    assert ctx["cot"].total == total


@then(parsers.parse("el stock del repuesto baja a {n:d}"))
@then(parsers.parse("el stock del repuesto vuelve a {n:d}"))
def stock(rep, n):
    assert rep.stock == n


@when("el cliente aprueba la cotización")
def aprueba(db_session, orden, usuario_cliente):
    cotizaciones.responder_cotizacion(db_session, orden.id, usuario_cliente, True)


@when("el cliente rechaza la cotización")
def rechaza(db_session, orden, usuario_cliente):
    cotizaciones.responder_cotizacion(db_session, orden.id, usuario_cliente, False)


@then(parsers.parse('la orden pasa a "{estado}"'))
@then(parsers.parse('la orden sigue en "{estado}"'))
def estado(orden, estado):
    assert orden.estado == estado


@then(parsers.parse('el sistema rechaza la cotización con el mensaje "{texto}"'))
def rechazo(ctx, texto):
    assert texto in str(ctx["error"])
