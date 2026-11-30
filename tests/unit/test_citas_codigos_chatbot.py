"""PBI-07 (citas), códigos de orden y asistente de diagnóstico."""

from datetime import date

import pytest

from src.domain import chatbot
from src.domain.citas import horas_libres, validar_cita
from src.domain.codigos import codigo_orden, enlace_whatsapp, es_codigo_orden, normalizar_codigo
from src.domain.errores import ReglaError

HOY = date(2026, 11, 30)  # lunes


def test_cita_valida():
    assert validar_cita("2026-12-01", "10:00", HOY) == date(2026, 12, 1)


@pytest.mark.parametrize(
    "fecha,hora,campo",
    [("2026-11-29", "10:00", "fecha"), ("2026-12-06", "10:00", "fecha"), ("2027-02-01", "10:00", "fecha"), ("no-es-fecha", "10:00", "fecha"), ("2026-12-01", "09:00", "hora")],
)
def test_cita_invalida(fecha, hora, campo):
    with pytest.raises(ReglaError) as e:
        validar_cita(fecha, hora, HOY)
    assert e.value.campo == campo


def test_cita_mismo_dia_es_valida_limite():
    assert validar_cita("2026-11-30", "18:00", HOY)


def test_horas_libres():
    assert "10:00" not in horas_libres(["10:00"])


def test_codigo_orden():
    assert codigo_orden(2026, 7) == "OS-2026-0007"
    assert es_codigo_orden(" os-2026-0007 ")
    assert not es_codigo_orden("2026-7")
    assert normalizar_codigo(" os-2026-0001") == "OS-2026-0001"
    with pytest.raises(ValueError):
        codigo_orden(2026, 0)


def test_enlace_whatsapp_agrega_codigo_peru():
    url = enlace_whatsapp("984 123 456", "Hola Carla")
    assert url.startswith("https://wa.me/51984123456?text=Hola%20Carla")
    assert enlace_whatsapp("+51984123456", "x").startswith("https://wa.me/51984123456")


@pytest.mark.parametrize(
    "mensaje,accion",
    [
        ("Hola", None),
        ("mi tv no enciende", "sugerir_registro"),
        ("ver precios", None),
        ("consultar estado", "consultar_estado"),
        ("registrar solicitud", "abrir_formulario"),
        ("qwerty", None),
    ],
)
def test_chatbot(mensaje, accion):
    r = chatbot.responder(mensaje)
    assert r["accion"] == accion
    assert r["respuesta"]


def test_chatbot_horarios_y_diagnostico():
    assert "Cusco" in chatbot.responder("horarios y ubicación")["respuesta"]
    assert "No enciende" in chatbot.responder("diagnóstico preliminar")["opciones"]
