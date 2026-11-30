"""PBI-04 / ★ PBI-05 / PBI-10 · Ciclo de la orden: asignación, recepción, cotización, aprobación, entrega y cancelación."""

import pytest

from src.domain import estados as E
from src.domain.errores import ReglaError, ValidacionError
from src.use_cases import cotizaciones, servicios


def _hasta_espera(s, orden, tecnico, repuesto=None, cant=2):
    servicios.tomar_servicio(s, orden.id, tecnico)
    servicios.registrar_recepcion(s, orden.id, tecnico, "Control remoto", "Sin golpes")
    return cotizaciones.registrar_cotizacion(s, orden.id, tecnico, "Tiras LED quemadas, se cambian", "50", [(repuesto.id, cant)] if repuesto else [])


def test_tomar_y_asignar(db_session, orden, tecnico, otro_tecnico, admin):
    servicios.tomar_servicio(db_session, orden.id, tecnico)
    with pytest.raises(ReglaError, match="otro técnico"):
        servicios.tomar_servicio(db_session, orden.id, otro_tecnico)
    servicios.asignar_tecnico(db_session, orden.id, otro_tecnico.id, admin)
    assert orden.tecnico_id == otro_tecnico.id
    with pytest.raises(ReglaError):
        servicios.asignar_tecnico(db_session, orden.id, admin.id, admin)
    with pytest.raises(ReglaError):
        servicios.asignar_tecnico(db_session, orden.id, otro_tecnico.id, tecnico)


def test_recepcion_requiere_tecnico_asignado(db_session, orden, tecnico, admin):
    with pytest.raises(ReglaError, match="Toma este equipo"):
        servicios.registrar_recepcion(db_session, orden.id, tecnico)
    with pytest.raises(ReglaError, match="Asigna un técnico"):
        servicios.registrar_recepcion(db_session, orden.id, admin)
    servicios.tomar_servicio(db_session, orden.id, tecnico)
    with pytest.raises(ReglaError):
        servicios.registrar_recepcion(db_session, orden.id, tecnico, "", "x" * 301)
    servicios.registrar_recepcion(db_session, orden.id, tecnico, "Cargador", "Rayón leve")
    assert orden.estado == E.DIAGNOSTICO and orden.accesorios == "Cargador"
    with pytest.raises(ReglaError):
        servicios.tomar_servicio(db_session, orden.id, tecnico)


def test_cotizacion_reserva_stock(db_session, orden, tecnico, repuesto, notificador):
    cot = _hasta_espera(db_session, orden, tecnico, repuesto)
    assert cot.total == 50 + 2 * 35
    assert repuesto.stock == 3
    assert orden.estado == E.ESPERA and orden.total == 120


def test_cotizacion_con_errores(db_session, orden, tecnico, repuesto):
    servicios.tomar_servicio(db_session, orden.id, tecnico)
    servicios.registrar_recepcion(db_session, orden.id, tecnico)
    with pytest.raises(ValidacionError) as e:
        cotizaciones.registrar_cotizacion(db_session, orden.id, tecnico, "corto", "abc", [(repuesto.id, "x"), (999, 1)])
    assert {"diagnostico", "mano_obra", "repuestos"} <= set(e.value.errores)
    with pytest.raises(ValidacionError) as e:
        cotizaciones.registrar_cotizacion(db_session, orden.id, tecnico, "Diagnóstico completo", "10", [(repuesto.id, 6)])
    assert "repuestos" in e.value.errores
    assert repuesto.stock == 5
    cot = cotizaciones.registrar_cotizacion(db_session, orden.id, tecnico, "Diagnóstico completo", "10", [(repuesto.id, 0)])
    assert cot.total == 10


def test_cliente_rechaza_y_se_devuelve_stock(db_session, orden, tecnico, repuesto, usuario_cliente):
    _hasta_espera(db_session, orden, tecnico, repuesto)
    cotizaciones.responder_cotizacion(db_session, orden.id, usuario_cliente, aprobar=False)
    assert orden.estado == E.CANCELADO and repuesto.stock == 5
    assert orden.cotizacion.estado == "Rechazada" and orden.total == 0
    with pytest.raises(ReglaError, match="ya fue respondida"):
        cotizaciones.responder_cotizacion(db_session, orden.id, usuario_cliente, aprobar=True)


def test_otro_cliente_no_puede_responder(db_session, orden, tecnico, admin):
    _hasta_espera(db_session, orden, tecnico)
    intruso = type("U", (), {"rol": "Cliente", "id": 999, "email": "x@x.pe"})()
    with pytest.raises(ReglaError, match="no pertenece"):
        cotizaciones.responder_cotizacion(db_session, orden.id, intruso, True)


def test_rehacer_diagnostico(db_session, orden, tecnico, repuesto):
    _hasta_espera(db_session, orden, tecnico, repuesto)
    cotizaciones.rehacer_diagnostico(db_session, orden.id, tecnico, "El cliente pide repuesto genérico")
    assert orden.estado == E.DIAGNOSTICO and repuesto.stock == 5
    with pytest.raises(ReglaError):
        cotizaciones.rehacer_diagnostico(db_session, orden.id, tecnico, "")


def test_cancelar(db_session, orden, usuario_cliente, tecnico, repuesto):
    with pytest.raises(ReglaError):
        servicios.cancelar(db_session, orden.id, usuario_cliente, "no")
    servicios.cancelar(db_session, orden.id, usuario_cliente, "Ya no lo necesito")
    assert orden.estado == E.CANCELADO


def test_cliente_no_cancela_despues_de_revision(db_session, orden, usuario_cliente, tecnico, repuesto):
    _hasta_espera(db_session, orden, tecnico, repuesto)
    with pytest.raises(ReglaError, match="Llama al taller"):
        servicios.cancelar(db_session, orden.id, usuario_cliente, "Muy caro para mí")
    servicios.cancelar(db_session, orden.id, tecnico, "Cliente no responde")
    assert repuesto.stock == 5


def test_prioridad_listados_y_cola(db_session, orden, tecnico, admin, cliente, solicitud_valida):
    servicios.cambiar_prioridad(db_session, orden.id, admin, "Alta")
    with pytest.raises(ReglaError):
        servicios.cambiar_prioridad(db_session, orden.id, admin, "Urgente")
    otra = servicios.registrar_solicitud(db_session, cliente, {**solicitud_valida, "marca": "LG", "prioridad": "Baja"})
    assert [x.id for x in servicios.cola_tecnico(db_session, tecnico, "recibir")] == [orden.id, otra.id]
    servicios.tomar_servicio(db_session, orden.id, tecnico)
    assert servicios.cola_tecnico(db_session, tecnico) == [orden]
    assert servicios.cola_tecnico(db_session, tecnico, "listos") == []
    assert len(servicios.listar_servicios(db_session, texto="carla")) == 2
    assert servicios.listar_servicios(db_session, estado=E.REGISTRADO, sin_tecnico=True) == [otra]
    assert servicios.listar_servicios(db_session, tecnico_id=tecnico.id, solo_activos=True, cliente_id=cliente.id) == [orden]


def test_orden_cerrada_no_se_asigna(db_session, orden, admin, tecnico):
    servicios.cancelar(db_session, orden.id, admin, "Duplicada por error")
    with pytest.raises(ReglaError, match="cerrada"):
        servicios.asignar_tecnico(db_session, orden.id, tecnico.id, admin)
