"""PBI-09 · Catálogo de reacondicionados."""

import pytest

from src.domain.errores import ReglaError
from src.use_cases import reacondicionados


def test_reacondicionados(db_session, admin):
    datos = {
        "nombre": "Laptop Lenovo T480",
        "categoria": "Laptop",
        "descripcion": "Core i5, 8 GB, SSD 256",
        "precio": "850",
        "precio_referencial": "1800",
        "stock": "1",
        "garantia_dias": "90",
    }
    e = reacondicionados.guardar_equipo(db_session, admin, datos)
    assert e.codigo == "EQ-001" and e.ahorro == 950
    assert reacondicionados.publicados(db_session) == [e]
    sol = reacondicionados.solicitar_informacion(db_session, e.id, {"nombre": "Ana Ruiz", "email": "ana@x.pe", "telefono": "984555666"})
    assert "Lenovo" in sol.mensaje
    assert reacondicionados.solicitudes(db_session, True) == [sol]
    reacondicionados.atender_solicitud(db_session, admin, sol.id)
    assert reacondicionados.solicitudes(db_session, True) == []
    reacondicionados.guardar_equipo(db_session, admin, {**datos, "precio": "800"}, e.id)
    reacondicionados.cambiar_publicacion(db_session, admin, e.id, False)
    assert reacondicionados.publicados(db_session) == [] and reacondicionados.todos(db_session) == [e]
    with pytest.raises(ReglaError):
        reacondicionados.solicitar_informacion(db_session, e.id, {"nombre": "Ana Ruiz", "email": "ana@x.pe", "telefono": "984555666"})
