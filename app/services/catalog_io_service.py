
from io import BytesIO, StringIO
import csv
from openpyxl import load_workbook
from app.repositories import catalog_repository as repo
from app.services.recursos import table_to_excel, table_to_csv

def make_template(kind, file_format="xlsx"):
    columns = repo.SCHEMAS[kind]["columns"]
    if file_format == "csv":
        return table_to_csv(columns, [])
    formats = {"cost": '"$"#,##0.00', "price": '"$"#,##0.00', "stock": "0.######", "min_stock": "0.######"}
    return table_to_excel(columns, [], sheet_title="Plantilla", number_formats=formats)

def export_records(kind, file_format="xlsx"):
    schema = repo.SCHEMAS[kind]
    columns = schema["columns"]
    records = repo.export_records(kind)
    if file_format == "csv":
        return table_to_csv(columns, records)
    formats = {"cost": '"$"#,##0.00', "price": '"$"#,##0.00', "stock": "0.######", "min_stock": "0.######"}
    return table_to_excel(columns, records, sheet_title=kind.capitalize(), number_formats=formats)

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
    missing = [key for key in schema["required"] if key not in headers]
    if missing:
        raise ValueError("Faltan columnas obligatorias: " + ", ".join(missing))
    return repo.import_records(kind, records, mode)


def catalog_kinds():
    return tuple(repo.SCHEMAS.keys())
