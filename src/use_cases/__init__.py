"""Casos de uso: orquestan las reglas del dominio y la persistencia.

Cada función recibe una sesión de SQLAlchemy (`s`) y, cuando corresponde, el usuario que realiza la
acción (`actor`). Así la web (Flask) y el escritorio (CustomTkinter) comparten exactamente la misma lógica.
"""
