"""Reglas del catálogo (2.4): tipos de cliente y unidades de medida permitidas."""
import unicodedata

CLIENT_TYPES = ["Natural", "Jurídica"]
PRODUCT_UNITS = ["unidad", "metro", "rollo", "kg", "litros"]
SERVICE_UNITS = ["tiempo", "día", "hora"]


def _n(text):
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return " ".join(text.lower().replace(".", " ").split())


def client_type(value):
    """'Persona natural', 'natural', vacío -> Natural. Empresa, Hotel, NIT, jurídica… -> Jurídica."""
    v = _n(value)
    if not v or "natural" in v or v in ("pn", "persona", "cc", "cedula"):
        return "Natural"
    return "Jurídica"


def product_unit(value):
    v = _n(value)
    if v in ("metro", "metros", "m", "mt", "mts", "ml", "metro lineal"):
        return "metro"
    if v in ("rollo", "rollos"):
        return "rollo"
    if v in ("kg", "kgs", "kilo", "kilos", "kilogramo", "kilogramos", "libra", "libras", "lb", "gramo", "gramos", "g"):
        return "kg"
    if v in ("litro", "litros", "lt", "lts", "l", "galon", "galones", "gl", "cc", "mililitro", "ml liquido"):
        return "litros"
    return "unidad"


def service_unit(value):
    v = _n(value)
    if v in ("hora", "horas", "h", "hr", "hrs"):
        return "hora"
    if v in ("dia", "dias", "jornada", "jornadas", "d"):
        return "día"
    return "tiempo"


def unit_for(item_type, value):
    return service_unit(value) if item_type == "Servicio" else product_unit(value)
