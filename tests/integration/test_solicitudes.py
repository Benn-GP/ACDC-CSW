"""★ PBI-03 · Registro de solicitudes, códigos, seguimiento y recepción en mostrador."""

from datetime import date

import pytest

from src.domain import estados as E
from src.domain.errores import ReglaError, ValidacionError
from src.use_cases import servicios


def test_registrar_solicitud_genera_codigo_y_avisa(db_session, orden, notificador):
    assert orden.codigo == f"OS-{date.today().year}-0001"
    assert orden.estado == E.REGISTRADO
    assert orden.historial[0].estado_nuevo == E.REGISTRADO
    assert notificador.enviados[0][0] == "cliente@test.pe"
    assert orden.codigo in notificador.enviados[0][1]


def test_codigos_correlativos(db_session, cliente, solicitud_valida, orden):
    otra = servicios.registrar_solicitud(db_session, cliente, {**solicitud_valida, "marca": "LG"}, canal="Taller")
    assert otra.codigo.endswith("-0002") and otra.canal == "Taller"
    assert servicios.siguiente_codigo(db_session, 2030) == "OS-2030-0001"


def test_solicitud_con_equipo_existente_y_errores(db_session, cliente, solicitud_valida, orden):
    misma = servicios.registrar_solicitud(db_session, cliente, {**solicitud_valida, "equipo_id": orden.equipo_id})
    assert misma.equipo_id == orden.equipo_id
    with pytest.raises(ValidacionError) as e:
        servicios.registrar_solicitud(db_session, cliente, {**solicitud_valida, "equipo_id": 999})
    assert "equipo_id" in e.value.errores
    with pytest.raises(ValidacionError) as e:
        servicios.registrar_solicitud(db_session, cliente, {"tipo": "Televisor", "marca": "", "falla": "corta"})
    assert {"marca", "falla", "tipo_servicio", "prioridad"} <= set(e.value.errores)


def test_recepcion_en_mostrador_valida_todo_junto(db_session, admin, tecnico, cliente, usuario_cliente):
    with pytest.raises(ValidacionError) as e:
        servicios.recepcion_en_mostrador(db_session, {"nombres": "Julio"}, admin)
    assert {"apellidos", "telefono", "direccion", "marca", "falla"} <= set(e.value.errores)
    datos = {
        "nombres": "Julio",
        "apellidos": "Quispe",
        "telefono": "984777111",
        "direccion": "Av. Sol 500",
        "tipo": "Televisor",
        "marca": "Sony",
        "tipo_servicio": "Reparación",
        "prioridad": "Normal",
        "falla": "No enciende desde ayer",
    }
    sv = servicios.recepcion_en_mostrador(db_session, datos, tecnico)
    assert sv.canal == "Taller" and sv.cliente.nombre_completo == "Julio Quispe"
    otra = servicios.recepcion_en_mostrador(db_session, {**datos, "equipo_id": sv.equipo_id}, admin, cliente_id=sv.cliente_id)
    assert otra.equipo_id == sv.equipo_id
    with pytest.raises(ReglaError):
        servicios.recepcion_en_mostrador(db_session, datos, usuario_cliente)
