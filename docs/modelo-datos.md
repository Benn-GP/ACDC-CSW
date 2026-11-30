# Modelo de datos

**Sí: cliente y servicio son el centro**, pero entre ellos va el **equipo**. Un cliente trae varios equipos a lo
largo del tiempo, y un mismo equipo puede volver al taller (garantía, otra falla). Si el equipo se guardara dentro
del servicio, no se podría ver el historial de un televisor ni reutilizar sus datos.

```
Cliente 1 ── N Equipo 1 ── N Servicio (orden) 1 ── N Cotización 1 ── N DetalleRepuesto N ── 1 Repuesto
                                  │ 1 ── N Pago
                                  │ 1 ── N HistorialEstado
                                  │ 1 ── 1 Encuesta
                                  └ N ── 1 Usuario (técnico)
Usuario 1 ── 0..1 Cliente   (el cliente puede existir sin cuenta web: atendido en mostrador)
Cliente 1 ── N Cita
EquipoReacondicionado 1 ── N SolicitudReacondicionado
Bitacora (registro de acciones)
```

```mermaid
erDiagram
    USUARIOS ||--o| CLIENTES : "tiene perfil"
    CLIENTES ||--o{ EQUIPOS : "trae"
    CLIENTES ||--o{ SERVICIOS : "solicita"
    EQUIPOS ||--o{ SERVICIOS : "se atiende en"
    USUARIOS ||--o{ SERVICIOS : "técnico asignado"
    SERVICIOS ||--o{ COTIZACIONES : "tiene"
    COTIZACIONES ||--o{ COTIZACION_REPUESTOS : "detalla"
    REPUESTOS ||--o{ COTIZACION_REPUESTOS : "se usa en"
    SERVICIOS ||--o{ PAGOS : "recibe"
    SERVICIOS ||--o{ HISTORIAL_ESTADOS : "registra"
    SERVICIOS ||--o| ENCUESTAS : "se califica"
    CLIENTES ||--o{ CITAS : "agenda"
    REACONDICIONADOS ||--o{ SOLICITUDES_REACONDICIONADO : "recibe"

    USUARIOS {
        int id PK
        string email UK
        string clave_hash
        string rol
        string nombres
        bool activo
    }
    CLIENTES {
        int id PK
        int usuario_id FK "nullable, unico"
        string documento UK "DNI 8 / RUC 11"
        string nombres
        string telefono
        string direccion
    }
    EQUIPOS {
        int id PK
        int cliente_id FK
        string tipo
        string marca
        string modelo
        string numero_serie
    }
    SERVICIOS {
        int id PK
        string codigo UK "OS-2026-0001"
        int cliente_id FK
        int equipo_id FK
        int tecnico_id FK
        string estado
        string prioridad
        string canal "Web/Taller"
        text falla
        date fecha_entrega
        int garantia_dias
    }
    COTIZACIONES {
        int id PK
        int servicio_id FK
        text diagnostico
        float mano_obra
        float total_repuestos
        float total
        string estado "Pendiente/Aprobada/Rechazada"
    }
    COTIZACION_REPUESTOS {
        int id PK
        int cotizacion_id FK
        int repuesto_id FK
        int cantidad
        float precio_unitario
    }
    REPUESTOS {
        int id PK
        string codigo UK
        string nombre
        int stock
        int stock_minimo
        float precio
    }
    PAGOS {
        int id PK
        int servicio_id FK
        float monto
        string metodo
        string numero_operacion
        string estado "Verificando/Verificado/Rechazado"
    }
    HISTORIAL_ESTADOS {
        int id PK
        int servicio_id FK
        string estado_anterior
        string estado_nuevo
        string usuario
        text nota
    }
    ENCUESTAS {
        int id PK
        int servicio_id FK "unico"
        int puntaje "1-5"
        string comentario
    }
    CITAS {
        int id PK
        int cliente_id FK
        date fecha
        string hora
        string motivo
        string estado
    }
    REACONDICIONADOS {
        int id PK
        string codigo UK
        string nombre
        float precio
        float precio_referencial
        int stock
        bool publicado
    }
    SOLICITUDES_REACONDICIONADO {
        int id PK
        int equipo_id FK
        string nombre
        string email
        string telefono
        string estado
    }
    BITACORA {
        int id PK
        datetime fecha
        string usuario
        string accion
    }
```

## Decisiones

| Decisión | Por qué |
|---|---|
| `Cliente` separado de `Usuario` | El taller atiende a personas sin cuenta. Si luego crean cuenta con el mismo DNI o correo, se vinculan y ven sus órdenes anteriores. |
| `Equipo` como entidad | Historial por equipo y garantías; evita repetir marca/modelo en cada orden. |
| `Cotización` aparte del servicio | Un cliente puede pedir otra opción: la cotización anterior queda «Rechazada» y se hace una nueva, sin perder la traza. |
| Detalle de repuestos con `precio_unitario` | Si el precio del repuesto cambia mañana, la cotización conserva el precio con el que se aprobó. |
| Saldo calculado (`total − pagos verificados`) | No se guarda un saldo que pueda desincronizarse; los pagos «Verificando» no cuentan hasta confirmarse. |
| `HistorialEstado` | Línea de tiempo para el cliente y evidencia de quién cambió qué. |
| Código `OS-AAAA-NNNN` | Fácil de dictar por teléfono y de escribir en el ticket. |

Implementación: `src/infrastructure/models.py` (SQLAlchemy 2.0). Pruebas de persistencia: `tests/integration/` con
SQLite en memoria (`tests/conftest.py`, fixture `db_session`).
