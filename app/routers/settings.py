from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR
from app.services import settings_service

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


@router.get("/preferencias")
def preferences_page(request: Request):
    return templates.TemplateResponse(request=request, name="preferences.html", context={
        "request": request, "active": "settings", "saved": request.query_params.get("guardado") == "1",
        "texts": settings_service.text_defaults(), "options": settings_service.pdf_defaults(),
        "groups": settings_service.PDF_OPTION_GROUPS,
        "quick_fields": settings_service.QUICK_FIELDS, "quick_lists": settings_service.get_quick_lists(),
        "tax_presets": settings_service.get_tax_presets()})


@router.post("/preferencias")
def save_preferences(valid_days: int = Form(30), payment_terms: str = Form(""), delivery_time: str = Form(""),
                     warranty_terms: str = Form(""), exclusions: str = Form(""),
                     show_warranty: str = Form(""), show_exclusions: str = Form(""),
                     pdf_options_json: str = Form(""), quick_lists_json: str = Form(""),
                     data_note: str = Form(""), consent_text: str = Form(""), tax_presets_json: str = Form("")):
    if tax_presets_json:
        settings_service.save_tax_presets(tax_presets_json)
    if quick_lists_json:
        settings_service.save_quick_lists(quick_lists_json)
    settings_service.save_text_defaults({
        "valid_days": valid_days, "payment_terms": payment_terms, "delivery_time": delivery_time,
        "warranty_terms": warranty_terms, "exclusions": exclusions,
        "data_note": data_note, "consent_text": consent_text,
        "show_warranty": show_warranty == "1", "show_exclusions": show_exclusions == "1"})
    settings_service.save_pdf_defaults(pdf_options_json)
    return RedirectResponse("/preferencias?guardado=1", status_code=303)


@router.post("/listas/{field}")
def add_quick_item(field: str, text: str = Form("")):
    """Guarda un texto en la lista rápida desde la cotización."""
    try:
        items = settings_service.add_quick_item(field, text)
    except KeyError:
        return JSONResponse({"ok": False}, status_code=404)
    return JSONResponse({"ok": True, "items": items})


@router.post("/tarifas")
def add_tax_preset(name: str = Form(""), rate: str = Form("0")):
    """Agrega o actualiza una tarifa rápida desde la cotización."""
    try:
        value = float(rate.replace(",", ".") or 0)
    except ValueError:
        return JSONResponse({"ok": False}, status_code=400)
    if not name.strip():
        return JSONResponse({"ok": False}, status_code=400)
    return JSONResponse({"ok": True, "items": settings_service.add_tax_preset(name.strip(), value)})
