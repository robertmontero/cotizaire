from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.config import BASE_DIR
from app.services.dashboard_service import load_dashboard

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    metrics, quotes = load_dashboard()
    return templates.TemplateResponse(request=request, name="dashboard.html", context={
        "request":request,"metrics":metrics,"quotes":quotes,"active":"dashboard"
    })
