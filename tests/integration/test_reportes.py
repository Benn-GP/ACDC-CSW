"""PBI-11 · Reportes, avisos, bitácora y datos iniciales."""

from datetime import date, timedelta

from src.domain import estados as E
from src.infrastructure.seed import sembrar
from src.use_cases import citas, entregas, pagos, reportes, servicios


def test_reportes_y_avisos(db_session, en_reparacion, admin, tecnico, usuario_cliente, repuesto, cliente, solicitud_valida):
    servicios.registrar_solicitud(db_session, cliente, {**solicitud_valida, "marca": "LG"})
    pagos.registrar_pago(db_session, en_reparacion.id, usuario_cliente, "100", "Yape", "123456")
    repuesto.stock = 1
    r = reportes.resumen(db_session)
    assert r["activos"] == 2 and r["pagos_por_verificar"] == 1 and r["stock_bajo"] == 1 and r["sin_tecnico"] == 1 and r["por_cobrar"] == 100
    assert reportes.servicios_por_estado(db_session)[E.REPARACION] == 1
    assert len(reportes.ingresos_por_mes(db_session, 6, date(2026, 1, 15))) == 6
    assert reportes.equipos_mas_atendidos(db_session)[0] == ("Televisor", 2)
    assert reportes.rendimiento_tecnicos(db_session)[0]["activos"] == 1
    assert {a["tipo"] for a in reportes.avisos(db_session, admin)} == {"pago", "recibir", "stock"}
    assert {a["tipo"] for a in reportes.avisos(db_session, tecnico)} == {"recibir", "trabajo"}
    entregas.terminar_reparacion(db_session, en_reparacion.id, tecnico, True, True)
    db_session.refresh(usuario_cliente)
    assert reportes.avisos(db_session, usuario_cliente)[0]["tipo"] == "listo"
    assert reportes.avisos(db_session, None) == []
    assert reportes.bitacora(db_session, "carla")
    csv = reportes.exportar_servicios_csv(db_session)
    assert csv.splitlines()[0].startswith("Código") and en_reparacion.codigo in csv


def test_datos_iniciales_son_coherentes(db_session):
    hoy = date.today()
    assert sembrar(db_session, hoy) is True
    assert sembrar(db_session, hoy) is False  # no duplica
    r = reportes.resumen(db_session, hoy)
    assert r["total_servicios"] >= 20 and r["clientes"] >= 10
    for sv in servicios.listar_servicios(db_session):
        if sv.estado == E.ENTREGADO:
            assert sv.saldo == 0
        assert sv.historial[0].estado_nuevo == E.REGISTRADO
    assert citas.agenda(db_session, hoy + timedelta(days=1))
