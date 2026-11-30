# ACDC Service Manager

Sistema de gestión de servicio técnico para **ACDC Electronics** (Av. Velasco Astete A16, Wanchaq, Cusco).
Construcción de Software · Universidad Continental · 2026 · Grupo G_ProyFinal_3.

## El problema

El taller registraba a mano a los clientes, los equipos recibidos, los diagnósticos y los pagos. Ubicar una orden,
saber en qué etapa estaba o cuánto debía un cliente exigía buscar en cuadernos y en el WhatsApp del técnico.

## La solución

Una sola base de datos con dos interfaces que comparten la misma lógica (Clean Architecture):

| Interfaz | Para quién | Qué hace |
|---|---|---|
| **Web (Flask)** | Clientes y personal | Registrar equipos, seguir la orden con código, aprobar cotizaciones, informar pagos, agendar citas, catálogo de reacondicionados; panel del taller y de administración |
| **Escritorio (CustomTkinter)** | Personal del taller | Recepción en mostrador, cola del técnico, diagnóstico y cotización, entrega, inventario, verificación de pagos y reportes |

Ciclo de una orden: `Registrado → En diagnóstico → Esperando aprobación → En reparación → Listo para entrega → Entregado` (o `Cancelado`).

## Ejecutar en local

Requisitos: Python 3.11 o superior. En Windows, Tkinter viene con el instalador de python.org.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements-dev.txt

python run_web.py               # web en http://127.0.0.1:5000
python run_desktop.py           # app de escritorio del taller
pytest                          # 193 pruebas
```

La base `data/acdc.db` se crea sola la primera vez, con los datos migrados del sistema anterior (Apps Script/Excel)
y órdenes de demostración generadas con los mismos casos de uso del sistema. Las fechas de demostración se reparten
en los últimos 6 meses para que el tablero tenga historia.

### Cuentas de demostración

| Rol | Correo | Contraseña |
|---|---|---|
| Administración | admin@acdc.pe | Admin2026 |
| Técnico | tecnico@acdc.pe | Tecnico2026 |
| Cliente | cliente@acdc.pe | Cliente2026 |

Las cuentas del sistema anterior conservan sus contraseñas (por ejemplo e@gmail.com).

## Ejecutar con Docker

```bash
git clone https://github.com/Benn-GP/ACDC-CSW.git
cd ACDC-CSW
docker compose up --build        # http://localhost:5000
docker compose down              # los datos quedan en el volumen acdc_datos
docker compose --profile pruebas run --rm pruebas   # pruebas dentro del contenedor
```

La app de escritorio no va en Docker (necesita pantalla): se ejecuta con `python run_desktop.py` y comparte la base
si apunta al mismo archivo con `DATABASE_URL`.

## Calidad

```bash
ruff check .
ruff format --check .
pytest --cov=src/domain --cov=src/use_cases --cov=src/infrastructure --cov-fail-under=70
```

| Tipo de prueba | Carpeta | Cantidad |
|---|---|---|
| Unitarias (dominio) | `tests/unit` | 85 |
| Integración (ORM con SQLite en memoria, SMTP simulado) | `tests/integration` | 54 |
| Aceptación ATDD (2 flujos críticos + seguimiento, pytest-bdd) | `tests/acceptance` | 7 escenarios |
| Humo de interfaz web (fuera del umbral) | `tests/web` | 47 |

Cobertura medida en dominio, casos de uso e infraestructura: **99 %** (umbral 70 %).

## Estructura

```
src/
  domain/          reglas puras: estados, cotización, pagos, citas, validaciones, asistente
  use_cases/       clientes, auth, servicios, pagos, citas, inventario, reacondicionados, encuestas, reportes
  infrastructure/  SQLAlchemy (models, database), seed, notificador SMTP, seguridad
  presentation/
    web/           Flask: rutas, plantillas Jinja, CSS y JS propios
    desktop/       CustomTkinter: app, vistas, componentes, ticket
tests/             unit · integration · acceptance (features) · web
docs/              vision-board, modelo-datos, backlog, wireframes, capturas, guía de GitHub
```

## Variables de entorno

| Variable | Uso | Por defecto |
|---|---|---|
| `DATABASE_URL` | Base de datos (SQLAlchemy). Admite PostgreSQL | `sqlite:///data/acdc.db` |
| `ACDC_SECRET` | Clave de sesión de Flask | `dev-acdc-2026` (cámbiala en producción) |
| `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS`, `SMTP_PORT` | Avisos por correo reales | sin correo (avisos en memoria) |

Documentación: [visión](docs/vision-board.md) · [modelo de datos](docs/modelo-datos.md) · [backlog](docs/backlog.md) · [guía de GitHub](docs/guia-github.md)
