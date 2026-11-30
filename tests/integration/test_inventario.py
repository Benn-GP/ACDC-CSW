"""PBI-08 · Inventario de repuestos."""

import pytest

from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.models import Repuesto
from src.use_cases import cotizaciones, inventario, servicios


def test_inventario_crud(db_session, admin, tecnico, repuesto):
    r = inventario.guardar_repuesto(db_session, admin, {"nombre": "Fuente 12V", "categoria": "", "stock": "4", "stock_minimo": "2", "precio": "25,50"})
    assert r.codigo == "REP-002" and r.precio == 25.5 and r.categoria == "General"
    inventario.guardar_repuesto(db_session, admin, {"nombre": "Fuente 12V", "stock": "1", "stock_minimo": "2", "precio": "25"}, r.id)
    assert r.stock_bajo
    with pytest.raises(ValidacionError):
        inventario.guardar_repuesto(db_session, admin, {"nombre": "Tira LED 43 pulgadas", "stock": "1", "stock_minimo": "1", "precio": "1"})
    with pytest.raises(ValidacionError):
        inventario.guardar_repuesto(db_session, admin, {"nombre": "Otro", "stock": "-1", "stock_minimo": "1", "precio": "1"})
    with pytest.raises(ReglaError):
        inventario.guardar_repuesto(db_session, tecnico, {})
    inventario.ajustar_stock(db_session, admin, r.id, 10, "Compra")
    assert r.stock == 11
    for malo in (0, "x", -100):
        with pytest.raises(ReglaError):
            inventario.ajustar_stock(db_session, admin, r.id, malo)
    assert inventario.listar_repuestos(db_session, "fuente") == [r]
    assert inventario.listar_repuestos(db_session, solo_bajo=True) == []
    inventario.eliminar_repuesto(db_session, admin, r.id)
    db_session.flush()
    assert db_session.get(Repuesto, r.id) is None


def test_no_se_elimina_repuesto_usado(db_session, admin, tecnico, cliente, solicitud_valida, repuesto):
    sv = servicios.registrar_solicitud(db_session, cliente, solicitud_valida)
    servicios.tomar_servicio(db_session, sv.id, tecnico)
    servicios.registrar_recepcion(db_session, sv.id, tecnico)
    cotizaciones.registrar_cotizacion(db_session, sv.id, tecnico, "Cambio de tira LED", 20, [(repuesto.id, 1)])
    with pytest.raises(ReglaError, match="ya se usó"):
        inventario.eliminar_repuesto(db_session, admin, repuesto.id)
