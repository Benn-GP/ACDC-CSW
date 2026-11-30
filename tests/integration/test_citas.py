"""PBI-07 · Agenda de citas."""

from datetime import date

import pytest

from src.domain.errores import ReglaError, ValidacionError
from src.use_cases import citas


def test_citas(db_session, cliente, usuario_cliente, tecnico):
    hoy = date(2026, 11, 30)
    c = citas.agendar_cita(db_session, cliente, "2026-12-01", "10:00", "Dejar laptop", hoy=hoy)
    assert "10:00" not in citas.horas_disponibles(db_session, date(2026, 12, 1))
    with pytest.raises(ValidacionError) as e:
        citas.agendar_cita(db_session, cliente, "2026-12-01", "10:00", "Otra cita", hoy=hoy)
    assert "hora" in e.value.errores
    with pytest.raises(ValidacionError):
        citas.agendar_cita(db_session, cliente, "2026-12-01", "11:00", "x", hoy=hoy)
    with pytest.raises(ValidacionError):
        citas.agendar_cita(db_session, cliente, "2026-12-06", "11:00", "Domingo", hoy=hoy)
    assert citas.citas_de_cliente(db_session, cliente.id) == [c]
    assert citas.agenda(db_session, hoy) == [c]
    with pytest.raises(ReglaError):
        citas.cambiar_estado_cita(db_session, c.id, usuario_cliente, "Atendida")
    citas.cambiar_estado_cita(db_session, c.id, usuario_cliente, "Cancelada")
    with pytest.raises(ReglaError):
        citas.cambiar_estado_cita(db_session, c.id, tecnico, "Atendida")
    with pytest.raises(ReglaError):
        citas.cambiar_estado_cita(db_session, c.id, tecnico, "Perdida")
