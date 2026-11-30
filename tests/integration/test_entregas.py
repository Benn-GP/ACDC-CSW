"""PBI-10 · Control de calidad y entrega: solo con el pago completo y confirmado."""

from datetime import date

import pytest

from src.domain import estados as E
from src.domain.errores import ReglaError
from src.use_cases import cotizaciones, entregas, pagos, servicios


def _hasta_espera(s, orden, tecnico, repuesto=None, cant=2):
    servicios.tomar_servicio(s, orden.id, tecnico)
    servicios.registrar_recepcion(s, orden.id, tecnico, "Control remoto", "Sin golpes")
    return cotizaciones.registrar_cotizacion(s, orden.id, tecnico, "Tiras LED quemadas, se cambian", "50", [(repuesto.id, cant)] if repuesto else [])


def test_flujo_completo_hasta_entrega(db_session, orden, tecnico, admin, usuario_cliente, repuesto, notificador):
    _hasta_espera(db_session, orden, tecnico, repuesto, 1)
    cotizaciones.responder_cotizacion(db_session, orden.id, usuario_cliente, True, notificador)
    assert orden.estado == E.REPARACION
    with pytest.raises(ReglaError):
        entregas.terminar_reparacion(db_session, orden.id, tecnico, True, False)
    entregas.terminar_reparacion(db_session, orden.id, tecnico, True, True, "OK", notificador)
    with pytest.raises(ReglaError, match="falta confirmar"):
        entregas.entregar(db_session, orden.id, admin)
    p = pagos.registrar_pago(db_session, orden.id, usuario_cliente, "85", "Yape", "998877")
    assert p.estado == "Verificando" and orden.saldo == 85
    pagos.verificar_pago(db_session, p.id, admin, True, notificador)
    entregas.entregar(db_session, orden.id, admin, hoy=date(2026, 11, 30))
    assert orden.estado == E.ENTREGADO and orden.fecha_entrega == date(2026, 11, 30) and orden.saldo == 0
    assert [h.estado_nuevo for h in orden.historial] == list(E.FLUJO)
    asuntos = [a for _, a, _ in notificador.enviados]
    assert len(asuntos) == 4 and asuntos[-1].endswith("Pago verificado")
