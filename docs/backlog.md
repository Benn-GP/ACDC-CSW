# Product Backlog — ACDC Service Manager

Cada PBI es un Issue de GitHub con la etiqueta `PBI`, su estimación y su Milestone. ★ = flujo crítico con ATDD automatizado (`tests/acceptance/`).

| ID | PBI | Prioridad | Puntos | Sprint | Responsable | Rama | Wireframe |
|---|---|---|---|---|---|---|---|
| PBI-01 | Registrar clientes | Alta | 3 | S1 | Fernando Medina Morales | `feature/PBI-01-registrar-clientes` | [ver](wireframes/PBI-01.png) |
| PBI-02 | Cuentas, inicio de sesión y roles | Alta | 5 | S1 | Yuraldi Castelo Torre | `feature/PBI-02-cuentas-roles` | [ver](wireframes/PBI-02.png) |
| PBI-03 ★ | Registrar solicitud de servicio | Alta | 5 | S1 | Yuraldi Castelo Torre | `feature/PBI-03-registrar-solicitud` | [ver](wireframes/PBI-03.png) |
| PBI-04 | Seguimiento del estado de la orden | Alta | 5 | S2 | Raul Mayta Mollo | `feature/PBI-04-seguimiento` | [ver](wireframes/PBI-04.png) |
| PBI-05 ★ | Diagnóstico, cotización y aprobación | Alta | 8 | S2 | Yuraldi Castelo Torre | `feature/PBI-05-cotizacion-aprobacion` | [ver](wireframes/PBI-05.png) |
| PBI-06 | Pagos con Yape, Plin, transferencia o efectivo | Media | 5 | S2 | Yuraldi Castelo Torre | `feature/PBI-06-pagos` | [ver](wireframes/PBI-06.png) |
| PBI-07 | Agenda de citas | Media | 3 | S3 | Raul Mayta Mollo | `feature/PBI-07-citas` | [ver](wireframes/PBI-07.png) |
| PBI-08 | Inventario de repuestos | Media | 5 | S2 | Fernando Medina Morales | `feature/PBI-08-inventario` | [ver](wireframes/PBI-08.png) |
| PBI-09 | Catálogo de equipos reacondicionados | Baja | 3 | S3 | Raul Mayta Mollo | `feature/PBI-09-reacondicionados` | [ver](wireframes/PBI-09.png) |
| PBI-10 | Entrega con garantía y encuesta | Media | 3 | S3 | Yuraldi Castelo Torre | `feature/PBI-10-entrega-encuesta` | [ver](wireframes/PBI-10.png) |
| PBI-11 | Tablero, reportes, bitácora y portal web | Media | 5 | S3 | Raul Mayta Mollo | `feature/PBI-11-reportes-web` | [ver](wireframes/PBI-11.png) |
| PBI-12 | App de escritorio para recepción y taller | Alta | 8 | S3 | Raul Mayta Mollo | `feature/PBI-12-escritorio` | [ver](wireframes/PBI-12.png) |
| PBI-13 | Contenerización e integración continua | Alta | 3 | S1 | Aldair Noe Escalante Barboza | `feature/PBI-13-docker-ci` | [ver](wireframes/PBI-13.png) |

## PBI-01 · Registrar clientes

Como recepcionista del taller deseo registrar a los clientes con nombre, apellidos, teléfono y dirección para tener sus datos organizados y ubicarlos rápido.

```gherkin
Dado un cliente con nombres, apellidos, teléfono y dirección completos
Cuando el recepcionista lo registra
Entonces el sistema lo guarda y queda en la bitácora

Dado un registro con el teléfono vacío
Cuando se intenta guardar
Entonces el sistema muestra «Completa «Teléfono»» y no guarda nada
```

- **Pruebas:** tests/conftest.py, tests/unit/test_validaciones.py, tests/integration/test_clientes.py
- **Código:** src/domain/validaciones.py, src/domain/errores.py, src/domain/catalogos.py, src/use_cases/_comun.py, src/use_cases/clientes.py
- **Rama:** `feature/PBI-01-registrar-clientes`

## PBI-02 · Cuentas, inicio de sesión y roles

Como usuario del sistema deseo ingresar con mi correo y contraseña para ver solo las funciones de mi rol (cliente, técnico o administración).

```gherkin
Dado un usuario activo con contraseña válida
Cuando ingresa sus credenciales
Entonces accede a su panel según su rol

Dado una contraseña incorrecta
Cuando intenta ingresar
Entonces ve «El correo o la contraseña no coinciden» y el intento queda en la bitácora
```

- **Pruebas:** tests/integration/test_auth.py
- **Código:** src/use_cases/auth.py
- **Rama:** `feature/PBI-02-cuentas-roles`

## PBI-03 ★ · Registrar solicitud de servicio

Como cliente deseo registrar mi equipo y la falla que presenta para que el taller lo atienda y pueda seguir su estado con un código.

```gherkin
Dado un cliente registrado
Cuando registra un Televisor Samsung con la falla «Tiene sonido pero no imagen»
Entonces se crea la orden en estado «Registrado» con un código OS-AAAA-NNNN
Y el cliente recibe un aviso con su código

Dado una falla con menos de 10 caracteres
Cuando intenta registrarla
Entonces el sistema la rechaza y no crea la orden
```

- **Pruebas:** tests/acceptance/features/registrar_solicitud.feature, tests/acceptance/test_registrar_solicitud.py, tests/integration/test_solicitudes.py
- **Código:** src/domain/codigos.py, src/domain/estados.py, src/use_cases/servicios.py
- **Rama:** `feature/PBI-03-registrar-solicitud`

## PBI-04 · Seguimiento del estado de la orden

Como cliente deseo ver en qué etapa está mi equipo (aun sin cuenta, con mi código y teléfono) para no tener que llamar al taller.

```gherkin
Dado una orden en «En reparación»
Cuando el cliente consulta con su código y los últimos 4 dígitos de su teléfono
Entonces ve la barra de avance y el historial

Dado un teléfono que no coincide
Cuando consulta
Entonces el sistema no muestra la orden
```

- **Pruebas:** tests/acceptance/features/seguimiento.feature, tests/acceptance/test_seguimiento.py, tests/unit/test_estados.py, tests/integration/test_seguimiento.py
- **Código:** src/use_cases/seguimiento.py
- **Rama:** `feature/PBI-04-seguimiento`

## PBI-05 ★ · Diagnóstico, cotización y aprobación

Como técnico deseo registrar el diagnóstico y cotizar mano de obra y repuestos para que el cliente apruebe la reparación antes de empezar.

```gherkin
Dado una orden en diagnóstico y un repuesto con stock 5 a S/ 35
Cuando el técnico cotiza S/ 50 de mano de obra y 2 repuestos
Entonces la cotización suma S/ 120.00 y el stock baja a 3
Cuando el cliente aprueba
Entonces la orden pasa a «En reparación»

Dado que el cliente rechaza
Entonces la orden se cancela y el stock vuelve a 5
```

- **Pruebas:** tests/acceptance/features/cotizar_aprobar.feature, tests/acceptance/test_cotizar_aprobar.py, tests/unit/test_cotizacion.py, tests/integration/test_ciclo_servicio.py
- **Código:** src/domain/cotizacion.py, src/use_cases/cotizaciones.py
- **Rama:** `feature/PBI-05-cotizacion-aprobacion`

## PBI-06 · Pagos con Yape, Plin, transferencia o efectivo

Como cliente deseo informar mi pago digital y como administrador verificarlo para que el taller entregue solo equipos pagados.

```gherkin
Dado una orden aprobada con saldo S/ 100
Cuando el cliente informa un Yape de S/ 100 con N.º de operación
Entonces el pago queda «Verificando»
Cuando la administración lo confirma
Entonces el saldo queda en S/ 0.00

Dado un monto mayor al saldo
Entonces el sistema lo rechaza
```

- **Pruebas:** tests/unit/test_reglas_pago.py, tests/integration/test_pagos.py
- **Código:** src/domain/pagos.py, src/use_cases/pagos.py
- **Rama:** `feature/PBI-06-pagos`

## PBI-07 · Agenda de citas

Como cliente deseo agendar una hora para dejar o recoger mi equipo para no esperar en el taller.

```gherkin
Dado un día de lunes a sábado con la hora 10:00 libre
Cuando el cliente agenda a las 10:00
Entonces la cita queda confirmada y esa hora deja de estar libre

Dado un domingo
Entonces el sistema indica que no se atiende ese día
```

- **Pruebas:** tests/unit/test_citas_codigos_chatbot.py, tests/integration/test_citas.py
- **Código:** src/domain/citas.py, src/domain/chatbot.py, src/use_cases/citas.py
- **Rama:** `feature/PBI-07-citas`

## PBI-08 · Inventario de repuestos

Como administrador deseo controlar el stock de repuestos y ver alertas de stock bajo para no quedarme sin piezas.

```gherkin
Dado un repuesto con stock 1 y mínimo 2
Cuando se consulta el inventario
Entonces aparece marcado como stock bajo

Dado un repuesto usado en cotizaciones
Cuando se intenta eliminar
Entonces el sistema lo impide
```

- **Pruebas:** tests/integration/test_inventario.py
- **Código:** src/use_cases/inventario.py
- **Rama:** `feature/PBI-08-inventario`

## PBI-09 · Catálogo de equipos reacondicionados

Como visitante deseo ver equipos reacondicionados con garantía y pedir información para comprar un equipo más barato y reducir residuos.

```gherkin
Dado un equipo publicado con stock
Cuando el visitante pulsa «Me interesa» y deja sus datos
Entonces la solicitud llega a la administración

Dado un equipo oculto
Entonces no aparece en el catálogo
```

- **Pruebas:** tests/integration/test_reacondicionados.py
- **Código:** src/use_cases/reacondicionados.py
- **Rama:** `feature/PBI-09-reacondicionados`

## PBI-10 · Entrega con garantía y encuesta

Como técnico deseo registrar el control de calidad y la entrega, y como cliente calificar el servicio, para cerrar la orden con garantía.

```gherkin
Dado una orden «Listo para entrega» con saldo pendiente
Cuando se intenta entregar
Entonces el sistema indica cuánto falta confirmar

Dado un pago completo
Cuando se entrega
Entonces empieza la garantía de 90 días y el cliente puede calificar de 1 a 5
```

- **Pruebas:** tests/integration/test_entregas.py, tests/integration/test_encuestas.py
- **Código:** src/use_cases/entregas.py, src/use_cases/encuestas.py
- **Rama:** `feature/PBI-10-entrega-encuesta`

## PBI-11 · Tablero, reportes, bitácora y portal web

Como administrador deseo ver indicadores, ingresos y el rendimiento de técnicos, y exportar a Excel, para tomar decisiones.

```gherkin
Dado pagos verificados en el mes
Cuando la administración abre el tablero
Entonces ve ingresos del mes, órdenes por estado y avisos
Cuando descarga el reporte
Entonces obtiene un CSV que Excel abre con tildes
```

- **Pruebas:** tests/integration/test_reportes.py, tests/web/test_web.py
- **Código:** src/use_cases/reportes.py, src/infrastructure/seed.py, src/presentation/web/, run_web.py
- **Rama:** `feature/PBI-11-reportes-web`

## PBI-12 · App de escritorio para recepción y taller

Como personal del taller deseo una app de escritorio para recibir equipos en mostrador y trabajar órdenes sin depender del navegador.

```gherkin
Dado un cliente que llega sin cuenta
Cuando el recepcionista completa sus datos, el equipo y la falla
Entonces se crea la orden «Taller» y se imprime el ticket

Dado datos incompletos
Entonces se marcan en rojo todos los campos faltantes a la vez
```

- **Pruebas:** — (interfaz excluida del umbral; validada con wireframe y cliente)
- **Código:** src/presentation/desktop/, run_desktop.py, main.py
- **Rama:** `feature/PBI-12-escritorio`

## PBI-13 · Contenerización e integración continua

Como equipo de desarrollo deseo levantar el sistema con Docker y validar cada PR con Ruff y pytest para entregar incrementos estables.

```gherkin
Dado un equipo limpio con Docker
Cuando se ejecuta docker compose up --build
Entonces la web responde en http://localhost:5000
Y los datos persisten tras docker compose down/up

Dado un PR con cobertura menor a 70 %
Entonces el pipeline falla
```

- **Pruebas:** tests/integration/test_infraestructura.py
- **Código:** .github/workflows/ci.yml, Dockerfile, docker-compose.yml, pyproject.toml, src/infrastructure/{models,database,seguridad,notificador}.py
- **Rama:** `feature/PBI-13-docker-ci`

## Plan de sprints

| Sprint | Objetivo | PBIs | Puntos |
|---|---|---|---|
| Sprint 1 | Base del sistema: pipeline, clientes, cuentas y registro de solicitudes | PBI-13, PBI-01, PBI-02, PBI-03★ | 16 |
| Sprint 2 | Flujo técnico: seguimiento, cotización con aprobación, pagos e inventario | PBI-04, PBI-05★, PBI-06, PBI-08 | 23 |
| Sprint 3 | Cierre y valor agregado: citas, reacondicionados, entrega, reportes y escritorio | PBI-07, PBI-09, PBI-10, PBI-11, PBI-12 | 22 |
