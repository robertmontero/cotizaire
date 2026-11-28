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
    # 2.5: textos de tratamiento de datos (Ley 1581 de 2012), editables en Preferencias
    "data_note": ("Nota de tratamiento de datos en el PDF", lambda: (
        "Sus datos se usan solo para gestionar esta cotización y el servicio, conforme a la Ley 1581 de 2012. "
        f"Consultas o supresión: {config.COMPANY_EMAIL}.")),
    "consent_text": ("Texto de autorización al registrar un cliente", lambda: (
        f"El cliente autorizó a {config.COMPANY_NAME} a tratar sus datos para elaborar cotizaciones, prestar el servicio, "
        "facturar y hacer seguimiento posventa, conforme a la Ley 1581 de 2012. Puede conocer, actualizar, rectificar "
        f"o suprimir sus datos escribiendo a {config.COMPANY_EMAIL}.")),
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


# ---------------------------------------------------------------------------
# 2.5: unidades editables, listas rápidas y textos de tratamiento de datos
# ---------------------------------------------------------------------------
def _get_json(key, default):
    raw = _get(key)
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except ValueError:
        return default


def _set_json(key, value):
    _set(key, json.dumps(value, ensure_ascii=False))


def get_units(kind):
    from app import catalog_rules as rules
    default = rules.DEFAULT_PRODUCT_UNITS if kind == "producto" else rules.DEFAULT_SERVICE_UNITS
    units = _get_json(f"units_{kind}", None)
    return [str(u) for u in units] if isinstance(units, list) and units else list(default)


class UnitInUseError(Exception):
    pass


def save_units(kind, rows):
    """rows: [{"old": nombre anterior o "", "new": nombre nuevo o ""}].
    - old y new distintos: renombrar (también en el catálogo).
    - old con new vacío: quitar (solo si ningún producto/servicio la usa).
    - old vacío: agregar."""
    table = "products" if kind == "producto" else "services"
    current = get_units(kind)
    result, renames, removed = [], {}, []
    seen = set()
    for row in rows or []:
        old = str(row.get("old") or "").strip()[:30]
        new = " ".join(str(row.get("new") or "").split())[:30]
        if old and old not in current:
            old = ""
        if old and not new:
            removed.append(old)
            continue
        if not new or new.lower() in seen:
            continue
        seen.add(new.lower())
        result.append(new)
        if old and old != new:
            renames[old] = new
    for old in current:  # filas que desaparecieron del formulario cuentan como quitadas
        if old not in renames and old not in result and old not in removed:
            removed.append(old)
    if not result:
        raise UnitInUseError("Debe quedar al menos una unidad.")
    with connection() as con:
        in_use = []
        for unit in removed:
            n = con.execute(f"SELECT COUNT(*) FROM {table} WHERE unit=? AND active=1", (unit,)).fetchone()[0]
            if n:
                in_use.append(f"«{unit}» ({n})")
        if in_use:
            raise UnitInUseError("No se puede quitar " + ", ".join(in_use) +
                                 ": la usan registros del catálogo. Cámbiales la unidad primero o renómbrala.")
        for old, new in renames.items():
            con.execute(f"UPDATE {table} SET unit=? WHERE unit=?", (new, old))
        _ensure(con)
        con.execute("INSERT INTO app_settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (f"units_{kind}", json.dumps(result, ensure_ascii=False)))
    return result, renames


def unit_usage(kind):
    table = "products" if kind == "producto" else "services"
    with connection() as con:
        return {r[0]: r[1] for r in con.execute(f"SELECT unit, COUNT(*) FROM {table} WHERE active=1 GROUP BY unit").fetchall()}


QUICK_FIELDS = [
    ("payment_terms", "Forma de pago"),
    ("delivery_time", "Tiempo de entrega o ejecución"),
    ("notes", "Alcance técnico"),
    ("warranty_terms", "Garantía"),
    ("exclusions", "Observaciones"),
]
QUICK_DEFAULTS = {
    "payment_terms": ["50% de anticipo para iniciar; saldo contra entrega a satisfacción.",
                      "100% contra entrega.", "Crédito a 30 días con orden de compra.",
                      "Transferencia o consignación a la cuenta de la empresa."],
    "delivery_time": ["A convenir según disponibilidad de equipos y visita técnica.",
                      "1 día hábil después del anticipo.", "3 a 5 días hábiles después del anticipo.",
                      "Según disponibilidad del proveedor."],
    "notes": ["Incluye hasta 3 metros de tubería de cobre, aislamiento y cableado.",
              "Incluye soportes, drenaje y puesta en marcha.", "Incluye lavado de filtros, serpentines y bandeja."],
    "warranty_terms": [],
    "exclusions": ["Obras civiles, regatas, resanes y pintura.",
                   "Acometida o circuito eléctrico dedicado hasta el tablero.",
                   "Andamios, elevadores o equipos especiales para trabajos en alturas.",
                   "Permisos de administración o de propiedad horizontal."],
}


def get_quick_lists():
    stored = _get_json("quick_lists", {})
    out = {}
    for key, _ in QUICK_FIELDS:
        items = stored.get(key) if isinstance(stored, dict) and key in stored else QUICK_DEFAULTS.get(key, [])
        out[key] = [str(x) for x in items if str(x).strip()][:40]
    return out


def save_quick_lists(data):
    if isinstance(data, str):
        try:
            data = json.loads(data) if data.strip() else {}
        except ValueError:
            data = {}
    clean = {}
    for key, _ in QUICK_FIELDS:
        seen, items = set(), []
        for x in (data.get(key) or []) if isinstance(data, dict) else []:
            t = str(x).strip()[:1000]
            if t and t not in seen:
                seen.add(t); items.append(t)
        clean[key] = items[:40]
    _set_json("quick_lists", clean)
    return clean


def add_quick_item(field, text):
    lists = get_quick_lists()
    if field not in lists:
        raise KeyError(field)
    t = str(text or "").strip()[:1000]
    if t and t not in lists[field]:
        lists[field].append(t)
        save_quick_lists(lists)
    return lists[field]


# 2.6: tarifas rápidas de impuesto (nombre + porcentaje), editables en Preferencias
TAX_PRESET_DEFAULTS = [
    {"name": "IVA general", "rate": 19.0},
    {"name": "IVA reducido", "rate": 5.0},
    {"name": "Exento", "rate": 0.0},
    {"name": "Excluido", "rate": 0.0},
]


def _clean_presets(items):
    out, seen = [], set()
    for it in items or []:
        if not isinstance(it, dict):
            continue
        name = " ".join(str(it.get("name") or "").split())[:60]
        try:
            rate = round(min(100.0, max(0.0, float(str(it.get("rate", 0)).replace(",", ".") or 0))), 2)
        except ValueError:
            continue
        if name and name.lower() not in seen:
            seen.add(name.lower()); out.append({"name": name, "rate": rate})
    return out[:20]


def get_tax_presets():
    stored = _get_json("tax_presets", None)
    items = _clean_presets(stored) if isinstance(stored, list) else []
    return items or [dict(x) for x in TAX_PRESET_DEFAULTS]


def save_tax_presets(data):
    if isinstance(data, str):
        try:
            data = json.loads(data) if data.strip() else []
        except ValueError:
            data = []
    items = _clean_presets(data if isinstance(data, list) else [])
    _set_json("tax_presets", items)
    return items or [dict(x) for x in TAX_PRESET_DEFAULTS]


def add_tax_preset(name, rate):
    items = get_tax_presets()
    items = [x for x in items if x["name"].lower() != str(name).strip().lower()] + [{"name": name, "rate": rate}]
    return save_tax_presets(items)
