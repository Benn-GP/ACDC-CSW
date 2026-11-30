"""PBI-06 · Pagos y verificación."""

import pytest

from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.models import Usuario
from src.use_cases import pagos


def test_pago_en_taller_se_verifica_al_instante(db_session, en_reparacion, admin, notificador):
    p = pagos.registrar_pago(db_session, en_reparacion.id, admin, "40", "Efectivo", notificador=notificador)
    assert p.estado == "Verificado" and en_reparacion.saldo == 60
    assert notificador.enviados


def test_pago_errores(db_session, en_reparacion, usuario_cliente, admin):
    with pytest.raises(ValidacionError) as e:
        pagos.registrar_pago(db_session, en_reparacion.id, usuario_cliente, "abc", "Yape", "1234")
    assert "monto" in e.value.errores
    with pytest.raises(ValidacionError) as e:
        pagos.registrar_pago(db_session, en_reparacion.id, usuario_cliente, "100", "Yape", "12")
    assert "operacion" in e.value.errores
    p = pagos.registrar_pago(db_session, en_reparacion.id, usuario_cliente, "100", "Plin", "556677")
    with pytest.raises(ValidacionError):  # lo que está en verificación cuenta como pendiente de cubrir
        pagos.registrar_pago(db_session, en_reparacion.id, usuario_cliente, "1", "Plin", "556678")
    pagos.verificar_pago(db_session, p.id, admin, False)
    assert p.estado == "Rechazado" and en_reparacion.saldo == 100
    with pytest.raises(ReglaError):
        pagos.verificar_pago(db_session, p.id, admin, True)
    assert pagos.pagos_por_estado(db_session, "Rechazado") == [p]
    assert pagos.pagos_por_estado(db_session, None) == [p]
    assert pagos.pagos_de_cliente(db_session, en_reparacion.cliente_id) == [p]


def test_pago_de_otro_cliente(db_session, en_reparacion):
    intruso = Usuario(id=999, email="x@x.pe", rol="Cliente", nombres="X", clave_hash="x")
    with pytest.raises(ReglaError):
        pagos.registrar_pago(db_session, en_reparacion.id, intruso, "10", "Efectivo")
