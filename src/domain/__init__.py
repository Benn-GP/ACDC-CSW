"""Capa de dominio: reglas de negocio puras de ACDC Electronics.

No depende de Flask, CustomTkinter ni de la base de datos. Todo lo que está aquí
se prueba con pruebas unitarias rápidas (tests/unit).
"""

from .errores import ReglaError

__all__ = ["ReglaError"]
