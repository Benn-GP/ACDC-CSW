"""PBI-04 · Seguimiento público de la orden con código y teléfono."""

from datetime import datetime

import pytest

from src.domain.errores import ReglaError
from src.infrastructure.models import Servicio
from src.use_cases import seguimiento, servicios


def test_seguimiento_publico(db_session, orden):
    assert seguimiento.seguimiento_publico(db_session, orden.codigo.lower(), "3456").id == orden.id
    for cod, tel in [(orden.codigo, "0000"), ("OS-1999-0001", "3456"), (orden.codigo, "12")]:
        with pytest.raises(ReglaError):
            seguimiento.seguimiento_publico(db_session, cod, tel)


def test_dias_en_taller_y_obtener(db_session, orden):
    assert seguimiento.dias_en_taller(orden, datetime.now()) == 0
    assert servicios.obtener_por_codigo(db_session, orden.codigo) is orden
    with pytest.raises(ReglaError):
        servicios.obtener_servicio(db_session, "abc")
    assert db_session.query(Servicio).count() == 1
