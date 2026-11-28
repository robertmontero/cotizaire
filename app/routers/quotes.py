import json
from datetime import date
from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse, HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from app.config import (BASE_DIR, QUOTE_DIR, DEFAULT_PAYMENT_TERMS, DEFAULT_DELIVERY_TIME, DEFAULT_WARRANTY,
    DEFAULT_EXCLUSIONS, COMPANY_TAX_REGIME)
from app.services import quotes as quote_service, settings_service
from app.services import catalog_service
from app.services.pdf import generate_quote_pdf

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))
templates.env.globals["QUOTE_DIR"] = str(QUOTE_DIR)


@router.post("/cotizaciones/carpeta")
def open_quote_folder(quote_id: str = Form("")):
    """Abre en el Explorador de Windows la carpeta de las cotizaciones (y marca el PDF si se indica)."""
    import os, subprocess, sys
    target = None
    if quote_id.isdigit():
        quote, _ = quote_service.get_quote(int(quote_id))
        if quote:
            target = generate_quote_pdf(int(quote_id))
    if sys.platform != "win32":
        return JSONResponse({"ok": False, "path": str(target or QUOTE_DIR)})
    try:
        if target:
            subprocess.Popen(["explorer", f"/select,{target}"])
        else:
            os.startfile(str(QUOTE_DIR))
    except OSError:
        return JSONResponse({"ok": False, "path": str(target or QUOTE_DIR)})
    return JSONResponse({"ok": True, "path": str(target or QUOTE_DIR)})

def editor_context(request, quote=None, items=None, mode="new"):
    quote = dict(quote or {})
    if mode == "new":
        texts = settings_service.text_defaults()
        for key in ("payment_terms", "delivery_time", "warranty_terms", "exclusions", "show_warranty", "show_exclusions"):
            quote.setdefault(key, texts[key])
        pdf_options = settings_service.pdf_defaults()
    else:
        pdf_options = settings_service.normalize_options(quote.get("pdf_options") or "")
    if not quote.get("warranty_terms"):
        # Cotizaciones anteriores a 1.4.0 no tenían garantía: se propone la predeterminada al editarlas.
        quote["warranty_terms"] = DEFAULT_WARRANTY
    initial = [{k:item.get(k) for k in ("item_type","item_id","code","description","quantity","unit","unit_price","discount","tax_rate")} for item in (items or [])]
    valid_days = settings_service.text_defaults()["valid_days"] if mode == "new" else 30
    if quote.get("valid_until") and quote.get("quote_date") and mode == "edit":
        try:
            from datetime import date as _date
            valid_days = max(1, (_date.fromisoformat(quote["valid_until"]) - _date.fromisoformat(quote["quote_date"])).days)
        except ValueError:
            valid_days = 30
    discount_pct = 0
    subtotal = float(quote.get("subtotal") or 0)
    if subtotal > 0:
        discount_pct = round(float(quote.get("discount") or 0) / subtotal * 100, 4)
    quote_date = quote.get("quote_date", date.today().isoformat())
    if mode == "duplicate":
        quote_date = date.today().isoformat()
    return templates.TemplateResponse(request=request, name="quote_new.html", context={
        "request":request,
        "clients":catalog_service.clients(),
        "products":catalog_service.products(),
        "services":catalog_service.services(),
        "today":quote_date,
        "active":"quotes",
        "quote":quote,
        "initial_items":initial,
        "mode":mode,
        "valid_days":valid_days,
        "discount_pct":discount_pct,
        "tax_rate":quote.get("tax_rate", 19),
        "tax_mode":quote.get("tax_mode") or "iva",
        "tax_regime":COMPANY_TAX_REGIME,
        "pdf_options":pdf_options,
        "pdf_option_groups":settings_service.PDF_OPTION_GROUPS,
        "units_by_type":{"Producto": settings_service.get_units("producto"), "Servicio": settings_service.get_units("servicio")},
        "quick_lists":settings_service.get_quick_lists(),
        "tax_presets":settings_service.get_tax_presets(),
    })

@router.get("/cotizaciones", response_class=HTMLResponse)
def quotes_page(request: Request):
    return templates.TemplateResponse(request=request, name="quotes.html", context={
        "request":request,"rows":quote_service.list_quotes(),"active":"quotes"
    })

@router.get("/cotizaciones/nueva", response_class=HTMLResponse)
def new_quote_page(request: Request):
    return editor_context(request)

@router.get("/cotizaciones/{quote_id}/editar", response_class=HTMLResponse)
def edit_quote_page(request: Request, quote_id: int):
    quote, items = quote_service.get_quote(quote_id)
    if not quote:
        return RedirectResponse("/cotizaciones", status_code=303)
    if quote["status"] == "Aprobada":
        return RedirectResponse(f"/cotizaciones/{quote_id}?error=aprobada", status_code=303)
    return editor_context(request, quote, items, "edit")

@router.get("/cotizaciones/{quote_id}/duplicar", response_class=HTMLResponse)
def duplicate_quote_page(request: Request, quote_id: int):
    quote, items = quote_service.get_quote(quote_id)
    if not quote:
        return RedirectResponse("/cotizaciones", status_code=303)
    quote["status"] = "Borrador"
    return editor_context(request, quote, items, "duplicate")

@router.post("/cotizaciones/nueva")
def create_quote_route(client_id: str=Form(""), quote_date: str=Form(...), valid_days: int=Form(30),
        notes: str=Form(""), payment_terms: str=Form(""), discount_pct: float=Form(0),
        tax_rate: float=Form(19), items_json: str=Form(...), delivery_time: str=Form(""),
        warranty_terms: str=Form(""), exclusions: str=Form(""), tax_mode: str=Form("iva"),
        aiu_admin_pct: float=Form(0), aiu_contingency_pct: float=Form(0), aiu_profit_pct: float=Form(0),
        show_warranty: str=Form(""), show_exclusions: str=Form(""),
        pdf_options_json: str=Form(""), remember_defaults: str=Form("")):
    extra = {"notes": notes, "payment_terms": payment_terms, "delivery_time": delivery_time,
             "warranty_terms": warranty_terms, "exclusions": exclusions,
             "show_warranty": show_warranty == "1", "show_exclusions": show_exclusions == "1",
             "pdf_options": settings_service.normalize_options(pdf_options_json)}
    if remember_defaults == "1":
        settings_service.save_pdf_defaults(extra["pdf_options"])
        settings_service.save_text_defaults({"show_warranty": extra["show_warranty"], "show_exclusions": extra["show_exclusions"]})
    aiu = {"admin": aiu_admin_pct, "contingency": aiu_contingency_pct, "profit": aiu_profit_pct}
    try:
        items = json.loads(items_json)
        quote_id, _ = quote_service.create_quote(client_id or None, quote_date, valid_days, discount_pct, tax_rate, items, extra, tax_mode, aiu)
        generate_quote_pdf(quote_id)
    except (ValueError, json.JSONDecodeError):
        return RedirectResponse("/cotizaciones/nueva?error=sin_items", status_code=303)
    return RedirectResponse(f"/cotizaciones/{quote_id}?created=1", status_code=303)

@router.post("/cotizaciones/{quote_id}/editar")
def update_quote_route(quote_id: int, client_id: str=Form(""), quote_date: str=Form(...), valid_days: int=Form(30),
        notes: str=Form(""), payment_terms: str=Form(""), discount_pct: float=Form(0),
        tax_rate: float=Form(19), items_json: str=Form(...), delivery_time: str=Form(""),
        warranty_terms: str=Form(""), exclusions: str=Form(""), tax_mode: str=Form("iva"),
        aiu_admin_pct: float=Form(0), aiu_contingency_pct: float=Form(0), aiu_profit_pct: float=Form(0),
        show_warranty: str=Form(""), show_exclusions: str=Form(""),
        pdf_options_json: str=Form(""), remember_defaults: str=Form("")):
    extra = {"notes": notes, "payment_terms": payment_terms, "delivery_time": delivery_time,
             "warranty_terms": warranty_terms, "exclusions": exclusions,
             "show_warranty": show_warranty == "1", "show_exclusions": show_exclusions == "1",
             "pdf_options": settings_service.normalize_options(pdf_options_json)}
    if remember_defaults == "1":
        settings_service.save_pdf_defaults(extra["pdf_options"])
        settings_service.save_text_defaults({"show_warranty": extra["show_warranty"], "show_exclusions": extra["show_exclusions"]})
    aiu = {"admin": aiu_admin_pct, "contingency": aiu_contingency_pct, "profit": aiu_profit_pct}
    quote, _ = quote_service.get_quote(quote_id)
    if not quote or quote["status"] == "Aprobada":
        return RedirectResponse(f"/cotizaciones/{quote_id}?error=aprobada", status_code=303)
    try:
        items = json.loads(items_json)
        quote_service.update_quote(quote_id, client_id or None, quote_date, valid_days, discount_pct, tax_rate, items, extra, tax_mode, aiu)
        generate_quote_pdf(quote_id)
    except (ValueError, json.JSONDecodeError):
        return RedirectResponse(f"/cotizaciones/{quote_id}/editar?error=sin_items", status_code=303)
    return RedirectResponse(f"/cotizaciones/{quote_id}?updated=1", status_code=303)

@router.post("/cotizaciones/{quote_id}/duplicar")
def duplicate_quote_route(quote_id: int, client_id: str=Form(""), quote_date: str=Form(...), valid_days: int=Form(30),
        notes: str=Form(""), payment_terms: str=Form(""), discount_pct: float=Form(0),
        tax_rate: float=Form(19), items_json: str=Form(...), delivery_time: str=Form(""),
        warranty_terms: str=Form(""), exclusions: str=Form(""), tax_mode: str=Form("iva"),
        aiu_admin_pct: float=Form(0), aiu_contingency_pct: float=Form(0), aiu_profit_pct: float=Form(0),
        show_warranty: str=Form(""), show_exclusions: str=Form(""),
        pdf_options_json: str=Form(""), remember_defaults: str=Form("")):
    extra = {"notes": notes, "payment_terms": payment_terms, "delivery_time": delivery_time,
             "warranty_terms": warranty_terms, "exclusions": exclusions,
             "show_warranty": show_warranty == "1", "show_exclusions": show_exclusions == "1",
             "pdf_options": settings_service.normalize_options(pdf_options_json)}
    if remember_defaults == "1":
        settings_service.save_pdf_defaults(extra["pdf_options"])
        settings_service.save_text_defaults({"show_warranty": extra["show_warranty"], "show_exclusions": extra["show_exclusions"]})
    aiu = {"admin": aiu_admin_pct, "contingency": aiu_contingency_pct, "profit": aiu_profit_pct}
    try:
        items = json.loads(items_json)
        new_id, _ = quote_service.create_quote(client_id or None, quote_date, valid_days, discount_pct, tax_rate, items, extra, tax_mode, aiu)
        generate_quote_pdf(new_id)
    except (ValueError, json.JSONDecodeError):
        return RedirectResponse(f"/cotizaciones/{quote_id}/duplicar?error=sin_items", status_code=303)
    return RedirectResponse(f"/cotizaciones/{new_id}?created=1", status_code=303)

@router.get("/cotizaciones/{quote_id}", response_class=HTMLResponse)
def quote_detail(request: Request, quote_id: int):
    quote, items = quote_service.get_quote(quote_id)
    if not quote:
        return RedirectResponse("/cotizaciones", status_code=303)
    return templates.TemplateResponse(request=request, name="quote_detail.html", context={"request":request,"quote":quote,"items":items,"active":"quotes",
        "breakdown":quote_service.tax_breakdown(quote, items)})

@router.post("/cotizaciones/{quote_id}/estado")
def quote_status(quote_id: int, status: str=Form(...)):
    allowed = {"Borrador","Enviada","Aprobada","Rechazada","Vencida"}
    quote, _ = quote_service.get_quote(quote_id)
    if quote and status in allowed:
        quote_service.set_status(quote_id, status)
        generate_quote_pdf(quote_id)
    return RedirectResponse(f"/cotizaciones/{quote_id}", status_code=303)

@router.get("/cotizaciones/{quote_id}/pdf")
def quote_pdf(quote_id: int):
    path = generate_quote_pdf(quote_id)
    quote, _ = quote_service.get_quote(quote_id)
    return FileResponse(path, media_type="application/pdf", filename=f"{quote['number']}.pdf")


@router.post("/cotizaciones/{quote_id}/eliminar")
def delete_quote_route(quote_id: int):
    quote, _ = quote_service.get_quote(quote_id)
    if not quote:
        return RedirectResponse("/cotizaciones?error=no_encontrada", status_code=303)
    quote_service.delete_quote(quote_id)
    return RedirectResponse("/cotizaciones?deleted=1", status_code=303)
