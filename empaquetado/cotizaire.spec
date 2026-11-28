# -*- mode: python ; coding: utf-8 -*-
# Receta de PyInstaller para SoftwareCotizaciones.exe (un solo archivo, sin consola).
# Se usa desde crear_exe.bat:  pyinstaller --noconfirm --clean empaquetado\cotizaire.spec
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parent

datas = [
    (str(ROOT / "app" / "templates"), "app/templates"),
    (str(ROOT / "app" / "static"), "app/static"),
]
datas += collect_data_files("reportlab")
datas += collect_data_files("webview")

hiddenimports = []
hiddenimports += collect_submodules("uvicorn")
hiddenimports += collect_submodules("app")
hiddenimports += ["multipart", "python_multipart", "openpyxl", "pydantic_settings", "dotenv", "webview"]

a = Analysis(
    [str(ROOT / "cotizaire_escritorio.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["pytest", "tkinter.test"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SoftwareCotizaciones",
    icon=str(ROOT / "empaquetado" / "cotizaire.ico"),
    console=False,
    upx=False,
    version=str(ROOT / "empaquetado" / "version_info.txt"),
)
