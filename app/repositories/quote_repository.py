from app.database import connection

def next_number(year):
    prefix = f"COT-{year}-"
    with connection() as con:
        rows = con.execute("SELECT number FROM quotes WHERE number LIKE ?", (prefix + "%",)).fetchall()
    numbers = []
    for row in rows:
        try:
            numbers.append(int(str(row["number"]).rsplit("-", 1)[-1]))
        except (ValueError, IndexError):
            continue
    return f"{prefix}{max(numbers, default=0) + 1:04d}"

def list_quotes():
    with connection() as con:
        return [dict(r) for r in con.execute("""SELECT q.*,COALESCE(c.name,'Cliente no especificado') client_name
            FROM quotes q LEFT JOIN clients c ON c.id=q.client_id ORDER BY q.id DESC""").fetchall()]

def get_quote_record(quote_id):
    with connection() as con:
        quote = con.execute("""SELECT q.*, c.name AS client_name, c.document AS client_document,
            c.email AS client_email, c.phone AS client_phone, c.address AS client_address,
            c.client_type AS client_type, c.data_consent AS client_data_consent
            FROM quotes q LEFT JOIN clients c ON c.id=q.client_id WHERE q.id=?""", (quote_id,)).fetchone()
        if not quote:
            return None, []
        items = con.execute("SELECT * FROM quote_items WHERE quote_id=? ORDER BY id", (quote_id,)).fetchall()
        return dict(quote), [dict(x) for x in items]

QUOTE_FIELDS = ["client_id", "quote_date", "valid_until", "notes", "payment_terms", "delivery_time",
    "warranty_terms", "exclusions", "subtotal", "discount", "tax_rate", "tax_amount", "total", "tax_mode",
    "aiu_admin_pct", "aiu_contingency_pct", "aiu_profit_pct", "aiu_admin", "aiu_contingency", "aiu_profit",
    "show_warranty", "show_exclusions", "pdf_options"]


def insert_quote(data, items):
    fields = ["number", "status", *QUOTE_FIELDS]
    with connection() as con:
        cur = con.execute(
            f"INSERT INTO quotes ({','.join(fields)}) VALUES ({','.join('?' * len(fields))})",
            tuple(data.get(f) for f in fields))
        quote_id = cur.lastrowid
        insert_quote_items(con, quote_id, items)
    return quote_id

def insert_quote_items(con, quote_id, items):
    for item in items:
        con.execute("""INSERT INTO quote_items
            (quote_id,item_type,item_id,code,description,quantity,unit,unit_price,discount,tax_rate,line_subtotal,line_tax,line_total)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (quote_id,item["item_type"],item.get("item_id"),item.get("code",""),item["description"],
             item["quantity"],item.get("unit","unidad"),item["unit_price"],item.get("discount",0),
             item.get("tax_rate",0),item["line_subtotal"],item["line_tax"],item["line_total"]))

def update_quote_record(quote_id, data, items):
    with connection() as con:
        con.execute(f"UPDATE quotes SET {','.join(f + '=?' for f in QUOTE_FIELDS)} WHERE id=?",
                    (*(data.get(f) for f in QUOTE_FIELDS), quote_id))
        con.execute("DELETE FROM quote_items WHERE quote_id=?", (quote_id,))
        insert_quote_items(con, quote_id, items)

def update_quote_status(quote_id, status):
    with connection() as con:
        con.execute("UPDATE quotes SET status=? WHERE id=?", (status, quote_id))

def count_dashboard():
    with connection() as con:
        return {
            "clients": con.execute("SELECT COUNT(*) FROM clients").fetchone()[0],
            "products": con.execute("SELECT COUNT(*) FROM products WHERE active=1").fetchone()[0],
            "services": con.execute("SELECT COUNT(*) FROM services WHERE active=1").fetchone()[0],
            "quotes": con.execute("SELECT COUNT(*) FROM quotes").fetchone()[0],
            "low_stock": con.execute("SELECT COUNT(*) FROM products WHERE active=1 AND stock <= min_stock").fetchone()[0],
        }

def recent_quotes(limit=8):
    with connection() as con:
        return [dict(r) for r in con.execute("""SELECT q.id,q.number,q.quote_date,q.status,q.total,
            COALESCE(c.name,'Cliente no especificado') client_name FROM quotes q
            LEFT JOIN clients c ON c.id=q.client_id ORDER BY q.id DESC LIMIT ?""", (int(limit),)).fetchall()]


def set_pdf_path(quote_id, path):
    with connection() as con:
        con.execute("UPDATE quotes SET pdf_path=? WHERE id=?", (str(path), quote_id))


def delete_quote_record(quote_id):
    """Delete one quote; quote items are removed through ON DELETE CASCADE."""
    with connection() as con:
        row = con.execute("SELECT id FROM quotes WHERE id=?", (int(quote_id),)).fetchone()
        if not row:
            return False
        con.execute("DELETE FROM quotes WHERE id=?", (int(quote_id),))
        return True
