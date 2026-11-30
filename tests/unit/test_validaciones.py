"""PBI-01 · Validación de datos del cliente (particiones de equivalencia y valores límite)."""

import pytest

from src.domain.errores import ValidacionError
from src.domain.validaciones import Campo, clave_segura, numero, validar, validar_campo, validar_cliente

VALIDO = {"nombres": "Carla", "apellidos": "Quispe", "telefono": "984123456", "direccion": "Av. Sol 120"}


def test_cliente_valido_devuelve_datos_limpios():
    v = validar_cliente({**VALIDO, "nombres": "  Carla  "})
    assert v["nombres"] == "Carla"
    assert v["documento"] == ""


@pytest.mark.parametrize("campo", ["nombres", "apellidos", "telefono", "direccion"])
def test_cliente_rechaza_obligatorio_vacio(campo):
    with pytest.raises(ValidacionError) as e:
        validar_cliente({**VALIDO, campo: "   "})
    assert campo in e.value.errores


def test_cliente_reune_todos_los_errores_a_la_vez():
    with pytest.raises(ValidacionError) as e:
        validar_cliente({})
    assert set(e.value.errores) == {"nombres", "apellidos", "telefono", "direccion"}


@pytest.mark.parametrize("telefono,ok", [("123456", False), ("1234567", True), ("+51 984 123 456", True), ("1234567890123456", False), ("98412a456", False)])
def test_telefono_valores_limite(telefono, ok):
    err, _ = validar_campo(telefono, Campo("Teléfono", tipo="tel"))
    assert (err is None) is ok


@pytest.mark.parametrize("doc,ok", [("4567891", False), ("45678912", True), ("456789123", False), ("20123456789", True), ("30123456789", False)])
def test_documento_dni_o_ruc(doc, ok):
    err, _ = validar_campo(doc, Campo("DNI o RUC", tipo="documento"))
    assert (err is None) is ok


@pytest.mark.parametrize("correo,ok", [("a@b.pe", True), ("sin-arroba.pe", False), ("a@b", False), ("a b@c.com", False)])
def test_correo(correo, ok):
    err, _ = validar_campo(correo, Campo("Correo", tipo="email"))
    assert (err is None) is ok


def test_longitud_minima_y_maxima():
    assert validar_campo("ab", Campo("X", minimo=3))[0]
    assert validar_campo("abc", Campo("X", minimo=3))[0] is None
    assert validar_campo("abcd", Campo("X", maximo=3))[0]


def test_numero_acepta_coma_decimal():
    assert numero("12,50") == 12.5
    with pytest.raises(ValueError):
        numero("doce")


@pytest.mark.parametrize("valor,ok", [("-1", False), ("0", True), ("100", True), ("101", False), ("abc", False)])
def test_numero_con_rango(valor, ok):
    err, _ = validar_campo(valor, Campo("Stock", tipo="num", valor_min=0, valor_max=100))
    assert (err is None) is ok


def test_entero_rechaza_decimales():
    assert validar_campo("2.5", Campo("Stock", tipo="entero"))[0]
    assert validar_campo("3", Campo("Stock", tipo="entero"))[0] is None


def test_opcion_y_fecha():
    assert validar_campo("Z", Campo("P", tipo="opcion", opciones=("A", "B")))[0]
    assert validar_campo("2026-13-01", Campo("F", tipo="fecha"))[0]
    assert validar_campo("2026-12-01", Campo("F", tipo="fecha"))[0] is None


def test_opcional_vacio_no_es_error():
    assert validar({"x": ""}, {"x": Campo("X", requerido=False)}) == {"x": ""}


@pytest.mark.parametrize("clave,ok", [("abc12", False), ("abcdefgh", False), ("12345678", False), ("abcd1234", True)])
def test_clave_segura(clave, ok):
    assert (clave_segura(clave) is None) is ok
