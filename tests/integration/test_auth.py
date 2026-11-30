"""PBI-02 · Cuentas, inicio de sesión y roles (integración con ORM)."""

import pytest

from src.domain.errores import ReglaError, ValidacionError
from src.infrastructure.models import Cliente
from src.use_cases import auth, clientes

DATOS = {"nombres": "Luis", "apellidos": "Mamani", "telefono": "951222333", "direccion": "Jr. Puno 300, Cusco", "documento": "70112233"}


def test_cuenta_registro_e_inicio_de_sesion(db_session):
    datos = {**DATOS, "email": "Luis@Correo.pe", "clave": "segura123", "confirmar": "segura123"}
    u = auth.registrar_cuenta(db_session, datos)
    assert u.rol == "Cliente" and u.email == "luis@correo.pe"
    assert u.cliente.documento == "70112233"
    assert auth.iniciar_sesion(db_session, "LUIS@correo.pe", "segura123").id == u.id
    assert u.ultimo_acceso is not None


def test_cuenta_vincula_cliente_registrado_en_taller(db_session):
    c = clientes.registrar_cliente(db_session, DATOS)
    u = auth.registrar_cuenta(db_session, {**DATOS, "email": "luis@correo.pe", "clave": "segura123"})
    assert c.usuario_id == u.id
    assert db_session.query(Cliente).count() == 1


@pytest.mark.parametrize(
    "cambios,campo",
    [({"clave": "corta1"}, "clave"), ({"confirmar": "otra1234"}, "confirmar"), ({"email": "malo"}, "email")],
)
def test_cuenta_errores(db_session, cambios, campo):
    datos = {**DATOS, "email": "luis@correo.pe", "clave": "segura123", "confirmar": "segura123", **cambios}
    with pytest.raises(ValidacionError) as e:
        auth.registrar_cuenta(db_session, datos)
    assert campo in e.value.errores


def test_cuenta_correo_repetido(db_session, usuario_cliente):
    with pytest.raises(ValidacionError) as e:
        auth.registrar_cuenta(db_session, {**DATOS, "email": usuario_cliente.email, "clave": "segura123"})
    assert "email" in e.value.errores


@pytest.mark.parametrize("email,clave", [("cliente@test.pe", "mala"), ("nadie@test.pe", "Clave2026"), ("", "")])
def test_inicio_de_sesion_fallido(db_session, usuario_cliente, email, clave):
    with pytest.raises(ReglaError):
        auth.iniciar_sesion(db_session, email, clave)


def test_cuenta_desactivada_no_ingresa(db_session, admin, usuario_cliente):
    auth.cambiar_activo(db_session, admin, usuario_cliente.id, False)
    with pytest.raises(ReglaError, match="desactivada"):
        auth.iniciar_sesion(db_session, usuario_cliente.email, "Clave2026")
    with pytest.raises(ReglaError):
        auth.cambiar_activo(db_session, admin, admin.id, False)


def test_cambiar_clave(db_session, usuario_cliente):
    with pytest.raises(ReglaError):
        auth.cambiar_clave(db_session, usuario_cliente, "mala", "Nueva2026")
    with pytest.raises(ReglaError):
        auth.cambiar_clave(db_session, usuario_cliente, "Clave2026", "corta")
    auth.cambiar_clave(db_session, usuario_cliente, "Clave2026", "Nueva2026")
    assert auth.iniciar_sesion(db_session, usuario_cliente.email, "Nueva2026")


def test_admin_crea_personal_y_cambia_rol(db_session, admin, tecnico):
    u = auth.crear_personal(
        db_session, admin, {"nombres": "Rita", "apellidos": "Choque", "email": "rita@acdc.pe", "telefono": "984000111", "rol": "Tecnico", "clave": "Tecnico123"}
    )
    assert u in auth.tecnicos(db_session)
    with pytest.raises(ValidacionError):
        auth.crear_personal(
            db_session, admin, {"nombres": "Rita", "apellidos": "Choque", "email": "rita@acdc.pe", "telefono": "984000111", "rol": "Tecnico", "clave": "Tecnico123"}
        )
    with pytest.raises(ValidacionError):
        auth.crear_personal(db_session, admin, {"nombres": "Rita", "apellidos": "Choque", "email": "r2@acdc.pe", "telefono": "984000111", "rol": "Tecnico", "clave": "x"})
    cli = auth.crear_personal(
        db_session, admin, {"nombres": "Juan", "apellidos": "Pérez", "email": "juan@acdc.pe", "telefono": "984000112", "rol": "Cliente", "clave": "Cliente123"}
    )
    db_session.flush()
    assert cli.cliente is not None
    auth.cambiar_rol(db_session, admin, u.id, "Admin")
    assert u.rol == "Admin"
    with pytest.raises(ReglaError):
        auth.cambiar_rol(db_session, admin, admin.id, "Cliente")
    with pytest.raises(ReglaError):
        auth.cambiar_rol(db_session, admin, u.id, "Jefe")
    with pytest.raises(ReglaError):
        auth.crear_personal(db_session, tecnico, {})
    assert len(auth.listar_usuarios(db_session, "Admin")) == 2


def test_cambiar_rol_a_cliente_crea_perfil(db_session, admin, tecnico):
    auth.cambiar_rol(db_session, admin, tecnico.id, "Cliente")
    db_session.flush()
    db_session.refresh(tecnico)
    assert tecnico.cliente is not None


def test_actualizar_perfil_y_cliente_de_usuario(db_session, cliente, usuario_cliente, tecnico):
    db_session.refresh(usuario_cliente)
    auth.actualizar_perfil(db_session, usuario_cliente, {"nombres": "Carla", "apellidos": "Ríos", "telefono": "984777666", "direccion": "Av. Cultura 500"})
    assert cliente.apellidos == "Ríos" and cliente.direccion == "Av. Cultura 500"
    assert clientes.cliente_de_usuario(db_session, usuario_cliente).id == cliente.id
    nuevo = clientes.cliente_de_usuario(db_session, tecnico)
    assert nuevo.usuario_id == tecnico.id
