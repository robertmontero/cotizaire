import os
import sys
from pathlib import Path
from uuid import uuid4
from pydantic_settings import BaseSettings, SettingsConfigDict

# CODE_DIR: donde están plantillas, estilos y fuentes (dentro del .exe cuando está empaquetado).
CODE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
FROZEN = bool(getattr(sys, "frozen", False))

# PROJECT_DIR: carpeta escribible con datos, registros, respaldos y .env.
#  - Cotizaire.exe  -> %LOCALAPPDATA%\Cotizaire (no se pierde al reemplazar el .exe)
#  - Carpeta con .bat -> la misma carpeta del proyecto (como en versiones anteriores)
#  - COTIZAIRE_HOME permite elegir otra ubicación.
if os.environ.get("COTIZAIRE_HOME"):
    PROJECT_DIR = Path(os.environ["COTIZAIRE_HOME"])
elif FROZEN:
    PROJECT_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Cotizaire"
else:
    PROJECT_DIR = CODE_DIR
PROJECT_DIR.mkdir(parents=True, exist_ok=True)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_DIR / ".env",
        env_file_encoding="utf-8",
        env_prefix="COTIZAIRE_",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Software Cotizaciones"
    app_version: str = "2.4.0"
    host: str = "127.0.0.1"
    port: int = 8765
    company_name: str = "CONSTRUAIRE DEL CARIBE S.A.S."
    company_nit: str = "900822765-8"
    company_address: str = "Calle 9 N° 20A-05, Santa Marta, Magdalena"
    company_phones: str = "311 507 0712 · 300 526 5226"
    company_email: str = "construairedelcaribe@gmail.com"
    company_website: str = ""
    # Régimen frente al IVA tal como figura en el RUT de la empresa (Estatuto Tributario).
    company_tax_regime: str = "Responsable de IVA"
    # Textos predeterminados de cada nueva cotización (editables en cada propuesta).
    default_payment_terms: str = "50% de anticipo para iniciar; saldo contra entrega a satisfacción."
    default_delivery_time: str = "A convenir según disponibilidad de equipos y visita técnica."
    warranty_labor_months: int = 6
    default_exclusions: str = (
        "Obras civiles, regatas, resanes y pintura. "
        "Acometida o circuito eléctrico dedicado hasta el tablero, salvo que se cotice expresamente. "
        "Andamios, elevadores o equipos especiales para trabajos en alturas no previstos en la visita. "
        "Tubería, cableado o soportes adicionales a los metros indicados. "
        "Permisos de administración o de propiedad horizontal."
    )
    # Colores de la empresa (logo 2026): naranja fuerte y azul negro profundo.
    brand_orange: str = "#F26A1E"
    brand_blue: str = "#1F5E8C"
    brand_graphite: str = "#0B1D30"
    instance_dir: Path = PROJECT_DIR / "instance"
    log_level: str = "INFO"

settings = Settings()

APP_NAME = settings.app_name
APP_VERSION = settings.app_version
COMPANY_NAME = settings.company_name
COMPANY_NIT = settings.company_nit
COMPANY_ADDRESS = settings.company_address
COMPANY_PHONES = settings.company_phones
COMPANY_EMAIL = settings.company_email
COMPANY_WEBSITE = settings.company_website
COMPANY_TAX_REGIME = settings.company_tax_regime
DEFAULT_PAYMENT_TERMS = settings.default_payment_terms
DEFAULT_DELIVERY_TIME = settings.default_delivery_time
DEFAULT_EXCLUSIONS = settings.default_exclusions
DEFAULT_WARRANTY = (
    "Equipos nuevos: garantía del fabricante según su certificado; si no indica término, "
    "un (1) año desde la entrega (Ley 1480 de 2011, art. 8). "
    f"Mano de obra de instalación o reparación: {settings.warranty_labor_months} meses desde la entrega del trabajo. "
    "La garantía no aplica en los casos del art. 16 de la Ley 1480 de 2011: fuerza mayor o caso fortuito, "
    "hecho de un tercero, uso indebido del bien o no atender las instrucciones de uso y mantenimiento."
)
BRAND_ORANGE = settings.brand_orange
BRAND_BLUE = settings.brand_blue
BRAND_GRAPHITE = settings.brand_graphite
BASE_DIR = CODE_DIR
INSTANCE_DIR = Path(settings.instance_dir)
DATA_DIR = INSTANCE_DIR / "data"
BACKUP_DIR = PROJECT_DIR / "backups"
LOG_DIR = PROJECT_DIR / "logs"
DB_PATH = DATA_DIR / "cotizaire.db"


def _documents_dir():
    """Carpeta Documentos real de Windows (también si está redirigida a OneDrive)."""
    try:
        import ctypes
        from ctypes import wintypes
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:  # CSIDL_PERSONAL
            return Path(buf.value)
    except Exception:
        pass
    return Path.home() / "Documents"


# En el programa (.exe) los PDF quedan en Documentos\Software Cotizaciones, fácil de encontrar.
if os.environ.get("COTIZAIRE_PDF_DIR"):
    QUOTE_DIR = Path(os.environ["COTIZAIRE_PDF_DIR"])
elif FROZEN and "COTIZAIRE_HOME" not in os.environ:
    QUOTE_DIR = _documents_dir() / "Software Cotizaciones"
else:
    QUOTE_DIR = INSTANCE_DIR / "cotizaciones_pdf"
EXPORT_DIR = INSTANCE_DIR / "exportaciones"
for directory in (INSTANCE_DIR, DATA_DIR, BACKUP_DIR, LOG_DIR, QUOTE_DIR, EXPORT_DIR):
    directory.mkdir(parents=True, exist_ok=True)
# Identificador local de esta instalación para no reutilizar accidentalmente
# el servidor/base de datos de otra carpeta Cotizaire en el mismo equipo.
INSTALLATION_ID_PATH = PROJECT_DIR / "instance" / "installation.id"
INSTALLATION_ID_PATH.parent.mkdir(parents=True, exist_ok=True)
if not INSTALLATION_ID_PATH.exists():
    INSTALLATION_ID_PATH.write_text(uuid4().hex, encoding="ascii")
INSTALLATION_ID = INSTALLATION_ID_PATH.read_text(encoding="ascii").strip()
