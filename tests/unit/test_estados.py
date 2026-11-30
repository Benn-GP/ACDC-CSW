"""PBI-04 · Ciclo de vida de la orden de servicio."""

import pytest

from src.domain import estados as E
from src.domain.errores import ReglaError


@pytest.mark.parametrize(
    "origen,destino",
    [
        (E.REGISTRADO, E.DIAGNOSTICO),
        (E.DIAGNOSTICO, E.ESPERA),
        (E.ESPERA, E.REPARACION),
        (E.ESPERA, E.DIAGNOSTICO),
        (E.REPARACION, E.LISTO),
        (E.LISTO, E.ENTREGADO),
        (E.REGISTRADO, E.CANCELADO),
    ],
)
def test_transiciones_permitidas(origen, destino):
    E.validar_transicion(origen, destino)


@pytest.mark.parametrize("origen,destino", [(E.REGISTRADO, E.ENTREGADO), (E.REPARACION, E.CANCELADO), (E.ENTREGADO, E.REGISTRADO), (E.CANCELADO, E.DIAGNOSTICO)])
def test_transiciones_prohibidas(origen, destino):
    with pytest.raises(ReglaError):
        E.validar_transicion(origen, destino)


def test_estado_desconocido():
    with pytest.raises(ReglaError, match="desconocido"):
        E.validar_transicion("Volando", E.LISTO)


def test_progreso_valores_limite():
    assert E.progreso(E.REGISTRADO) == 0
    assert E.progreso(E.ESPERA) == 40
    assert E.progreso(E.ENTREGADO) == 100
    assert E.progreso(E.CANCELADO) == 0


def test_estados_activos_y_metadatos():
    assert E.es_activo(E.LISTO) and not E.es_activo(E.ENTREGADO)
    assert set(E.DESCRIPCION) == set(E.TODOS) == set(E.COLOR)
