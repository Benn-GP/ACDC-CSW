"""PBI-10 · Encuesta de satisfacción."""

import pytest

from src.domain.errores import ReglaError
from src.use_cases import encuestas, entregas


def test_encuesta(db_session, en_reparacion, tecnico, usuario_cliente):
    with pytest.raises(ReglaError, match="cuando el equipo"):
        encuestas.calificar(db_session, en_reparacion.id, usuario_cliente, 5)
    entregas.terminar_reparacion(db_session, en_reparacion.id, tecnico, True, True)
    for malo in (0, 6, "x"):
        with pytest.raises(ReglaError):
            encuestas.calificar(db_session, en_reparacion.id, usuario_cliente, malo)
    with pytest.raises(ReglaError):
        encuestas.calificar(db_session, en_reparacion.id, usuario_cliente, 5, "x" * 301)
    encuestas.calificar(db_session, en_reparacion.id, usuario_cliente, 4, "Bien")
    e = encuestas.calificar(db_session, en_reparacion.id, usuario_cliente, 5)
    assert e.puntaje == 5 and en_reparacion.encuesta is e
    with pytest.raises(ReglaError):
        encuestas.calificar(db_session, en_reparacion.id, tecnico, 5)
