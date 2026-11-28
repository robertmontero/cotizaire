from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from app.config import BASE_DIR
from app.services import catalog_service, settings_service
from urllib.parse import quote as urlquote
import json

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

@router.get("/clientes", response_class=HTMLResponse)
def clients_page(request: Request):
    from app.config import COMPANY_NAME, COMPANY_EMAIL
    rows = catalog_service.clients()
    return templates.TemplateResponse(request=request, name="clients.html", context={"request":request,"rows":rows,"active":"clients",
        "company_name":COMPANY_NAME,"company_email":COMPANY_EMAIL,"consent_text":settings_service.text_defaults()["consent_text"]})

@router.post("/clientes")
def add_client(name: str=Form(...), document: str=Form(""), email: str=Form(""), phone: str=Form(""), address: str=Form(""),
        client_type: str=Form("Natural"), data_consent: str=Form(""), consent_channel: str=Form(""), consent_date: str=Form("")):
    from datetime import date
    consent = data_consent == "1"
    try:
        catalog_service.create_client({"name":name.strip(),"document":document.strip(),"email":email.strip(),
            "phone":phone.strip(),"address":address.strip(),"client_type":client_type,
            "data_consent":consent,"consent_date":(consent_date or date.today().isoformat()) if consent else "",
            "consent_channel":consent_channel if consent else ""})
    except catalog_service.DuplicateRecordError:
        return RedirectResponse("/clientes?error=duplicado", status_code=303)
    except ValidationError:
        return RedirectResponse("/clientes?error=validacion", status_code=303)
    return RedirectResponse("/clientes?ok=1", status_code=303)

@router.get("/inventario", response_class=HTMLResponse)
def products_page(request: Request):
    rows = catalog_service.products()
    return templates.TemplateResponse(request=request, name="products.html", context={"request":request,"rows":rows,"active":"products",
        "units": settings_service.get_units("producto"), "unit_usage": settings_service.unit_usage("producto")})

def _product_data(code, name, brand, model, reference, capacity, unit, cost, price, stock, min_stock):
    return {"code":code.strip(),"name":name.strip(),"category":"Producto","brand":brand.strip(),"model":model.strip(),
        "reference":reference.strip(),"capacity":capacity.strip(),"unit":(unit or "unidad").strip(),"cost":cost,"price":price,
        "stock":stock,"min_stock":min_stock}

@router.post("/inventario")
def add_product(code: str=Form(""), name: str=Form(...), brand: str=Form(""), model: str=Form(""), reference: str=Form(""), capacity: str=Form(""), unit: str=Form("unidad"), cost: float=Form(0), price: float=Form(0), stock: float=Form(0), min_stock: float=Form(0)):
    data = _product_data(code, name, brand, model, reference, capacity, unit, cost, price, stock, min_stock)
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
    return templates.TemplateResponse(request=request, name="services.html", context={"request":request,"rows":rows,"active":"services",
        "units": settings_service.get_units("servicio"), "unit_usage": settings_service.unit_usage("servicio")})

@router.post("/servicios")
def add_service(code: str=Form(""), name: str=Form(...), description: str=Form(""), unit: str=Form("tiempo"), price: float=Form(0)):
    try:
        catalog_service.create_service({"code":code.strip(),"name":name.strip(),"description":description.strip(),"unit":(unit or "tiempo").strip(),"price":price})
    except catalog_service.DuplicateRecordError:
        return RedirectResponse("/servicios?error=duplicado", status_code=303)
    except ValueError:
        return RedirectResponse("/servicios?error=codigo", status_code=303)
    except ValidationError:
        return RedirectResponse("/servicios?error=validacion", status_code=303)
    return RedirectResponse("/servicios?ok=1", status_code=303)


# ---------- 2.3: editar y quitar productos y servicios ----------
@router.get("/inventario/{product_id}/editar", response_class=HTMLResponse)
def edit_product_page(request: Request, product_id: int):
    row = catalog_service.get_product(product_id)
    if not row:
        return RedirectResponse("/inventario", status_code=303)
    return templates.TemplateResponse(request=request, name="catalog_edit.html", context={
        "request": request, "kind": "producto", "row": row, "active": "products", "units": settings_service.get_units("producto")})

@router.post("/inventario/{product_id}/editar")
def edit_product(product_id: int, code: str=Form(""), name: str=Form(...), brand: str=Form(""), model: str=Form(""), reference: str=Form(""),
        capacity: str=Form(""), unit: str=Form("unidad"), cost: float=Form(0), price: float=Form(0), stock: float=Form(0), min_stock: float=Form(0)):
    try:
        catalog_service.update_product(product_id, _product_data(code, name, brand, model, reference, capacity, unit, cost, price, stock, min_stock))
    except catalog_service.DuplicateRecordError:
        return RedirectResponse(f"/inventario/{product_id}/editar?error=duplicado", status_code=303)
    except ValueError:
        return RedirectResponse(f"/inventario/{product_id}/editar?error=codigo", status_code=303)
    except ValidationError:
        return RedirectResponse(f"/inventario/{product_id}/editar?error=validacion", status_code=303)
    return RedirectResponse(f"/inventario?editado={product_id}#fila-{product_id}", status_code=303)

@router.post("/inventario/{product_id}/quitar")
def remove_product(product_id: int):
    catalog_service.remove_product(product_id)
    return RedirectResponse("/inventario?quitado=1", status_code=303)

@router.get("/servicios/{service_id}/editar", response_class=HTMLResponse)
def edit_service_page(request: Request, service_id: int):
    row = catalog_service.get_service(service_id)
    if not row:
        return RedirectResponse("/servicios", status_code=303)
    return templates.TemplateResponse(request=request, name="catalog_edit.html", context={
        "request": request, "kind": "servicio", "row": row, "active": "services", "units": settings_service.get_units("servicio")})

@router.post("/servicios/{service_id}/editar")
def edit_service(service_id: int, code: str=Form(""), name: str=Form(...), description: str=Form(""), unit: str=Form("tiempo"), price: float=Form(0)):
    try:
        catalog_service.update_service(service_id, {"code":code.strip(),"name":name.strip(),"description":description.strip(),
                                                    "unit":(unit or "tiempo").strip(),"price":price})
    except catalog_service.DuplicateRecordError:
        return RedirectResponse(f"/servicios/{service_id}/editar?error=duplicado", status_code=303)
    except ValueError:
        return RedirectResponse(f"/servicios/{service_id}/editar?error=codigo", status_code=303)
    except ValidationError:
        return RedirectResponse(f"/servicios/{service_id}/editar?error=validacion", status_code=303)
    return RedirectResponse(f"/servicios?editado={service_id}#fila-{service_id}", status_code=303)

@router.post("/servicios/{service_id}/quitar")
def remove_service(service_id: int):
    catalog_service.remove_service(service_id)
    return RedirectResponse("/servicios?quitado=1", status_code=303)


# ---------- 2.5: unidades de medida editables ----------
@router.post("/unidades/{kind}")
def save_units(kind: str, units_json: str = Form("[]")):
    if kind not in ("producto", "servicio"):
        return RedirectResponse("/", status_code=303)
    back = "/inventario" if kind == "producto" else "/servicios"
    try:
        rows = json.loads(units_json or "[]")
        settings_service.save_units(kind, rows if isinstance(rows, list) else [])
    except settings_service.UnitInUseError as exc:
        return RedirectResponse(f"{back}?unidades_error={urlquote(str(exc))}#unidades", status_code=303)
    except ValueError:
        return RedirectResponse(f"{back}?unidades_error={urlquote('No se pudo leer la lista de unidades.')}#unidades", status_code=303)
    return RedirectResponse(f"{back}?unidades_ok=1#unidades", status_code=303)


# ---------- 2.5: editar clientes ----------
@router.get("/clientes/{client_id}/editar", response_class=HTMLResponse)
def edit_client_page(request: Request, client_id: int):
    c = catalog_service.get_client(client_id)
    if not c:
        return RedirectResponse("/clientes", status_code=303)
    return templates.TemplateResponse(request=request, name="client_edit.html", context={
        "request": request, "c": c, "active": "clients", "consent_text": settings_service.text_defaults()["consent_text"]})

@router.post("/clientes/{client_id}/editar")
def edit_client(client_id: int, name: str=Form(...), document: str=Form(""), email: str=Form(""), phone: str=Form(""), address: str=Form(""),
        client_type: str=Form("Natural"), data_consent: str=Form(""), consent_channel: str=Form(""), consent_date: str=Form("")):
    from datetime import date
    consent = data_consent == "1"
    try:
        catalog_service.update_client(client_id, {"name":name.strip(),"document":document.strip(),"email":email.strip(),
            "phone":phone.strip(),"address":address.strip(),"client_type":client_type,"data_consent":consent,
            "consent_date":(consent_date or date.today().isoformat()) if consent else "",
            "consent_channel":consent_channel if consent else ""})
    except ValidationError:
        return RedirectResponse(f"/clientes/{client_id}/editar?error=validacion", status_code=303)
    return RedirectResponse(f"/clientes?editado={client_id}#fila-{client_id}", status_code=303)
