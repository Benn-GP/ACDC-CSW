"""Inicia la aplicación de escritorio del taller (CustomTkinter).

    python run_desktop.py

Usa la misma base de datos que la web (data/acdc.db o DATABASE_URL).
"""

import os

from src.infrastructure.arranque import preparar
from src.presentation.desktop.app import App


def main():
    fabrica = preparar()
    App(fabrica, url_web=os.environ.get("ACDC_URL_WEB", "http://127.0.0.1:5000")).mainloop()


if __name__ == "__main__":
    main()
