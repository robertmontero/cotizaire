from app.database import connection
from app import catalog_rules as rules

SCHEMAS = {
    "clientes": {
        "columns": ["name", "client_type", "document", "phone", "email", "address", "data_consent", "consent_date", "consent_channel"],
        "required": ["name"],
        "table": "clients",
    },
    "productos": {
        "columns": ["code", "name", "brand", "model", "reference", "capacity", "unit", "cost", "price", "stock", "min_stock"],
        "required": ["name"],
        "table": "products",
    },
    "servicios": {
        "columns": ["code", "name", "description", "unit", "price"],
        "required": ["name"],
        "table": "services",
    },
}

CODE_WIDTH = 4
CODE_TABLES = ("products", "services")


def _next_code_in_connection(con, *_ignored):
    """Siguiente código del catálogo: una sola numeración de 4 dígitos para productos y servicios."""
    numbers = []
    for table in CODE_TABLES:
        for row in con.execute(f"SELECT code FROM {table}").fetchall():
            code = str(row[0])
            if code.isdigit():
                numbers.append(int(code))
    return f"{max(numbers, default=0) + 1:0{CODE_WIDTH}d}"


def next_code(*_ignored) -> str:
    with connection() as con:
        return _next_code_in_connection(con)


def normalize_code(code) -> str:
    """'1' -> '0001'. Vacío se devuelve vacío para asignar el consecutivo."""
    code = str(code or "").strip()
    if not code:
        return ""
    if not code.isdigit():
        raise ValueError(f"El código «{code}» debe tener solo números, por ejemplo 0001.")
    return f"{int(code):0{CODE_WIDTH}d}"


def code_owner(con, code, table_to_skip=None):
    """Indica en qué tabla ya existe el código (los códigos no se repiten entre productos y servicios)."""
    for table in CODE_TABLES:
        if table == table_to_skip:
            continue
        if con.execute(f"SELECT 1 FROM {table} WHERE code=?", (code,)).fetchone():
            return table
    return None


def list_clients():
    with connection() as con:
        return [dict(r) for r in con.execute("SELECT * FROM clients ORDER BY name").fetchall()]

def create_client(data):
    with connection() as con:
        cur = con.execute(
            """INSERT INTO clients(name,document,email,phone,address,client_type,data_consent,consent_date,consent_channel)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (data["name"], data.get("document",""), data.get("email",""), data.get("phone",""),
             data.get("address",""), rules.client_type(data.get("client_type")),
             1 if data.get("data_consent") else 0, data.get("consent_date",""), data.get("consent_channel","")))
        return cur.lastrowid

def list_products():
    with connection() as con:
        return [dict(r) for r in con.execute("SELECT * FROM products WHERE active=1 ORDER BY name").fetchall()]

def create_product(data):
    with connection() as con:
        cur = con.execute("""INSERT INTO products
            (code,name,category,brand,model,reference,capacity,unit,cost,price,stock,min_stock)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (data["code"],data["name"],data.get("category","Producto"),data.get("brand",""),data.get("model",""),
             data.get("reference",""),data.get("capacity",""),data.get("unit","unidad"),data.get("cost",0),
             data.get("price",0),data.get("stock",0),data.get("min_stock",0)))
        return cur.lastrowid

def list_services():
    with connection() as con:
        return [dict(r) for r in con.execute("SELECT * FROM services WHERE active=1 ORDER BY name").fetchall()]

def create_service(data):
    with connection() as con:
        cur = con.execute("INSERT INTO services(code,name,description,unit,price) VALUES(?,?,?,?,?)",
            (data["code"],data["name"],data.get("description",""),data.get("unit","servicio"),data.get("price",0)))
        return cur.lastrowid

def get_client(client_id):
    with connection() as con:
        row = con.execute("SELECT * FROM clients WHERE id=?", (int(client_id),)).fetchone()
        return dict(row) if row else None

def update_client(client_id, data):
    with connection() as con:
        con.execute("""UPDATE clients SET name=?,document=?,email=?,phone=?,address=?,client_type=?,
            data_consent=?,consent_date=?,consent_channel=? WHERE id=?""",
            (data["name"], data.get("document",""), data.get("email",""), data.get("phone",""), data.get("address",""),
             rules.client_type(data.get("client_type")), 1 if data.get("data_consent") else 0,
             data.get("consent_date",""), data.get("consent_channel",""), int(client_id)))

def get_product(product_id):
    with connection() as con:
        row = con.execute("SELECT * FROM products WHERE id=? AND active=1", (int(product_id),)).fetchone()
        return dict(row) if row else None

def update_product(product_id, data):
    with connection() as con:
        con.execute("""UPDATE products SET code=?,name=?,brand=?,model=?,reference=?,capacity=?,unit=?,
            cost=?,price=?,stock=?,min_stock=? WHERE id=?""",
            (data["code"], data["name"], data.get("brand",""), data.get("model",""), data.get("reference",""),
             data.get("capacity",""), data.get("unit","unidad"), data.get("cost",0), data.get("price",0),
             data.get("stock",0), data.get("min_stock",0), int(product_id)))

def get_service(service_id):
    with connection() as con:
        row = con.execute("SELECT * FROM services WHERE id=? AND active=1", (int(service_id),)).fetchone()
        return dict(row) if row else None

def update_service(service_id, data):
    with connection() as con:
        con.execute("UPDATE services SET code=?,name=?,description=?,unit=?,price=? WHERE id=?",
            (data["code"], data["name"], data.get("description",""), data.get("unit","servicio"),
             data.get("price",0), int(service_id)))

def deactivate(table, row_id):
    """Quita del catálogo sin borrar: las cotizaciones ya hechas conservan su información."""
    assert table in ("products", "services")
    with connection() as con:
        con.execute(f"UPDATE {table} SET active=0 WHERE id=?", (int(row_id),))

def code_in_use(con, code, table, row_id):
    """¿Otro producto o servicio (distinto de este) ya usa el código?"""
    same = con.execute(f"SELECT id FROM {table} WHERE code=? AND id<>?", (code, int(row_id))).fetchone()
    if same:
        return table
    return code_owner(con, code, table)

def export_records(kind):
    schema = SCHEMAS[kind]
    with connection() as con:
        rows = con.execute(
            "SELECT " + ",".join(schema["columns"]) + " FROM " + schema["table"] + " ORDER BY 1"
        ).fetchall()
        return [dict(zip(schema["columns"], tuple(row))) for row in rows]

def parse_amount(raw):
    """Acepta 1350000, 1350000.5, 1.350.000, $ 1.350.000, 1.350.000,50 y 1,350,000."""
    text = str(raw or "").replace("$", "").replace("COP", "").replace(" ", "").replace("\u00a0", "").strip()
    if not text:
        return 0.0
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif text.count(".") > 1 or (text.count(".") == 1 and len(text.split(".")[1]) == 3 and len(text.split(".")[0]) <= 3 and text.split(".")[0].isdigit() and len(text) > 4):
        text = text.replace(".", "")
    elif text.count(",") > 1 or (text.count(",") == 1 and len(text.split(",")[1]) == 3):
        text = text.replace(",", "")
    else:
        text = text.replace(",", ".")
    return float(text)


def import_records(kind, records, mode="actualizar"):
    schema = SCHEMAS[kind]
    inserted = updated = skipped = 0
    errors = []
    with connection() as con:
        for line_number, d in enumerate(records, start=2):
            d = {c: ("" if d.get(c) is None else str(d.get(c)).strip()) for c in schema["columns"]}
            if not any(d.values()):
                continue
            if any(not d.get(c) for c in schema["required"]):
                skipped += 1
                errors.append(f"Fila {line_number}: faltan campos obligatorios.")
                continue
            try:
                if kind in ("productos", "servicios"):
                    d["code"] = normalize_code(d.get("code"))
                    if not d["code"]:
                        d["code"] = _next_code_in_connection(con)
                    other = code_owner(con, d["code"], schema["table"])
                    if other:
                        skipped += 1
                        errors.append(f"Fila {line_number}: el código {d['code']} ya está usado en "
                                      f"{'productos' if other == 'products' else 'servicios'}.")
                        continue

                if kind == "clientes":
                    doc = d.get("document", "")
                    found = con.execute("SELECT id FROM clients WHERE document=? AND document<>''", (doc,)).fetchone() if doc else None
                    consent = 1 if d.get("data_consent", "").strip().lower() in ("1", "si", "sí", "s", "true", "x", "yes") else 0
                    vals = (d["name"], rules.client_type(d.get("client_type")), doc, d.get("phone",""), d.get("email",""), d.get("address",""),
                            consent, d.get("consent_date","") if consent else "", d.get("consent_channel","") if consent else "")
                    if found and mode == "actualizar":
                        con.execute("""UPDATE clients SET name=?,client_type=?,document=?,phone=?,email=?,address=?,
                            data_consent=?,consent_date=?,consent_channel=? WHERE id=?""", (*vals, found["id"]))
                        updated += 1
                    elif found:
                        skipped += 1
                    else:
                        con.execute("""INSERT INTO clients(name,client_type,document,phone,email,address,data_consent,consent_date,consent_channel)
                            VALUES(?,?,?,?,?,?,?,?,?)""", vals)
                        inserted += 1
                elif kind == "productos":
                    nums = {}
                    for key in ("cost","price","stock","min_stock"):
                        raw = d.get(key, "")
                        try:
                            nums[key] = parse_amount(raw)
                        except ValueError:
                            raise ValueError(f"'{key}' no es numérico.")
                        if nums[key] < 0:
                            raise ValueError(f"'{key}' no puede ser negativo.")
                    vals = (d["code"],d["name"],d.get("category") or "Producto",d.get("brand",""),d.get("model",""),
                            d.get("reference",""),d.get("capacity",""),rules.product_unit(d.get("unit")),
                            nums["cost"],nums["price"],nums["stock"],nums["min_stock"])
                    found = con.execute("SELECT id FROM products WHERE code=?", (d["code"],)).fetchone()
                    if found and mode == "actualizar":
                        con.execute("""UPDATE products SET name=?,category=?,brand=?,model=?,reference=?,capacity=?,unit=?,cost=?,price=?,stock=?,min_stock=?,active=1 WHERE id=?""", (*vals[1:], found["id"]))
                        updated += 1
                    elif found:
                        skipped += 1
                    else:
                        con.execute("""INSERT INTO products(code,name,category,brand,model,reference,capacity,unit,cost,price,stock,min_stock) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", vals)
                        inserted += 1
                else:
                    try:
                        price = parse_amount(d.get("price"))
                    except ValueError:
                        raise ValueError("'price' no es numérico.")
                    if price < 0:
                        raise ValueError("'price' no puede ser negativo.")
                    vals = (d["code"],d["name"],d.get("description",""),rules.service_unit(d.get("unit")),price)
                    found = con.execute("SELECT id FROM services WHERE code=?", (d["code"],)).fetchone()
                    if found and mode == "actualizar":
                        con.execute("UPDATE services SET name=?,description=?,unit=?,price=?,active=1 WHERE id=?", (*vals[1:], found["id"]))
                        updated += 1
                    elif found:
                        skipped += 1
                    else:
                        con.execute("INSERT INTO services(code,name,description,unit,price) VALUES(?,?,?,?,?)", vals)
                        inserted += 1
            except Exception as exc:
                skipped += 1
                errors.append(f"Fila {line_number}: {exc}")
    return {"insertados": inserted, "actualizados": updated, "omitidos": skipped, "errores": errors}
