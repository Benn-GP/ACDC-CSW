"""★ PBI-05 · Cálculo de la cotización (valores límite)."""

import pytest

from src.domain.cotizacion import LineaRepuesto, cotizar
from src.domain.errores import ReglaError


def test_cotizar_suma_mano_de_obra_y_repuestos():
    c = cotizar(80, [LineaRepuesto("LED", 2, 20), LineaRepuesto("Fusible", 1, 15.5)])
    assert (c.mano_obra, c.total_repuestos, c.total) == (80, 55.5, 135.5)


def test_cotizar_solo_mano_de_obra():
    assert cotizar(60).total == 60


@pytest.mark.parametrize("mano_obra", [-0.01, -1])
def test_cotizar_rechaza_mano_de_obra_negativa(mano_obra):
    with pytest.raises(ReglaError):
        cotizar(mano_obra)


def test_cotizar_limite_cero_con_repuesto_es_valido():
    assert cotizar(0, [LineaRepuesto("LED", 1, 20)]).total == 20


def test_cotizar_total_cero_no_es_valido():
    with pytest.raises(ReglaError, match="mayor que"):
        cotizar(0)


def test_cotizar_monto_absurdo():
    with pytest.raises(ReglaError):
        cotizar(100_001)


@pytest.mark.parametrize("cantidad,stock,ok", [(0, 5, False), (5, 5, True), (6, 5, False)])
def test_stock_valores_limite(cantidad, stock, ok):
    linea = LineaRepuesto("LED", cantidad, 20, stock)
    if ok:
        assert cotizar(10, [linea]).total_repuestos == cantidad * 20
    else:
        with pytest.raises(ReglaError):
            cotizar(10, [linea])


def test_precio_negativo_de_repuesto():
    with pytest.raises(ReglaError):
        cotizar(10, [LineaRepuesto("LED", 1, -5)])
