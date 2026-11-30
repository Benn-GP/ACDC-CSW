"""PBI-06 · Reglas de pago, entrega y garantía."""

from datetime import date

import pytest

from src.domain import estados as E
from src.domain.errores import ReglaError
from src.domain.pagos import en_garantia, fin_garantia, puede_entregar, validar_pago


def test_pago_valido_digital_y_efectivo():
    validar_pago(E.REPARACION, 100, 0, 100, "Yape", "123456")
    validar_pago(E.LISTO, 100, 40, 60, "Efectivo")


@pytest.mark.parametrize(
    "estado,total,pagado,monto,metodo,op,campo",
    [
        (E.ESPERA, 100, 0, 100, "Yape", "1234", "orden"),
        (E.REPARACION, 100, 0, 100, "Bitcoin", "1234", "metodo"),
        (E.REPARACION, 100, 100, 10, "Yape", "1234", "orden"),
        (E.REPARACION, 100, 0, 0, "Yape", "1234", "monto"),
        (E.REPARACION, 100, 0, 100.01, "Yape", "1234", "monto"),
        (E.REPARACION, 100, 0, 100, "Plin", "123", "operacion"),
    ],
)
def test_pago_invalido(estado, total, pagado, monto, metodo, op, campo):
    with pytest.raises(ReglaError) as e:
        validar_pago(estado, total, pagado, monto, metodo, op)
    assert e.value.campo == campo


def test_no_se_entrega_sin_pago_completo():
    with pytest.raises(ReglaError, match="falta confirmar S/ 30.00"):
        puede_entregar(E.LISTO, 100, 70)
    puede_entregar(E.LISTO, 100, 100)


def test_garantia_de_90_dias():
    entrega = date(2026, 11, 1)
    assert fin_garantia(entrega, 90) == date(2026, 1, 30).replace(year=2027)
    assert en_garantia(entrega, 90, date(2027, 1, 30))
    assert not en_garantia(entrega, 90, date(2027, 1, 31))
    assert not en_garantia(None, 90, date(2026, 11, 2))
