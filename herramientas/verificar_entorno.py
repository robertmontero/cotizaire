"""Verifica que el entorno virtual de Cotizaire esté listo para arrancar.

Uso (siempre con el python de .venv):
    .venv\\Scripts\\python.exe herramientas\\verificar_entorno.py           -> verifica
    .venv\\Scripts\\python.exe herramientas\\verificar_entorno.py --marcar  -> registra requirements.txt como instalado

Códigos de salida:
    0 = entorno listo
    2 = faltan dependencias o alguna está dañada
    3 = requirements.txt cambió desde la última instalación
    4 = la versión de Python del entorno es menor a la requerida
Solo usa la biblioteca estándar.
"""
import hashlib
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements.txt"
MARKER = ROOT / ".venv" / "cotizaire_listo.txt"
MIN_PYTHON = (3, 11)
MODULES = ["fastapi", "uvicorn", "jinja2", "multipart", "reportlab", "openpyxl", "pydantic_settings", "dotenv"]


def requirements_hash():
    return hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()


def main():
    if "--marcar" in sys.argv:
        MARKER.write_text(requirements_hash(), encoding="ascii")
        print("Entorno marcado como listo.")
        return 0
    if sys.version_info < MIN_PYTHON:
        print(f"Python {sys.version.split()[0]} es menor a {'.'.join(map(str, MIN_PYTHON))}.")
        return 4
    missing = []
    for name in MODULES:
        try:
            importlib.import_module(name)
        except Exception as exc:  # módulo ausente o instalación dañada
            missing.append(f"{name} ({exc.__class__.__name__})")
    if missing:
        print("Dependencias faltantes o dañadas: " + ", ".join(missing))
        return 2
    try:
        recorded = MARKER.read_text(encoding="ascii").strip()
    except OSError:
        recorded = ""
    if recorded != requirements_hash():
        print("requirements.txt cambió desde la última instalación.")
        return 3
    print(f"Entorno listo (Python {sys.version.split()[0]}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
