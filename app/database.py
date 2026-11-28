import sqlite3
from contextlib import contextmanager
from app.config import DB_PATH

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS clients (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL,
 document TEXT DEFAULT '',
 email TEXT DEFAULT '',
 phone TEXT DEFAULT '',
 address TEXT DEFAULT '',
 client_type TEXT DEFAULT 'Natural',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 code TEXT NOT NULL UNIQUE,
 name TEXT NOT NULL,
 category TEXT DEFAULT 'Producto',
 brand TEXT DEFAULT '',
 model TEXT DEFAULT '',
 reference TEXT DEFAULT '',
 capacity TEXT DEFAULT '',
 unit TEXT NOT NULL DEFAULT 'unidad',
 cost REAL NOT NULL DEFAULT 0,
 price REAL NOT NULL DEFAULT 0,
 stock REAL NOT NULL DEFAULT 0,
 min_stock REAL NOT NULL DEFAULT 0,
 active INTEGER NOT NULL DEFAULT 1,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS services (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 code TEXT NOT NULL UNIQUE,
 name TEXT NOT NULL,
 description TEXT DEFAULT '',
 unit TEXT NOT NULL DEFAULT 'servicio',
 price REAL NOT NULL DEFAULT 0,
 active INTEGER NOT NULL DEFAULT 1,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS quotes (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 number TEXT NOT NULL UNIQUE,
 client_id INTEGER,
 quote_date TEXT NOT NULL,
 valid_until TEXT DEFAULT '',
 status TEXT NOT NULL DEFAULT 'Borrador',
 notes TEXT DEFAULT '',
 payment_terms TEXT DEFAULT '',
 subtotal REAL NOT NULL DEFAULT 0,
 discount REAL NOT NULL DEFAULT 0,
 tax_rate REAL NOT NULL DEFAULT 19,
 tax_amount REAL NOT NULL DEFAULT 0,
 total REAL NOT NULL DEFAULT 0,
 pdf_path TEXT DEFAULT '',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS quote_items (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 quote_id INTEGER NOT NULL,
 item_type TEXT NOT NULL CHECK(item_type IN ('Producto','Servicio','Material')),
 item_id INTEGER,
 code TEXT DEFAULT '',
 description TEXT NOT NULL,
 quantity REAL NOT NULL DEFAULT 1,
 unit TEXT DEFAULT 'unidad',
 unit_price REAL NOT NULL DEFAULT 0,
 discount REAL NOT NULL DEFAULT 0,
 tax_rate REAL NOT NULL DEFAULT 19,
 line_subtotal REAL NOT NULL DEFAULT 0,
 line_tax REAL NOT NULL DEFAULT 0,
 line_total REAL NOT NULL DEFAULT 0,
 FOREIGN KEY(quote_id) REFERENCES quotes(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS stock_movements (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 product_id INTEGER NOT NULL,
 movement_type TEXT NOT NULL,
 quantity REAL NOT NULL,
 detail TEXT DEFAULT '',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(product_id) REFERENCES products(id)
);
"""

@contextmanager
def connection():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

# Columnas agregadas en 1.4.0 (cumplimiento legal). Se aplican también sobre bases existentes.
MIGRATIONS = {
    "clients": [
        ("data_consent", "INTEGER NOT NULL DEFAULT 0"),      # Ley 1581 de 2012: autorización de tratamiento
        ("consent_date", "TEXT DEFAULT ''"),
        ("consent_channel", "TEXT DEFAULT ''"),
    ],
    "quotes": [
        ("delivery_time", "TEXT DEFAULT ''"),
        ("warranty_terms", "TEXT DEFAULT ''"),
        ("exclusions", "TEXT DEFAULT ''"),
        ("tax_mode", "TEXT NOT NULL DEFAULT 'iva'"),          # 'iva' o 'aiu'
        ("aiu_admin_pct", "REAL NOT NULL DEFAULT 0"),
        ("aiu_contingency_pct", "REAL NOT NULL DEFAULT 0"),
        ("aiu_profit_pct", "REAL NOT NULL DEFAULT 0"),
        ("aiu_admin", "REAL NOT NULL DEFAULT 0"),
        ("aiu_contingency", "REAL NOT NULL DEFAULT 0"),
        ("aiu_profit", "REAL NOT NULL DEFAULT 0"),
        ("show_warranty", "INTEGER NOT NULL DEFAULT 1"),     # 2.0: garantía opcional en el PDF
        ("show_exclusions", "INTEGER NOT NULL DEFAULT 1"),   # 2.0: observaciones opcionales en el PDF
        ("pdf_options", "TEXT DEFAULT ''"),                  # 2.1: qué aparece en el PDF (JSON)
    ],
}


def migrate(con):
    for table, columns in MIGRATIONS.items():
        existing = {row[1] for row in con.execute(f"PRAGMA table_info({table})").fetchall()}
        for name, ddl in columns:
            if name not in existing:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def _needs_code_migration(con):
    """2.0: el catálogo usa una sola numeración de 4 dígitos (0001). Detecta códigos antiguos (SER-0001, EQ-0002…)."""
    for table in ("products", "services"):
        for row in con.execute(f"SELECT code FROM {table}").fetchall():
            code = str(row[0])
            if not (code.isdigit() and len(code) >= 4):
                return True
    return False


def renumber_catalog_codes(con):
    """Renumera una sola vez: primero los servicios y luego los productos.
    Las cotizaciones ya emitidas conservan el código con que se enviaron."""
    services = [r[0] for r in con.execute("SELECT id FROM services ORDER BY code, id").fetchall()]
    products = [r[0] for r in con.execute(
        "SELECT id FROM products ORDER BY CASE category WHEN 'Equipos' THEN 1 WHEN 'Repuestos' THEN 2 "
        "WHEN 'Materiales' THEN 3 WHEN 'Consumibles' THEN 4 ELSE 5 END, code, id").fetchall()]
    for table, ids in (("services", services), ("products", products)):
        for row_id in ids:
            con.execute(f"UPDATE {table} SET code=? WHERE id=?", (f"tmp-{table}-{row_id}", row_id))
    number = 0
    for table, ids in (("services", services), ("products", products)):
        for row_id in ids:
            number += 1
            con.execute(f"UPDATE {table} SET code=? WHERE id=?", (f"{number:04d}", row_id))
    con.execute("UPDATE products SET category='Producto'")
    return number


def _migrate_rules_v24(con):
    """2.4: tipos de cliente Natural/Jurídica y unidades fijas. Se aplica una sola vez."""
    if con.execute("SELECT 1 FROM app_settings WHERE key='migracion_2_4'").fetchone():
        return False
    from app import catalog_rules as rules
    for row in con.execute("SELECT id, client_type FROM clients").fetchall():
        con.execute("UPDATE clients SET client_type=? WHERE id=?", (rules.client_type(row[1]), row[0]))
    for row in con.execute("SELECT id, unit FROM products").fetchall():
        con.execute("UPDATE products SET unit=? WHERE id=?", (rules.product_unit(row[1], rules.DEFAULT_PRODUCT_UNITS), row[0]))
    for row in con.execute("SELECT id, unit FROM services").fetchall():
        con.execute("UPDATE services SET unit=? WHERE id=?", (rules.service_unit(row[1], rules.DEFAULT_SERVICE_UNITS), row[0]))
    # La tabla de la cotización ya no muestra la columna Tipo por defecto.
    stored = con.execute("SELECT value FROM app_settings WHERE key='pdf_defaults'").fetchone()
    if stored:
        import json
        try:
            opts = json.loads(stored[0]); opts["col_type"] = False
            con.execute("UPDATE app_settings SET value=? WHERE key='pdf_defaults'", (json.dumps(opts, ensure_ascii=False),))
        except ValueError:
            pass
    con.execute("INSERT INTO app_settings(key, value) VALUES('migracion_2_4', '1')")
    return True


def init_db():
    with connection() as con:
        con.executescript(SCHEMA)
        migrate(con)
        con.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        needs_codes = _needs_code_migration(con)
        needs_rules = not con.execute("SELECT 1 FROM app_settings WHERE key='migracion_2_4'").fetchone()
    if needs_rules:
        import shutil
        from datetime import datetime
        from app.config import BACKUP_DIR
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(DB_PATH, BACKUP_DIR / f"cotizaire_antes_2_4_{datetime.now():%Y%m%d_%H%M%S}.db")
        with connection() as con:
            _migrate_rules_v24(con)
    if needs_codes:
        # Respaldo antes de renumerar el catálogo.
        import shutil
        from datetime import datetime
        from app.config import BACKUP_DIR
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(DB_PATH, BACKUP_DIR / f"cotizaire_antes_codigos_{datetime.now():%Y%m%d_%H%M%S}.db")
        with connection() as con:
            renumber_catalog_codes(con)
