"""Cifrado de contraseñas (PBKDF2-SHA256 de Werkzeug, compatible con la versión anterior del sistema).

ACDC_HASH_ITER permite bajar las iteraciones solo en las pruebas automatizadas para que corran rápido.
"""

import os

from werkzeug.security import check_password_hash, generate_password_hash


def cifrar(clave: str) -> str:
    iteraciones = int(os.environ.get("ACDC_HASH_ITER", "600000"))
    return generate_password_hash(clave, method=f"pbkdf2:sha256:{iteraciones}")


def verificar(clave_hash: str, clave: str) -> bool:
    try:
        return check_password_hash(clave_hash, clave or "")
    except (ValueError, TypeError):
        return False
