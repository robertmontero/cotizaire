from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
STAGING = DIST / "Cotizaire"
ZIP_PATH = DIST / "Cotizaire_v2_1_1.zip"
EXCLUDE_DIRS = {
    ".venv", ".venv-exe", "build_exe", "dist_exe", "Cotizaire_programa", "__pycache__", ".git", "instance", "backups", "logs",
    "dist", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules", ".idea", ".vscode"
}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".db", ".sqlite", ".sqlite3", ".log"}
EXCLUDE_NAMES = {".env", "cotizaire.db", "desktop.ini", "Thumbs.db", "startup.log", "server.stdout.log", "server.stderr.log"}

def should_exclude(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return True
    if path.name in EXCLUDE_NAMES or path.suffix.lower() in EXCLUDE_SUFFIXES:
        return True
    if path.name.startswith(".env.") and path.name != ".env.example":
        return True
    return False

def main():
    DIST.mkdir(exist_ok=True)
    if STAGING.exists():
        shutil.rmtree(STAGING)
    STAGING.mkdir()
    for path in ROOT.rglob("*"):
        if not path.is_file() or should_exclude(path):
            continue
        target = STAGING / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(STAGING.rglob("*")):
            if path.is_file():
                archive.write(path, Path("Cotizaire") / path.relative_to(STAGING))
    print(f"Paquete creado: {ZIP_PATH}")
    print("Exclusiones aplicadas: .venv, instance, datos SQLite, logs, respaldos, .env y cachés.")

if __name__ == "__main__":
    main()
