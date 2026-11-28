from datetime import date, timedelta
import json
from app.repositories import quote_repository as repo
from app.services.settings_service import normalize_options

TAX_MODES = {"iva", "aiu", "exento"}   # 2.6: exento = sin IVA en ningún concepto


def _r(value):
    return round(float(value), 2)


def calculate_item(quantity, unit_price, discount_pct, tax_rate):
    gross = max(0, float(quantity)) * max(0, float(unit_price))
    discount = gross * max(0, min(float(discount_pct), 100)) / 100
    base = gross - discount
    tax = base * max(0, float(tax_rate)) / 100
    return _r(base), _r(tax), _r(base + tax)


def prepare_items(items, default_tax, tax_mode="iva"):
    prepared = []
    subtotal = taxes = 0.0
    for item in items:
        qty = float(round(float(item["quantity"])))   # 2.4: la cantidad es un número entero
        price = float(item["unit_price"])
        if qty < 1 or price < 0:
            raise ValueError("Las cantidades deben ser enteros mayores a cero y los precios no pueden ser negativos.")
        disc = float(item.get("discount", 0))
        # En modo AIU el IVA no se liquida por línea sino sobre la utilidad (Decreto 1625 de 2016, art. 1.3.1.7.9).
        rate = 0.0 if tax_mode in ("aiu", "exento") else float(item.get("tax_rate", default_tax))
        base, tax, total = calculate_item(qty, price, disc, rate)
        prepared.append({**item, "quantity": qty, "unit_price": price, "discount": disc,
                         "tax_rate": rate, "line_subtotal": base, "line_tax": tax, "line_total": total})
        subtotal += base
        taxes += tax
    return prepared, subtotal, taxes


def calculate_totals(items, discount_pct, tax_rate, tax_mode="iva", aiu=None):
    tax_mode = tax_mode if tax_mode in TAX_MODES else "iva"
    prepared, subtotal, taxes = prepare_items(items, tax_rate, tax_mode)
    percent = min(100, max(0, float(discount_pct))) / 100
    discount_value = subtotal * percent
    net = max(0, subtotal - discount_value)
    aiu = aiu or {}
    pcts = {k: min(100, max(0, float(aiu.get(k, 0) or 0))) for k in ("admin", "contingency", "profit")}
    amounts = {"admin": 0.0, "contingency": 0.0, "profit": 0.0}
    if tax_mode == "aiu":
        amounts = {k: net * pcts[k] / 100 for k in pcts}
        tax_amount = amounts["profit"] * max(0, float(tax_rate)) / 100
        total = net + sum(amounts.values()) + tax_amount
    else:
        tax_amount = max(0, taxes * (1 - percent))
        total = net + tax_amount
    return prepared, {
        "subtotal": _r(subtotal), "discount": _r(discount_value),
        "tax_rate": float(tax_rate), "tax_amount": _r(tax_amount), "total": _r(total),
        "tax_mode": tax_mode,
        "aiu_admin_pct": pcts["admin"], "aiu_contingency_pct": pcts["contingency"], "aiu_profit_pct": pcts["profit"],
        "aiu_admin": _r(amounts["admin"]), "aiu_contingency": _r(amounts["contingency"]), "aiu_profit": _r(amounts["profit"]),
    }


def tax_breakdown(quote, items):
    """IVA agrupado por tarifa para mostrarlo separado del valor neto (Ley 1480, arts. 23 y 26)."""
    if quote.get("tax_mode") == "exento":
        return [{"label": "Exento de IVA", "base": _r(float(quote.get("subtotal") or 0) - float(quote.get("discount") or 0)), "tax": 0.0}]
    if quote.get("tax_mode") == "aiu":
        return [{"label": f"IVA {quote['tax_rate']:g}% sobre utilidad", "base": quote.get("aiu_profit", 0),
                 "tax": quote.get("tax_amount", 0)}]
    subtotal = float(quote.get("subtotal") or 0)
    factor = 1 - (float(quote.get("discount") or 0) / subtotal if subtotal else 0)
    groups = {}
    for item in items:
        rate = float(item.get("tax_rate") or 0)
        g = groups.setdefault(rate, {"base": 0.0, "tax": 0.0})
        g["base"] += float(item.get("line_subtotal") or 0) * factor
        g["tax"] += float(item.get("line_tax") or 0) * factor
    rows = []
    for rate in sorted(groups, reverse=True):
        g = groups[rate]
        label = f"IVA {rate:g}%" if rate else "Conceptos sin IVA (excluidos/exentos)"
        rows.append({"label": label, "base": _r(g["base"]), "tax": _r(g["tax"])})
    return rows


def _quote_data(client_id, quote_date, valid_days, extra, totals):
    valid_until = (date.fromisoformat(quote_date) + timedelta(days=int(valid_days))).isoformat()
    return {
        "client_id": int(client_id) if client_id else None, "quote_date": quote_date, "valid_until": valid_until,
        "notes": extra.get("notes", ""), "payment_terms": extra.get("payment_terms", ""),
        "delivery_time": extra.get("delivery_time", ""), "warranty_terms": extra.get("warranty_terms", ""),
        "exclusions": extra.get("exclusions", ""),
        "show_warranty": 1 if extra.get("show_warranty", True) else 0,
        "show_exclusions": 1 if extra.get("show_exclusions", True) else 0,
        "pdf_options": json.dumps(normalize_options(extra.get("pdf_options")), ensure_ascii=False),
        **totals,
    }


def create_quote(client_id, quote_date, valid_days, discount_pct, tax_rate, items, extra=None, tax_mode="iva", aiu=None):
    if not items:
        raise ValueError("La cotización debe contener al menos un concepto.")
    prepared, totals = calculate_totals(items, discount_pct, tax_rate, tax_mode, aiu)
    data = _quote_data(client_id, quote_date, valid_days, extra or {}, totals)
    data["number"] = repo.next_number(date.fromisoformat(quote_date).year)
    data["status"] = "Borrador"
    quote_id = repo.insert_quote(data, prepared)
    return quote_id, data["number"]


def update_quote(quote_id, client_id, quote_date, valid_days, discount_pct, tax_rate, items, extra=None, tax_mode="iva", aiu=None):
    if not items:
        raise ValueError("La cotización debe contener al menos un concepto.")
    prepared, totals = calculate_totals(items, discount_pct, tax_rate, tax_mode, aiu)
    data = _quote_data(client_id, quote_date, valid_days, extra or {}, totals)
    repo.update_quote_record(quote_id, data, prepared)


def get_quote(quote_id):
    return repo.get_quote_record(quote_id)


def list_quotes():
    return repo.list_quotes()


def set_status(quote_id, status):
    repo.update_quote_status(quote_id, status)


def delete_quote(quote_id):
    """Delete a quote and its generated PDF, if present."""
    from pathlib import Path
    from app.config import QUOTE_DIR

    quote, _ = repo.get_quote_record(int(quote_id))
    if not quote:
        return False
    deleted = repo.delete_quote_record(int(quote_id))
    if deleted:
        pdf_dir = Path(QUOTE_DIR).resolve()
        candidates = [pdf_dir / f"{quote['number']}.pdf"]
        stored = quote.get("pdf_path")
        if stored:
            candidates.append(Path(stored))
        for candidate in candidates:
            try:
                resolved = candidate.resolve()
                if resolved.parent == pdf_dir and resolved.is_file():
                    resolved.unlink()
            except (OSError, ValueError):
                # The DB deletion must not fail because an old PDF cannot be removed.
                pass
    return deleted
