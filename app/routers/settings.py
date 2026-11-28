from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse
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
        "groups": settings_service.PDF_OPTION_GROUPS})


@router.post("/preferencias")
def save_preferences(valid_days: int = Form(30), payment_terms: str = Form(""), delivery_time: str = Form(""),
                     warranty_terms: str = Form(""), exclusions: str = Form(""),
                     show_warranty: str = Form(""), show_exclusions: str = Form(""),
                     pdf_options_json: str = Form("")):
    settings_service.save_text_defaults({
        "valid_days": valid_days, "payment_terms": payment_terms, "delivery_time": delivery_time,
        "warranty_terms": warranty_terms, "exclusions": exclusions,
        "show_warranty": show_warranty == "1", "show_exclusions": show_exclusions == "1"})
    settings_service.save_pdf_defaults(pdf_options_json)
    return RedirectResponse("/preferencias?guardado=1", status_code=303)
