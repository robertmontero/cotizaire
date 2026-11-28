from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from app.config import BASE_DIR
from app.services import catalog_service

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

@router.get("/clientes", response_class=HTMLResponse)
def clients_page(request: Request):
    from app.config import COMPANY_NAME, COMPANY_EMAIL
    rows = catalog_service.clients()
    return templates.TemplateResponse(request=request, name="clients.html", context={"request":request,"rows":rows,"active":"clients",
        "company_name":COMPANY_NAME,"company_email":COMPANY_EMAIL})

@router.post("/clientes")
def add_client(name: str=Form(...), document: str=Form(""), email: str=Form(""), phone: str=Form(""), address: str=Form(""),
        client_type: str=Form("Persona natural"), data_consent: str=Form(""), consent_channel: str=Form("")):
    from datetime import date
    consent = data_consent == "1"
    try:
        catalog_service.create_client({"name":name.strip(),"document":document.strip(),"email":email.strip(),
            "phone":phone.strip(),"address":address.strip(),"client_type":client_type,
            "data_consent":consent,"consent_date":date.today().isoformat() if consent else "",
            "consent_channel":consent_channel if consent else ""})
    except catalog_service.DuplicateRecordError:
        return RedirectResponse("/clientes?error=duplicado", status_code=303)
    except ValidationError:
        return RedirectResponse("/clientes?error=validacion", status_code=303)
    return RedirectResponse("/clientes?ok=1", status_code=303)

@router.get("/inventario", response_class=HTMLResponse)
def products_page(request: Request):
    rows = catalog_service.products()
    return templates.TemplateResponse(request=request, name="products.html", context={"request":request,"rows":rows,"active":"products"})

@router.post("/inventario")
def add_product(code: str=Form(""), name: str=Form(...), brand: str=Form(""), model: str=Form(""), reference: str=Form(""), capacity: str=Form(""), unit: str=Form("unidad"), cost: float=Form(0), price: float=Form(0), stock: float=Form(0), min_stock: float=Form(0)):
    data = {"code":code.strip(),"name":name.strip(),"category":"Producto","brand":brand.strip(),"model":model.strip(),
        "reference":reference.strip(),"capacity":capacity.strip(),"unit":unit,"cost":cost,"price":price,"stock":stock,"min_stock":min_stock}
    try:
        catalog_service.create_product(data)
    except catalog_service.DuplicateRecordError:
        return RedirectResponse("/inventario?error=duplicado", status_code=303)
    except ValueError:
        return RedirectResponse("/inventario?error=codigo", status_code=303)
    except ValidationError:
        return RedirectResponse("/inventario?error=validacion", status_code=303)
    return RedirectResponse("/inventario?ok=1", status_code=303)

@router.get("/servicios", response_class=HTMLResponse)
def services_page(request: Request):
    rows = catalog_service.services()
    return templates.TemplateResponse(request=request, name="services.html", context={"request":request,"rows":rows,"active":"services"})

@router.post("/servicios")
def add_service(code: str=Form(""), name: str=Form(...), description: str=Form(""), unit: str=Form("servicio"), price: float=Form(0)):
    try:
        catalog_service.create_service({"code":code.strip(),"name":name.strip(),"description":description.strip(),"unit":unit,"price":price})
    except catalog_service.DuplicateRecordError:
        return RedirectResponse("/servicios?error=duplicado", status_code=303)
    except ValueError:
        return RedirectResponse("/servicios?error=codigo", status_code=303)
    except ValidationError:
        return RedirectResponse("/servicios?error=validacion", status_code=303)
    return RedirectResponse("/servicios?ok=1", status_code=303)
