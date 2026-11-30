"""Punto de entrada único.

python main.py            -> web (Flask) en http://127.0.0.1:5000
python main.py escritorio -> app de escritorio del taller (CustomTkinter)
"""

import sys

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("escritorio", "desktop"):
        from run_desktop import main

        main()
    else:
        from run_web import app

        app.run(port=5000)
