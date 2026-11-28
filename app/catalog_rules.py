"""Reglas del catálogo: tipos de cliente y unidades de medida.

Desde 2.5 las listas de unidades se pueden editar (Productos e inventario / Servicios) y se guardan
en app_settings. Aquí están los valores iniciales y la conversión de palabras parecidas.
"""
import unicodedata

CLIENT_TYPES = ["Natural", "Jurídica"]
DEFAULT_PRODUCT_UNITS = ["unidad", "metro", "rollo", "kg", "litros"]
DEFAULT_SERVICE_UNITS = ["tiempo", "día", "hora"]
# Compatibilidad: algunos módulos importan estos nombres.
PRODUCT_UNITS = DEFAULT_PRODUCT_UNITS
SERVICE_UNITS = DEFAULT_SERVICE_UNITS

_PRODUCT_SYNONYMS = {
    "metro": ("metro", "metros", "m", "mt", "mts", "ml", "metro lineal"),
    "rollo": ("rollo", "rollos"),
    "kg": ("kg", "kgs", "kilo", "kilos", "kilogramo", "kilogramos", "libra", "libras", "lb", "gramo", "gramos", "g"),
    "litros": ("litro", "litros", "lt", "lts", "l", "galon", "galones", "gl"),
    "unidad": ("unidad", "unidades", "und", "un", "u", "pieza", "piezas"),
}
_SERVICE_SYNONYMS = {
    "hora": ("hora", "horas", "h", "hr", "hrs"),
    "día": ("dia", "dias", "jornada", "jornadas", "d"),
    "tiempo": ("tiempo",),
}


def _n(text):
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return " ".join(text.lower().replace(".", " ").split())


def client_type(value):
    """'Persona natural', 'natural', vacío -> Natural. Empresa, Hotel, NIT, jurídica… -> Jurídica."""
    v = _n(value)
    if not v or "natural" in v or v in ("pn", "persona", "cc", "cedula"):
        return "Natural"
    return "Jurídica"


def _allowed(kind):
    try:
        from app.services.settings_service import get_units
        units = get_units(kind)
        if units:
            return units
    except Exception:
        pass
    return list(DEFAULT_PRODUCT_UNITS if kind == "producto" else DEFAULT_SERVICE_UNITS)


def _match(value, allowed, synonyms):
    v = _n(value)
    for unit in allowed:                       # 1) la unidad tal cual está en la lista
        if _n(unit) == v:
            return unit
    for canonical, words in synonyms.items():  # 2) una palabra parecida a una unidad de la lista
        if v in words:
            for unit in allowed:
                if _n(unit) == _n(canonical):
                    return unit
    return allowed[0]                          # 3) la primera de la lista


def product_unit(value, allowed=None):
    return _match(value, allowed or _allowed("producto"), _PRODUCT_SYNONYMS)


def service_unit(value, allowed=None):
    return _match(value, allowed or _allowed("servicio"), _SERVICE_SYNONYMS)


def unit_for(item_type, value):
    return service_unit(value) if item_type == "Servicio" else product_unit(value)
