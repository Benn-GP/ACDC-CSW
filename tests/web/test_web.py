"""Pruebas de humo de la interfaz web (capa de presentación, fuera del umbral de cobertura).

Recorren cada pantalla con cada rol para asegurar que todas se generan sin errores
y prueban de punta a punta los dos flujos críticos desde el navegador simulado.
"""

import re

import pytest

from src.infrastructure.notificador import NotificadorMemoria
from src.presentation.web import crear_app


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    ruta = tmp_path_factory.mktemp("web") / "acdc.db"
    return crear_app(f"sqlite:///{ruta}", prueba=True, notificador=NotificadorMemoria())


def ingresar(app, email, clave):
    c = app.test_client()
    r = c.post("/ingresar", data={"email": email, "clave": clave})
    assert r.status_code == 302, r.data[:300]
    return c


@pytest.fixture()
def admin(app):
    return ingresar(app, "admin@acdc.pe", "Admin2026")


@pytest.fixture()
def tecnico(app):
    return ingresar(app, "tecnico@acdc.pe", "Tecnico2026")


@pytest.fixture()
def cliente(app):
    return ingresar(app, "cliente@acdc.pe", "Cliente2026")


@pytest.mark.parametrize("url", ["/", "/seguimiento", "/reacondicionados", "/ingresar", "/registro", "/salud"])
def test_paginas_publicas(app, url):
    assert app.test_client().get(url).status_code == 200


def test_login_incorrecto_y_proteccion(app):
    c = app.test_client()
    r = c.post("/ingresar", data={"email": "admin@acdc.pe", "clave": "mala"})
    assert r.status_code == 200 and "no coinciden" in r.get_data(as_text=True)
    assert c.get("/taller/").status_code == 302


def test_cliente_no_entra_al_taller(cliente):
    assert cliente.get("/taller/").status_code == 403
    assert cliente.get("/admin/pagos").status_code == 403


def test_tecnico_no_entra_a_admin(tecnico):
    assert tecnico.get("/admin/usuarios").status_code == 403


@pytest.mark.parametrize(
    "url", ["/cliente/", "/cliente/solicitar", "/cliente/ordenes", "/cliente/citas", "/cliente/citas?fecha=2030-01-02", "/perfil", "/avisos", "/reacondicionados"]
)
def test_pantallas_cliente(cliente, url):
    assert cliente.get(url).status_code == 200


@pytest.mark.parametrize(
    "url",
    [
        "/taller/",
        "/taller/?vista=recibir",
        "/taller/?vista=listos",
        "/taller/ordenes",
        "/taller/ordenes?activos=1&sin_tecnico=1&q=a",
        "/taller/recepcion",
        "/taller/recepcion?q=rosa",
        "/taller/clientes",
        "/taller/inventario",
        "/taller/agenda",
        "/perfil",
        "/avisos",
    ],
)
def test_pantallas_tecnico(tecnico, url):
    assert tecnico.get(url).status_code == 200


@pytest.mark.parametrize(
    "url",
    [
        "/taller/",
        "/admin/pagos",
        "/admin/pagos?estado=todos",
        "/admin/usuarios",
        "/admin/reacondicionados",
        "/admin/reacondicionados?editar=1",
        "/admin/reportes",
        "/admin/bitacora",
        "/taller/inventario?editar=1",
        "/taller/clientes/1",
        "/avisos",
    ],
)
def test_pantallas_admin(admin, url):
    assert admin.get(url).status_code == 200


def test_todas_las_ordenes_se_muestran(admin, cliente):
    html = admin.get("/taller/ordenes").get_data(as_text=True)
    ids = sorted(set(re.findall(r"/taller/ordenes/(\d+)", html)), key=int)
    assert len(ids) >= 20
    for i in ids:
        assert admin.get(f"/taller/ordenes/{i}").status_code == 200
        assert admin.get(f"/ticket/{i}").status_code == 200
    mias = set(re.findall(r"/cliente/ordenes/(\d+)", cliente.get("/cliente/ordenes").get_data(as_text=True)))
    for i in mias:
        assert cliente.get(f"/cliente/ordenes/{i}").status_code == 200


def test_csv(admin):
    r = admin.get("/admin/reportes/servicios.csv")
    assert r.status_code == 200 and "Código" in r.get_data(as_text=True)


def test_flujo_critico_desde_la_web(app, cliente, tecnico, admin):
    # ★ PBI-03: el cliente registra su equipo
    r = cliente.post(
        "/cliente/solicitar",
        data={"tipo": "Laptop", "marca": "Dell", "modelo": "Inspiron", "tipo_servicio": "Reparación", "prioridad": "Alta", "falla": "No enciende ni muestra luz de carga"},
    )
    assert r.status_code == 302
    sid = int(re.search(r"/cliente/ordenes/(\d+)", r.headers["Location"]).group(1))
    html = cliente.get(f"/cliente/ordenes/{sid}?nueva=1").get_data(as_text=True)
    codigo = re.search(r"OS-\d{4}-\d{4}", html).group(0)
    assert codigo in app.test_client().get(f"/seguimiento?codigo={codigo}&telefono=0003").get_data(as_text=True)
    # validación visible
    r = cliente.post("/cliente/solicitar", data={"tipo": "Laptop", "marca": "", "falla": "x"})
    assert "Completa «Marca»" in r.get_data(as_text=True)
    # ★ PBI-05: el técnico toma, recibe y cotiza; el cliente aprueba y paga
    for datos in (
        {"accion": "tomar"},
        {"accion": "recepcion", "accesorios": "Cargador", "observaciones": "Sin golpes"},
        {"accion": "cotizar", "diagnostico": "Fuente de poder en corto", "mano_obra": "60", "rep_3": "1"},
    ):
        assert tecnico.post(f"/taller/ordenes/{sid}", data=datos).status_code == 302
    assert "Esperando aprobación" in cliente.get(f"/cliente/ordenes/{sid}").get_data(as_text=True)
    assert cliente.post(f"/cliente/ordenes/{sid}", data={"accion": "aprobar"}).status_code == 302
    assert cliente.post(f"/cliente/ordenes/{sid}", data={"accion": "pagar", "monto": "155", "metodo": "Yape", "operacion": "123456"}).status_code == 302
    pagos_html = admin.get("/admin/pagos").get_data(as_text=True)
    pid = re.findall(r'name="id" value="(\d+)"', pagos_html)[0]
    assert admin.post("/admin/pagos", data={"id": pid, "accion": "confirmar"}).status_code == 302
    assert tecnico.post(f"/taller/ordenes/{sid}", data={"accion": "terminar", "pruebas": "1", "limpieza": "1"}).status_code == 302
    assert tecnico.post(f"/taller/ordenes/{sid}", data={"accion": "entregar"}).status_code == 302
    assert "Entregado" in cliente.get(f"/cliente/ordenes/{sid}").get_data(as_text=True)
    assert cliente.post(f"/cliente/ordenes/{sid}", data={"accion": "calificar", "puntaje": "5"}).status_code == 302


def test_recepcion_en_mostrador(admin):
    datos = {
        "nombres": "Julia",
        "apellidos": "Ccama",
        "telefono": "984555444",
        "direccion": "Av. Tullumayo 300",
        "tipo": "Microondas",
        "marca": "LG",
        "tipo_servicio": "Reparación",
        "prioridad": "Normal",
        "falla": "No calienta los alimentos",
    }
    r = admin.post("/taller/recepcion", data=datos)
    assert r.status_code == 302 and "ticket=1" in r.headers["Location"]
    r = admin.post("/taller/recepcion", data={**datos, "telefono": ""})
    assert "Completa «Teléfono»" in r.get_data(as_text=True)


def test_registro_de_cuenta_y_citas(app):
    c = app.test_client()
    r = c.post(
        "/registro",
        data={
            "nombres": "Mario",
            "apellidos": "Puma",
            "telefono": "984999888",
            "direccion": "Calle Saphy 120",
            "email": "mario@x.pe",
            "clave": "Mario2026",
            "confirmar": "Mario2026",
        },
    )
    assert r.status_code == 302
    html = c.get("/cliente/citas?fecha=2099-01-01").get_data(as_text=True)
    assert "Agendar cita" in html
    assert c.post("/salir").status_code == 302


def test_asistente(app):
    r = app.test_client().post("/asistente", json={"mensaje": "mi tv no enciende"})
    assert r.get_json()["accion"] == "sugerir_registro"


def test_admin_gestiona_inventario_y_usuarios(admin):
    assert admin.post("/taller/inventario", data={"nombre": "Condensador 1000uF", "stock": "20", "stock_minimo": "5", "precio": "2.5"}).status_code == 302
    assert (
        admin.post(
            "/admin/usuarios", data={"nombres": "Rita", "apellidos": "Choque", "email": "rita@acdc.pe", "telefono": "984111000", "rol": "Tecnico", "clave": "Tecnico123"}
        ).status_code
        == 302
    )
    assert (
        admin.post(
            "/admin/reacondicionados",
            data={"nombre": "Tablet Samsung A7", "categoria": "Tablet", "descripcion": "Pantalla 10 pulgadas, batería nueva", "precio": "350", "stock": "1", "garantia_dias": "90"},
        ).status_code
        == 302
    )
