# Guía para subir la versión 1.0 a GitHub con evidencia por PBI

Repositorio: https://github.com/Benn-GP/ACDC-CSW · Flujo: `feature/PBI-XX → dev → main`.

La versión nueva entra al repositorio **PBI por PBI**, cada uno en su rama, con tres commits reales:
RED (solo las pruebas, que fallan), GREEN (el código, la suite pasa) y REFACTOR (una mejora sin cambiar
comportamiento). Lo automatiza `docs/github/integrar_pbi.py`, pero **cada integrante ejecuta sus propios PBI** en
su computadora para que los commits queden con su autoría.

El procedimiento se ensayó completo sobre una copia del repositorio: todos los RED fallan, todos los GREEN
pasan y la cobertura en `dev` se mantiene entre 85 % y 99,7 % en cada paso.

---

## 0. Preparación (Product Owner, una sola vez)

Requisitos: Git, Python 3.11+, GitHub CLI (`winget install GitHub.cli`) y `gh auth login`.

```powershell
# 1) Descomprimir la versión nueva JUNTO al repositorio (no dentro):
#    C:\...\proyectos\ACDC-CSW          <- tu repositorio clonado
#    C:\...\proyectos\ACDC-CSW-v1.0     <- contenido del zip

cd C:\...\proyectos\ACDC-CSW
git checkout main
git pull
git tag v0.2-beta                         # guarda la versión que ya se validó con el taller
git push origin v0.2-beta

# 2) Rama de integración: dev nace del main actual (develop está atrasado 13 commits y queda como histórico)
git checkout -b dev
git push -u origin dev

# 3) Entorno de Python con todo lo necesario
python -m venv .venv
.venv\Scripts\activate
pip install -r ..\ACDC-CSW-v1.0\requirements-dev.txt
```

4. **Backlog en GitHub**: en Git Bash, desde la carpeta del repo:
   `bash ../ACDC-CSW-v1.0/docs/github/crear_backlog.sh`.
   Crea las etiquetas `PBI`, `flujo-critico` y `defecto`, los milestones Sprint 1–3 y los 13 Issues con historia y Gherkin.
   Si un Issue `PBI-XX` ya existe, el script no lo duplica y te avisa.
5. **Tablero**: GitHub → Projects → New project → Board. Columnas: Backlog, Sprint actual, En progreso, En revisión,
   Terminado. Agrega los 13 Issues y asigna a cada uno su responsable (sección 2).
6. **Reglas de rama** (Settings → Rules → New branch ruleset) para `main` y `dev`: «Require a pull request» con
   1 aprobación y «Block force pushes». La regla «Require status checks» (`lint-and-test`) se agrega **después** de
   fusionar PBI-13, que es el PBI que crea ese check.

## 1. Integrar un PBI (cada responsable)

```powershell
cd C:\...\proyectos\ACDC-CSW
.venv\Scripts\activate
git config user.name "Tu Nombre"             # tu cuenta de GitHub, para que el commit sea tuyo
git config user.email "tu-correo@continental.edu.pe"

python ..\ACDC-CSW-v1.0\docs\github\integrar_pbi.py lista      # orden y responsables
python ..\ACDC-CSW-v1.0\docs\github\integrar_pbi.py PBI-13     # integra tu PBI
```

El script actualiza `dev`, crea la rama y hace RED → GREEN. Luego aplica Ruff y, **si no hay nada que formatear,
te pide una mejora real** (un nombre más claro, un docstring, extraer una función) para el commit REFACTOR.
Sube la rama después de cada commit (en Actions se ve el run rojo y luego el verde) y abre el PR a `dev` con
«Cierra #N». Al final imprime los hashes para la tabla 6.2 del informe.

Después, **otro integrante** abre el PR, deja al menos un comentario, aprueba y, con el check en verde, hace
**Merge** (no squash, para que se vean los 3 commits). Recién entonces se integra el siguiente PBI.

Para ensayar sin subir nada, agrega `--sin-push`. Para deshacer un ensayo:
`git checkout dev` y luego `git branch -D feature/PBI-XX-...`.

## 2. Orden, responsables y contenido

| Orden | PBI | Responsable | Pruebas (RED) | Código (GREEN) |
|---|---|---|---|---|
| 1 | PBI-13 | Aldair | test_infraestructura | retira la estructura beta (commit `chore`), CI, Docker, pyproject, requirements, base ORM |
| 2 | PBI-01 | Fernando | conftest, test_validaciones, test_clientes | domain (errores, catálogos, validaciones), use_cases/clientes |
| 3 | PBI-02 | Yuraldi | test_auth | use_cases/auth |
| 4 | PBI-03 ★ | Yuraldi | registrar_solicitud.feature, test_solicitudes | domain (códigos, estados), use_cases/servicios |
| 5 | PBI-04 | Raúl | seguimiento.feature, test_estados, test_seguimiento | use_cases/seguimiento |
| 6 | PBI-05 ★ | Yuraldi | cotizar_aprobar.feature, test_cotizacion, test_ciclo_servicio | domain/cotizacion, use_cases/cotizaciones |
| 7 | PBI-06 | Yuraldi | test_reglas_pago, test_pagos | domain/pagos, use_cases/pagos |
| 8 | PBI-08 | Fernando | test_inventario | use_cases/inventario |
| 9 | PBI-07 | Raúl | test_citas_codigos_chatbot, test_citas | domain (citas, chatbot), use_cases/citas |
| 10 | PBI-09 | Raúl | test_reacondicionados | use_cases/reacondicionados |
| 11 | PBI-10 | Yuraldi | test_entregas, test_encuestas | use_cases (entregas, encuestas) |
| 12 | PBI-11 | Raúl | test_reportes, tests/web | use_cases/reportes, seed, portal web Flask, run_web.py |
| 13 | PBI-12 | Raúl + Benyamin | — (interfaz excluida del umbral) | app de escritorio CustomTkinter, run_desktop.py, main.py |
| 14 | docs | Benyamin | — | README, docs/ (visión, modelo, backlog, wireframes, capturas, informe) |

Pruebas en verde de la suite completa después de cada GREEN: 7, 46, 60, 66, 84, 109, 121, 123, 141, 142, 144 y 193.

## 3. Cierre de cada sprint (release)

| Sprint | PBI | Después de fusionar el último PBI del sprint |
|---|---|---|
| 1 | PBI-13, 01, 02, 03 | `python ..\ACDC-CSW-v1.0\docs\github\integrar_pbi.py release 1` |
| 2 | PBI-04, 05, 06, 08 | `... integrar_pbi.py release 2` |
| 3 | PBI-07, 09, 10, 11, 12, docs | `... integrar_pbi.py release 3` |

Cada comando abre el PR `dev → main`. Tras aprobarlo y fusionarlo, ejecuta `git checkout main`, `git pull`,
`git tag v0.3` y `git push origin v0.3` (v0.4 y v1.0 en los siguientes sprints).
Cierra el milestone y mueve las tarjetas a «Terminado».

## 4. Evidencias que van al informe

| Sección | Qué copiar | Dónde se obtiene |
|---|---|---|
| Carátula | URL del tablero | Projects |
| 2.1 Backlog | N.º de Issue de cada PBI | Issues |
| 2.2 Plan de sprints | Enlace a cada milestone | Issues → Milestones |
| 3.2 / 3.3 | PRs fusionados, autor, revisor y estado del CI | Pull requests (closed) |
| 4.2 | Captura de las reglas y de `git log --oneline --graph --all` | Settings → Rules; terminal |
| 5.2 | Un run verde de `dev` y uno de `main` | Actions |
| 6.2 | Hashes RED/GREEN/REFACTOR y resultado de pytest | Lo imprime el script; también está en el mensaje del commit |
| 7.1 / 7.2 | Run con la tabla de cobertura | Actions → job → «Test with coverage» |
| 7.3 | Issues de defectos (etiqueta `defecto`) | Issues |
| 8.4 | Constancia del cliente | Pedirla a Elio Gutiérrez |

## 5. Demo del Sprint Review

```powershell
git fetch; git status                    # debe decir «up to date with origin»
docker compose up --build                # http://localhost:5000  (admin@acdc.pe / Admin2026)
docker compose down; docker compose up   # lo registrado sigue ahí: volumen acdc_datos
pytest --cov=src/domain --cov=src/use_cases --cov=src/infrastructure
python run_desktop.py                    # app de escritorio (fuera de Docker)
```

Todos deben poder explicar cualquier PBI: rama → wireframe → .feature → commits → PR → merge.
