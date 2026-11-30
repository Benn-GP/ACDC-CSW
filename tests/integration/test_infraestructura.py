"""PBI-13 · Servicios externos y base de datos: el SMTP se reemplaza por dobles de prueba (pytest-mock)."""

import smtplib

import pytest

from src.infrastructure import database, notificador
from src.infrastructure.models import Usuario
from src.infrastructure.seguridad import cifrar, verificar


def preparar(url):
    motor = database.crear_motor(url)
    database.crear_tablas(motor)
    return database.fabrica_sesiones(motor)


def test_correo_se_envia_por_smtp_simulado(mocker):
    smtp = mocker.patch("src.infrastructure.notificador.smtplib.SMTP")
    n = notificador.NotificadorCorreo(host="smtp.test", usuario="u", clave="p")
    assert n.enviar("cliente@test.pe", "Equipo listo", "Pasa a recogerlo") is True
    conexion = smtp.return_value.__enter__.return_value
    conexion.starttls.assert_called_once()
    conexion.login.assert_called_once_with("u", "p")
    enviado = conexion.send_message.call_args.args[0]
    assert enviado["To"] == "cliente@test.pe" and enviado["Subject"] == "Equipo listo"


def test_correo_que_falla_no_rompe_la_operacion(mocker):
    mocker.patch("src.infrastructure.notificador.smtplib.SMTP", side_effect=smtplib.SMTPException("caído"))
    n = notificador.NotificadorCorreo(host="smtp.test", usuario="u", clave="p")
    assert n.enviar("cliente@test.pe", "x", "y") is False
    assert n.enviar("", "x", "y") is False


def test_notificador_memoria():
    n = notificador.NotificadorMemoria()
    assert n.enviar("", "a", "b") is False
    assert n.enviar("a@b.pe", "a", "b") and n.enviados == [("a@b.pe", "a", "b")]


def test_notificador_desde_entorno(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    assert isinstance(notificador.notificador_desde_entorno(), notificador.NotificadorMemoria)
    monkeypatch.setenv("SMTP_HOST", "smtp.test")
    monkeypatch.setenv("SMTP_PORT", "2525")
    n = notificador.notificador_desde_entorno()
    assert isinstance(n, notificador.NotificadorCorreo) and n.puerto == 2525


def test_contrasenas_cifradas():
    h = cifrar("Clave2026")
    assert h.startswith("pbkdf2:sha256") and verificar(h, "Clave2026") and not verificar(h, "otra")
    assert verificar("no-es-hash", "x") is False


def test_url_por_defecto_y_archivo(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert database.url_base_datos() == database.URL_POR_DEFECTO
    ruta = tmp_path / "sub" / "acdc.db"
    fabrica = preparar(f"sqlite:///{ruta}")
    with database.transaccion(fabrica) as s:
        s.add(Usuario(email="a@b.pe", clave_hash="x", rol="Admin", nombres="A"))
    assert ruta.exists()
    with pytest.raises(RuntimeError):
        with database.transaccion(fabrica) as s:
            s.add(Usuario(email="b@b.pe", clave_hash="x", rol="Admin", nombres="B"))
            raise RuntimeError("falla a mitad")
    with database.transaccion(fabrica) as s:
        assert s.query(Usuario).count() == 1  # la transacción fallida se revirtió


def test_datos_persisten_entre_reinicios(tmp_path):
    """Equivalente a docker compose down/up: la base en disco conserva lo registrado."""
    url = f"sqlite:///{tmp_path / 'acdc.db'}"
    f1 = preparar(url)
    with database.transaccion(f1) as s:
        n = s.query(Usuario).count()
        s.add(Usuario(email="nuevo@acdc.pe", clave_hash="x", rol="Tecnico", nombres="Nuevo"))
    f2 = preparar(url)
    with database.transaccion(f2) as s:
        assert s.query(Usuario).count() == n + 1
