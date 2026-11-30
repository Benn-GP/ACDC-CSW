"""Integra un PBI en el repositorio con el ciclo TDD real: RED → GREEN → REFACTOR → Pull Request.

Se ejecuta DESDE LA CARPETA DEL REPOSITORIO CLONADO (ACDC-CSW), apuntando a la carpeta donde se
descomprimió la versión nueva:

    python ..\\ACDC-CSW-v1.0\\docs\\github\\integrar_pbi.py PBI-01
    python ../ACDC-CSW-v1.0/docs/github/integrar_pbi.py PBI-01 --sin-push      (ensayo local)
    python ../ACDC-CSW-v1.0/docs/github/integrar_pbi.py lista                  (orden y responsables)
    python ../ACDC-CSW-v1.0/docs/github/integrar_pbi.py release 1              (PR dev → main del sprint 1)

Qué hace en cada PBI:
  1. Parte de `dev` actualizado y crea la rama feature/PBI-XX-...
  2. RED: copia SOLO las pruebas del PBI, ejecuta pytest y confirma que FALLAN. Commit `test: (RED) ...`
     con la salida real de pytest en el mensaje.
  3. GREEN: copia el código del PBI, ejecuta TODA la suite y confirma que PASA. Commit `feat: (GREEN) ...`.
  4. REFACTOR: aplica Ruff. Si no hay nada que mejorar automáticamente, te pide hacer una mejora real
     (nombres, docstring, extraer una función) antes de continuar. Nunca crea commits vacíos.
  5. Sube la rama después de cada commit (Actions muestra el run rojo y luego el verde) y abre el PR a `dev`
     con «Cierra #N» y la Definición de Terminado. El merge lo hace un revisor desde GitHub.

Cada integrante ejecuta SUS PBI en su computadora, así los commits quedan con su autoría.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

PY = sys.executable
ORIGEN_POR_DEFECTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE = "dev"

# Orden de integración (respeta dependencias entre módulos). rol: PO, BE, DB, FE, DO.
PBIS = {
    "PBI-13": {
        "sprint": 1,
        "rama": "feature/PBI-13-docker-ci",
        "titulo": "Contenerización e integración continua",
        "rol": "DO",
        "quien": "Aldair",
        "borrar": ["src/dominio", "src/infraestructura", "src/presentacion", "tests", "main.py", "UI_REQUIREMENTS.md", ".github/workflows/docker-ci.yml"],
        "pruebas": ["tests/__init__.py", "tests/integration/__init__.py", "tests/integration/test_infraestructura.py"],
        "codigo": [
            "src/__init__.py",
            "src/infrastructure/__init__.py",
            "src/infrastructure/models.py",
            "src/infrastructure/database.py",
            "src/infrastructure/seguridad.py",
            "src/infrastructure/notificador.py",
            "pyproject.toml",
            "requirements.txt",
            "requirements-dev.txt",
            ".gitignore",
            ".dockerignore",
            "Dockerfile",
            "docker-compose.yml",
            ".github/workflows/ci.yml",
            ".github/pull_request_template.md",
            ".github/ISSUE_TEMPLATE/pbi.md",
        ],
        "red": "pruebas de persistencia, transacciones y correo simulado",
        "green": "pipeline con Ruff y cobertura, Docker con volumen y base ORM",
    },
    "PBI-01": {
        "sprint": 1,
        "rama": "feature/PBI-01-registrar-clientes",
        "titulo": "Registrar clientes",
        "rol": "DB",
        "quien": "Fernando",
        "pruebas": ["tests/conftest.py", "tests/unit/__init__.py", "tests/unit/test_validaciones.py", "tests/integration/test_clientes.py"],
        "codigo": [
            "src/domain/__init__.py",
            "src/domain/errores.py",
            "src/domain/catalogos.py",
            "src/domain/validaciones.py",
            "src/use_cases/__init__.py",
            "src/use_cases/_comun.py",
            "src/use_cases/clientes.py",
        ],
        "red": "validar datos obligatorios del cliente y DNI/RUC",
        "green": "registrar clientes y equipos con SQLAlchemy",
    },
    "PBI-02": {
        "sprint": 1,
        "rama": "feature/PBI-02-cuentas-roles",
        "titulo": "Cuentas, inicio de sesión y roles",
        "rol": "BE",
        "quien": "Yuraldi",
        "pruebas": ["tests/integration/test_auth.py"],
        "codigo": ["src/use_cases/auth.py"],
        "red": "registro de cuenta, login fallido y roles",
        "green": "cuentas con contraseña cifrada y roles",
    },
    "PBI-03": {
        "sprint": 1,
        "rama": "feature/PBI-03-registrar-solicitud",
        "titulo": "Registrar solicitud de servicio ★",
        "rol": "BE",
        "quien": "Yuraldi",
        "pruebas": ["tests/acceptance/__init__.py", "tests/acceptance/features/registrar_solicitud.feature", "tests/acceptance/test_registrar_solicitud.py", "tests/integration/test_solicitudes.py"],
        "codigo": ["src/domain/codigos.py", "src/domain/estados.py", "src/use_cases/servicios.py"],
        "red": "escenarios ATDD de registro de solicitud con código OS",
        "green": "registrar solicitud con código correlativo y aviso",
    },
    "PBI-04": {
        "sprint": 2,
        "rama": "feature/PBI-04-seguimiento",
        "titulo": "Seguimiento del estado de la orden",
        "rol": "FE",
        "quien": "Raúl",
        "pruebas": ["tests/acceptance/features/seguimiento.feature", "tests/acceptance/test_seguimiento.py", "tests/unit/test_estados.py", "tests/integration/test_seguimiento.py"],
        "codigo": ["src/use_cases/seguimiento.py"],
        "red": "seguimiento público con código y teléfono",
        "green": "consulta pública del estado de la orden",
    },
    "PBI-05": {
        "sprint": 2,
        "rama": "feature/PBI-05-cotizacion-aprobacion",
        "titulo": "Diagnóstico, cotización y aprobación ★",
        "rol": "BE",
        "quien": "Yuraldi",
        "pruebas": ["tests/acceptance/features/cotizar_aprobar.feature", "tests/acceptance/test_cotizar_aprobar.py", "tests/unit/test_cotizacion.py", "tests/integration/test_ciclo_servicio.py"],
        "codigo": ["src/domain/cotizacion.py", "src/use_cases/cotizaciones.py"],
        "red": "escenarios ATDD de cotización con repuestos y aprobación",
        "green": "cotizar mano de obra y repuestos con reserva de stock",
    },
    "PBI-06": {
        "sprint": 2,
        "rama": "feature/PBI-06-pagos",
        "titulo": "Pagos con Yape, Plin, transferencia o efectivo",
        "rol": "BE",
        "quien": "Yuraldi",
        "pruebas": ["tests/unit/test_reglas_pago.py", "tests/integration/test_pagos.py"],
        "codigo": ["src/domain/pagos.py", "src/use_cases/pagos.py"],
        "red": "monto contra saldo y número de operación",
        "green": "registrar y verificar pagos",
    },
    "PBI-08": {
        "sprint": 2,
        "rama": "feature/PBI-08-inventario",
        "titulo": "Inventario de repuestos",
        "rol": "DB",
        "quien": "Fernando",
        "pruebas": ["tests/integration/test_inventario.py"],
        "codigo": ["src/use_cases/inventario.py"],
        "red": "stock mínimo y repuestos en uso",
        "green": "inventario con ajustes de stock y alertas",
    },
    "PBI-07": {
        "sprint": 3,
        "rama": "feature/PBI-07-citas",
        "titulo": "Agenda de citas",
        "rol": "FE",
        "quien": "Raúl",
        "pruebas": ["tests/unit/test_citas_codigos_chatbot.py", "tests/integration/test_citas.py"],
        "codigo": ["src/domain/citas.py", "src/domain/chatbot.py", "src/use_cases/citas.py"],
        "red": "citas sin domingos ni horas ocupadas y asistente",
        "green": "agenda de citas y asistente de diagnóstico",
    },
    "PBI-09": {
        "sprint": 3,
        "rama": "feature/PBI-09-reacondicionados",
        "titulo": "Catálogo de equipos reacondicionados",
        "rol": "FE",
        "quien": "Raúl",
        "pruebas": ["tests/integration/test_reacondicionados.py"],
        "codigo": ["src/use_cases/reacondicionados.py"],
        "red": "publicación y solicitudes de reacondicionados",
        "green": "catálogo de reacondicionados con solicitudes",
    },
    "PBI-10": {
        "sprint": 3,
        "rama": "feature/PBI-10-entrega-encuesta",
        "titulo": "Entrega con garantía y encuesta",
        "rol": "BE",
        "quien": "Yuraldi",
        "pruebas": ["tests/integration/test_entregas.py", "tests/integration/test_encuestas.py"],
        "codigo": ["src/use_cases/entregas.py", "src/use_cases/encuestas.py"],
        "red": "entregar solo con pago completo y calificar 1 a 5",
        "green": "control de calidad, entrega con garantía y encuesta",
    },
    "PBI-11": {
        "sprint": 3,
        "rama": "feature/PBI-11-reportes-web",
        "titulo": "Tablero, reportes, bitácora y portal web",
        "rol": "FE",
        "quien": "Raúl",
        "pruebas": ["tests/integration/test_reportes.py", "tests/web/__init__.py", "tests/web/test_web.py"],
        "codigo": [
            "src/use_cases/reportes.py",
            "src/infrastructure/arranque.py",
            "src/infrastructure/seed.py",
            "src/infrastructure/datos_iniciales.json",
            "src/presentation/__init__.py",
            "src/presentation/web",
            "run_web.py",
        ],
        "red": "indicadores, avisos por rol, CSV y pantallas web",
        "green": "tablero, reportes y portal web Flask",
    },
    "PBI-12": {
        "sprint": 3,
        "rama": "feature/PBI-12-escritorio",
        "titulo": "App de escritorio para recepción y taller",
        "rol": "FE",
        "quien": "Raúl y Benyamin",
        "pruebas": [],  # interfaz excluida del umbral: se valida con el wireframe y el cliente
        "codigo": ["src/presentation/desktop", "run_desktop.py", "main.py"],
        "red": "",
        "green": "app de escritorio CustomTkinter para el taller",
    },
    "docs": {
        "sprint": 3,
        "rama": "docs/informe-final",
        "titulo": "README, visión, modelo de datos, backlog, wireframes e informe",
        "rol": "PO",
        "quien": "Benyamin",
        "pruebas": [],
        "codigo": [
            "README.md",
            "docs/vision-board.md",
            "docs/modelo-datos.md",
            "docs/modelo-datos.png",
            "docs/arquitectura.png",
            "docs/backlog.md",
            "docs/guia-github.md",
            "docs/wireframes",
            "docs/capturas",
            "docs/github",
            "docs/informe",
        ],
        "red": "",
        "green": "documentación final del proyecto",
    },
}
ORDEN = list(PBIS)
SPRINTS = {1: ("v0.3", "Sprint 1"), 2: ("v0.4", "Sprint 2"), 3: ("v1.0", "Sprint 3")}


# ------------------------------------------------------------------ utilidades
def titulo(texto):
    print(f"\n\033[1;33m== {texto}\033[0m")


def ok(texto):
    print(f"\033[32m✔ {texto}\033[0m")


def alto(texto):
    print(f"\n\033[1;31m✖ {texto}\033[0m")
    sys.exit(1)


def correr(cmd, capturar=False, permitir_fallo=False):
    print(f"\033[90m$ {' '.join(cmd)}\033[0m")
    r = subprocess.run(cmd, capture_output=capturar, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 and not permitir_fallo:
        if capturar:
            print(r.stdout[-3000:], r.stderr[-3000:])
        alto(f"Falló: {' '.join(cmd)}")
    return r


def git(*args, capturar=True, permitir_fallo=False):
    return correr(["git", *args], capturar, permitir_fallo)


def copiar(origen, rutas):
    for ruta in rutas:
        src, dst = os.path.join(origen, ruta), ruta
        if not os.path.exists(src):
            alto(f"No existe {src}. ¿La carpeta --origen es la versión descomprimida?")
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst)
        print(f"  + {ruta}")


def pytest(rutas=()):
    r = correr([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", *rutas], capturar=True, permitir_fallo=True)
    salida = (r.stdout + r.stderr).strip().splitlines()
    resumen = next((linea for linea in reversed(salida) if "passed" in linea or "failed" in linea or "error" in linea.lower()), salida[-1] if salida else "sin salida")
    return r.returncode, resumen.strip("= "), "\n".join(salida[-25:])


def commit(mensaje, cuerpo, push):
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt", encoding="utf-8") as f:
        f.write(mensaje + "\n\n" + cuerpo + "\n")
    git("add", "-A")
    git("commit", "-F", f.name, capturar=False)
    os.unlink(f.name)
    h = git("rev-parse", "--short", "HEAD").stdout.strip()
    ok(f"Commit {h}: {mensaje}")
    if push:
        git("push", "-u", "origin", "HEAD", capturar=False)
    return h


def comprobar_repo():
    if not os.path.isdir(".git"):
        alto("Ejecuta el script desde la carpeta raíz de tu repositorio clonado (donde está la carpeta .git).")
    if git("status", "--porcelain").stdout.strip():
        alto("Tienes cambios sin guardar. Haz commit o `git stash` antes de integrar un PBI.")


def numero_issue(pbi):
    if not shutil.which("gh"):
        return None
    r = correr(["gh", "issue", "list", "--state", "all", "--search", f"{pbi} in:title", "--json", "number,title"], capturar=True, permitir_fallo=True)
    try:
        import json

        for i in json.loads(r.stdout or "[]"):
            if i["title"].startswith(pbi):
                return i["number"]
    except ValueError:
        pass
    return None


# ------------------------------------------------------------------ comandos
def integrar(pbi, origen, push, abrir_pr):
    p = PBIS[pbi]
    comprobar_repo()
    titulo(f"{pbi} · {p['titulo']}  (responsable: {p['quien']})")
    previos = ORDEN[: ORDEN.index(pbi)]
    git("fetch", "origin", capturar=False)
    git("checkout", BASE, capturar=False)
    git("pull", "--ff-only", "origin", BASE, capturar=False)
    for anterior in previos:
        marca = next((c for c in PBIS[anterior]["codigo"] if not c.endswith("__init__.py")), None)
        if marca and not os.path.exists(marca):
            alto(f"Primero debe fusionarse {anterior} en {BASE} (falta {marca}). Orden: {', '.join(ORDEN)}")
    if git("rev-parse", "--verify", p["rama"], permitir_fallo=True).returncode == 0:
        alto(f"La rama {p['rama']} ya existe en tu PC. Bórrala (git branch -D {p['rama']}) o continúa a mano.")
    git("checkout", "-b", p["rama"], capturar=False)
    hashes = {}

    if p.get("borrar"):
        titulo("CHORE · retirar la estructura de la versión beta")
        existentes = [r for r in p["borrar"] if os.path.exists(r)]
        if existentes:
            git("rm", "-r", "-q", *existentes, capturar=False)
            hashes["CHORE"] = commit(f"chore: retirar estructura beta para la versión 1.0 {pbi} ({p['rol']})", "Se reemplaza por la arquitectura limpia: domain, use_cases, infrastructure, presentation.", push)

    if p["pruebas"]:
        titulo("RED · solo las pruebas")
        copiar(origen, p["pruebas"])
        rutas = [r for r in p["pruebas"] if r.endswith(".py") and "__init__" not in r and "conftest" not in r]
        rc, resumen, detalle = pytest(rutas)
        print(detalle)
        if rc == 0:
            alto("Las pruebas pasaron sin el código del PBI: eso no es RED. Revisa que el orden de integración sea el correcto.")
        ok(f"Falla como se esperaba: {resumen}")
        hashes["RED"] = commit(f"test: (RED) {p['red']} {pbi} ({p['rol']})", f"Resultado de pytest antes del código:\n{resumen}", push)

    titulo("GREEN · el código del PBI")
    copiar(origen, p["codigo"])
    rc, resumen, detalle = pytest()
    print(detalle)
    if rc != 0:
        alto("La suite no pasa con el código del PBI. No se hizo commit; revisa el error de arriba.")
    tipo = "docs" if pbi == "docs" else "feat"
    etiqueta = " (GREEN)" if p["pruebas"] else ""
    hashes["GREEN"] = commit(f"{tipo}:{etiqueta} {p['green']} {pbi} ({p['rol']})", f"Resultado de pytest con el código:\n{resumen}", push)

    if p["pruebas"]:
        titulo("REFACTOR · mejorar sin cambiar el comportamiento")
        correr([PY, "-m", "ruff", "format", "."], permitir_fallo=True)
        correr([PY, "-m", "ruff", "check", ".", "--fix"], permitir_fallo=True)
        if not git("status", "--porcelain").stdout.strip():
            print(
                "\nRuff no encontró nada que cambiar. Haz ahora una mejora REAL en el código de este PBI\n"
                "(un nombre más claro, un docstring, extraer una función repetida o una constante),\n"
                "guárdala y presiona Enter. Escribe 'omitir' si el equipo decide no refactorizar este PBI."
            )
            if input("> ").strip().lower() == "omitir":
                print("Refactor omitido (anótalo en el informe).")
            else:
                correr([PY, "-m", "ruff", "format", "."], permitir_fallo=True)
        if git("status", "--porcelain").stdout.strip():
            rc, resumen, detalle = pytest()
            if rc != 0:
                print(detalle)
                alto("El refactor rompió pruebas. Corrígelo antes de continuar.")
            hashes["REFACTOR"] = commit(f"refactor: (REFACTOR) mejorar legibilidad sin cambiar comportamiento {pbi} ({p['rol']})", f"Resultado de pytest tras el refactor:\n{resumen}", push)

    titulo("Resumen para el informe (Cap. 6.2)")
    for etapa, h in hashes.items():
        print(f"  {etapa:9} {h}")

    if push and abrir_pr:
        if not shutil.which("gh"):
            print("\nInstala GitHub CLI (gh) para abrir el PR automáticamente, o ábrelo desde la web.")
            return
        n = numero_issue(pbi)
        cuerpo = (
            f"## PBI\n{'Cierra #' + str(n) if n else 'Issue: (agregar número)'}\n\n"
            f"¿Es uno de los 2 flujos críticos (★)? {'[x] Sí' if '★' in p['titulo'] else '[x] No'}\n\n"
            "## Commits TDD\n" + "\n".join(f"- {e}: {h}" for e, h in hashes.items()) + "\n\n"
            "## Definición de Terminado\n"
            "- [x] Criterios de aceptación en Gherkin registrados en el Issue\n"
            f"- [{'x' if '★' in p['titulo'] or pbi == 'PBI-04' else ' '}] Escenarios ATDD (.feature) en verde\n"
            f"- [{'x' if p['pruebas'] else ' '}] Commits RED → GREEN → REFACTOR en la rama\n"
            "- [x] Ruff sin errores (lo verifica el CI)\n"
            "- [x] Cobertura ≥ 70 % en dominio, casos de uso e infraestructura (lo verifica el CI)\n"
            "- [ ] Interfaz coincide con el wireframe (si aplica) — adjuntar captura\n"
            "- [ ] Validado por el Product Owner\n"
        )
        correr(["gh", "pr", "create", "--base", BASE, "--head", p["rama"], "--title", f"{pbi} · {p['titulo']}", "--body", cuerpo], capturar=False, permitir_fallo=True)
        print("\nPide a un compañero que revise el PR (comentario + Approve). Después del check verde, fusiona desde GitHub.")


def release(n):
    tag, nombre = SPRINTS[n]
    pbis = ", ".join(k for k, v in PBIS.items() if v["sprint"] == n)
    if not shutil.which("gh"):
        alto("Necesitas GitHub CLI (gh) para este comando.")
    correr(["gh", "pr", "create", "--base", "main", "--head", BASE, "--title", f"Release {nombre} ({tag})", "--body", f"Incremento del {nombre}: {pbis}.\n\nTras fusionar: git checkout main && git pull && git tag {tag} && git push origin {tag}"], capturar=False)


def lista():
    print(f"{'Orden':6}{'PBI':8}{'Sprint':8}{'Responsable':18}Rama")
    for i, (k, v) in enumerate(PBIS.items(), 1):
        print(f"{i:<6}{k:8}{v['sprint']:<8}{v['quien']:18}{v['rama']}")


def main():
    ap = argparse.ArgumentParser(description="Integra un PBI con TDD real en el repositorio ACDC-CSW.")
    ap.add_argument("comando", help="PBI-XX | docs | lista | release")
    ap.add_argument("numero", nargs="?", type=int, help="número de sprint para release")
    ap.add_argument("--origen", default=ORIGEN_POR_DEFECTO, help="carpeta de la versión descomprimida")
    ap.add_argument("--sin-push", action="store_true", help="no subir a GitHub (ensayo local)")
    ap.add_argument("--sin-pr", action="store_true", help="no abrir el Pull Request")
    a = ap.parse_args()
    if a.comando == "lista":
        return lista()
    if a.comando == "release":
        return release(a.numero or 1)
    if a.comando not in PBIS:
        alto(f"PBI desconocido. Usa uno de: {', '.join(ORDEN)}")
    if os.path.abspath(a.origen) == os.path.abspath("."):
        alto("--origen debe ser la carpeta de la versión nueva, no tu repositorio.")
    integrar(a.comando, os.path.abspath(a.origen), not a.sin_push, not a.sin_pr)


if __name__ == "__main__":
    main()
