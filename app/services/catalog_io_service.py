
from io import BytesIO, StringIO
import csv
from openpyxl import load_workbook
from app.repositories import catalog_repository as repo
from app.services.recursos import table_to_excel, table_to_csv
import unicodedata
import re

# 2.1: encabezados en español para plantillas y exportaciones. La importación acepta
# estos nombres, los nombres internos en inglés y algunos sinónimos comunes.
LABELS = {
    "clientes": {"name": "Nombre", "client_type": "Tipo de cliente", "document": "Documento (cédula o NIT)",
                 "phone": "Teléfono", "email": "Correo", "address": "Dirección",
                 "data_consent": "Autoriza datos (SI/NO)", "consent_date": "Fecha de autorización",
                 "consent_channel": "Medio de autorización"},
    "productos": {"code": "Código", "name": "Nombre", "brand": "Marca", "model": "Modelo", "reference": "Referencia",
                  "capacity": "Capacidad", "unit": "Unidad", "cost": "Costo", "price": "Precio de venta",
                  "stock": "Existencias", "min_stock": "Existencia mínima"},
    "servicios": {"code": "Código", "name": "Nombre", "description": "Descripción", "unit": "Unidad", "price": "Precio"},
}
SYNONYMS = {
    "codigo": "code", "cod": "code", "nombre": "name", "descripcion": "description", "detalle": "description",
    "unidad de medida": "unit", "unidad de cobro": "unit", "precio": "price", "valor": "price", "tarifa": "price",
    "precio unitario": "price", "valor unitario": "price", "precio de venta": "price", "costo": "cost",
    "costo unitario": "cost", "existencias": "stock", "stock": "stock", "cantidad": "stock", "inventario": "stock",
    "existencia minima": "min_stock", "stock minimo": "min_stock", "minimo": "min_stock",
    "documento": "document", "cedula": "document", "nit": "document", "cedula o nit": "document",
    "identificacion": "document", "telefono": "phone", "celular": "phone", "whatsapp": "phone",
    "correo": "email", "correo electronico": "email", "email": "email", "direccion": "address",
    "tipo": "client_type", "tipo de cliente": "client_type", "autoriza datos": "data_consent",
    "autorizacion": "data_consent", "fecha de autorizacion": "consent_date", "medio de autorizacion": "consent_channel",
    "marca": "brand", "modelo": "model", "referencia": "reference", "capacidad": "capacity", "btu": "capacity",
}


def _norm(text):
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"\(.*?\)", " ", text)
    return " ".join(re.sub(r"[^a-z0-9_ ]+", " ", text).split())


def header_key(header, kind=None):
    """Convierte un encabezado ('Precio de venta', 'precio', 'price') en la clave interna."""
    n = _norm(header)
    if not n:
        return ""
    for k in (LABELS.get(kind) or {}):
        if n == k or n == _norm(LABELS[kind][k]):
            return k
    for labels in LABELS.values():
        for k, label in labels.items():
            if n == k or n == _norm(label):
                return k
    return SYNONYMS.get(n, n)


def _labels(kind):
    return [LABELS[kind].get(c, c) for c in repo.SCHEMAS[kind]["columns"]]

def make_template(kind, file_format="xlsx"):
    if file_format == "csv":
        return table_to_csv(_labels(kind), [])
    return table_to_excel(_labels(kind), [], sheet_title="Plantilla", number_formats=_formats(kind))

def export_records(kind, file_format="xlsx"):
    schema = repo.SCHEMAS[kind]
    columns = schema["columns"]
    records = repo.export_records(kind)
    labels = _labels(kind)
    rows = [{LABELS[kind].get(c, c): r.get(c, "") for c in columns} for r in records]
    if file_format == "csv":
        return table_to_csv(labels, rows)
    return table_to_excel(labels, rows, sheet_title=kind.capitalize(), number_formats=_formats(kind))


def _formats(kind):
    base = {"cost": '"$"#,##0', "price": '"$"#,##0', "stock": "0.##", "min_stock": "0.##"}
    return {LABELS[kind].get(k, k): v for k, v in base.items()}

def read_uploaded_file(filename, raw):
    if filename.lower().endswith(".xlsx"):
        wb = load_workbook(BytesIO(raw), read_only=True, data_only=True)
        ws = wb.active
        rows = ws.iter_rows(values_only=True)
        headers = next(rows, None)
        if not headers:
            return [], []
        names = [str(v).strip().lower() if v is not None else "" for v in headers]
        records = []
        for values in rows:
            records.append({names[i]: values[i] if i < len(values) else None for i in range(len(names)) if names[i]})
        return names, records
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = raw.decode("latin-1")
    reader = csv.DictReader(StringIO(content))
    if not reader.fieldnames:
        return [], []
    records = []
    for row in reader:
        records.append({str(k).strip().lower(): v for k, v in row.items() if k})
    headers = [str(h).strip().lower() for h in reader.fieldnames if h]
    return headers, records

def import_records(kind, headers, records, mode="actualizar"):
    schema = repo.SCHEMAS[kind]
    mapping = {h: header_key(h, kind) for h in headers}
    headers = list(mapping.values())
    def cell(v):
        # Números de Excel: se escriben sin ambigüedad (1.125 no debe leerse como 1125).
        if isinstance(v, float):
            return f"{v:.6f}"
        return v
    records = [{mapping.get(k, header_key(k, kind)): cell(v) for k, v in r.items()} for r in records]
    missing = [key for key in schema["required"] if key not in headers]
    if missing:
        raise ValueError("Faltan columnas obligatorias: " + ", ".join(missing))
    return repo.import_records(kind, records, mode)


def catalog_kinds():
    return tuple(repo.SCHEMAS.keys())
