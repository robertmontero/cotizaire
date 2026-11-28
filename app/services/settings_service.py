"""Preferencias de la cotización: qué aparece en el PDF y textos predeterminados.

- Cada cotización guarda sus propias opciones (columna quotes.pdf_options, JSON), así un PDF
  ya enviado no cambia aunque luego se cambien las preferencias.
- Las preferencias (tabla app_settings) definen con qué opciones y textos empieza una cotización nueva.
"""
import json

from app import config
from app.database import connection

# Grupos y casillas del panel "¿Qué aparece en el PDF?" (clave, texto, valor inicial)
PDF_OPTION_GROUPS = [
    ("Encabezado", [
        ("show_logo", "Logo de la empresa", True),
        ("show_company", "Datos de la empresa (NIT, dirección, teléfonos, correo)", True),
    ]),
    ("Datos del cliente", [
        ("show_client_document", "Identificación (cédula o NIT)", True),
        ("show_client_phone", "Teléfono", True),
        ("show_client_email", "Correo", True),
        ("show_client_address", "Dirección", True),
    ]),
    ("Tabla de conceptos", [
        ("col_item", "Columna Ítem (1, 2, 3…)", True),
        ("col_type", "Columna Tipo (Producto / Servicio)", False),
        ("col_code", "Columna Código", True),
        ("col_tax", "Columna IVA % (aparece solo si algún concepto lleva IVA)", True),
    ]),
    ("Condiciones", [
        ("show_payment", "Forma de pago", True),
        ("show_delivery", "Tiempo de entrega o ejecución", True),
        ("show_validity", "Validez de la oferta", True),
    ]),
    ("Totales", [
        ("show_breakdown", "Detalle de Subtotal, Descuento e IVA (si se quita, solo aparece el TOTAL)", True),
    ]),
    ("Final del documento", [
        ("show_signature", "Espacio para firma de aceptación del cliente", False),
        ("show_data_note", "Nota de tratamiento de datos personales", True),
    ]),
]
BASE_OPTIONS = {key: default for _, opts in PDF_OPTION_GROUPS for key, _, default in opts}
BASE_OPTIONS["extra_sections"] = []
# Tamaño de letra del cuerpo (todo lo que va después de los datos de la empresa).
FONT_SIZES = [("normal", "Normal", 1.0), ("grande", "Grande", 1.15), ("muy_grande", "Muy grande", 1.3)]
FONT_SCALE = {key: scale for key, _, scale in FONT_SIZES}
BASE_OPTIONS["font_size"] = "normal"

TEXT_DEFAULTS = {
    "payment_terms": ("Forma de pago", lambda: config.DEFAULT_PAYMENT_TERMS),
    "delivery_time": ("Tiempo de entrega o ejecución", lambda: config.DEFAULT_DELIVERY_TIME),
    "warranty_terms": ("Garantía", lambda: config.DEFAULT_WARRANTY),
    "exclusions": ("Observaciones", lambda: config.DEFAULT_EXCLUSIONS),
}
FLAG_DEFAULTS = {"show_warranty": True, "show_exclusions": True, "valid_days": 30}


def _ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")


def _get(key):
    with connection() as con:
        _ensure(con)
        row = con.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
    return None if row is None else row[0]


def _set(key, value):
    with connection() as con:
        _ensure(con)
        con.execute("INSERT INTO app_settings(key, value) VALUES(?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def clean_sections(sections):
    """Secciones adicionales: lista de {title, text}; se descartan las vacías."""
    out = []
    for sec in sections or []:
        if not isinstance(sec, dict):
            continue
        title = str(sec.get("title") or "").strip()[:120]
        text = str(sec.get("text") or "").strip()[:4000]
        if title or text:
            out.append({"title": title, "text": text})
    return out[:12]


def normalize_options(raw):
    """Acepta dict o JSON; completa con los valores base. Cotizaciones antiguas -> base."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw) if raw.strip() else {}
        except ValueError:
            raw = {}
    raw = raw if isinstance(raw, dict) else {}
    opts = dict(BASE_OPTIONS)
    for key, default in BASE_OPTIONS.items():
        if key == "extra_sections":
            opts[key] = clean_sections(raw.get(key))
        elif key == "font_size":
            opts[key] = raw.get(key) if raw.get(key) in FONT_SCALE else "normal"
        elif key in raw:
            opts[key] = bool(raw[key])
    return opts


def pdf_defaults():
    return normalize_options(_get("pdf_defaults") or "")


def save_pdf_defaults(options):
    _set("pdf_defaults", json.dumps(normalize_options(options), ensure_ascii=False))


def text_defaults():
    values = {}
    for key, (_, fallback) in TEXT_DEFAULTS.items():
        stored = _get(f"text_{key}")
        values[key] = stored if stored is not None else fallback()
    for key, default in FLAG_DEFAULTS.items():
        stored = _get(f"flag_{key}")
        if stored is None:
            values[key] = default
        elif key == "valid_days":
            values[key] = max(1, min(365, int(stored)))
        else:
            values[key] = stored == "1"
    return values


def save_text_defaults(values):
    for key in TEXT_DEFAULTS:
        if key in values:
            _set(f"text_{key}", str(values[key] or "").strip())
    for key in FLAG_DEFAULTS:
        if key in values:
            v = values[key]
            _set(f"flag_{key}", str(max(1, min(365, int(v)))) if key == "valid_days" else ("1" if v else "0"))
