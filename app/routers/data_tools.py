from fastapi import APIRouter, Request, UploadFile, File, Form
from fastapi.responses import StreamingResponse, RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from app.config import BASE_DIR
from app.services.catalog_io_service import make_template, export_records, read_uploaded_file, import_records, catalog_kinds
import logging

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))
logger = logging.getLogger(__name__)

@router.get("/guia", response_class=HTMLResponse)
def guide(request: Request):
    return templates.TemplateResponse(request=request, name="guide.html", context={"request":request,"active":"guide"})

@router.get("/datos/{kind}/plantilla")
def template_file(kind: str, format: str = "xlsx"):
    if kind not in catalog_kinds():
        return RedirectResponse("/guia", status_code=303)
    extension = "csv" if format.lower() == "csv" else "xlsx"
    content = make_template(kind, extension)
    media = "text/csv; charset=utf-8" if extension == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return StreamingResponse(iter([content]), media_type=media,
        headers={"Content-Disposition": f'attachment; filename="plantilla_{kind}_cotizaire.{extension}"'})

@router.get("/datos/{kind}/exportar")
def export_file(kind: str, format: str = "xlsx"):
    if kind not in catalog_kinds():
        return RedirectResponse("/guia", status_code=303)
    extension = "csv" if format.lower() == "csv" else "xlsx"
    content = export_records(kind, extension)
    media = "text/csv; charset=utf-8" if extension == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return StreamingResponse(iter([content]), media_type=media,
        headers={"Content-Disposition": f'attachment; filename="cotizaire_{kind}.{extension}"'})

@router.post("/datos/{kind}/importar")
async def import_file(kind: str, file: UploadFile = File(...), mode: str = Form("actualizar")):
    if kind not in catalog_kinds():
        return RedirectResponse("/guia?error=tipo", status_code=303)
    filename = file.filename or ""
    if not filename.lower().endswith((".xlsx", ".csv")):
        return RedirectResponse("/guia?error=formato", status_code=303)
    raw = await file.read()
    try:
        headers, records = read_uploaded_file(filename, raw)
        result = import_records(kind, headers, records, mode)
    except ValueError as exc:
        logger.warning("Importación rechazada (%s): %s", kind, exc)
        return RedirectResponse("/guia?error=columnas", status_code=303)
    except Exception:
        logger.exception("Falló la importación del catálogo %s", kind)
        return RedirectResponse("/guia?error=importacion", status_code=303)
    logger.info("Importación %s completada: %s", kind, result)
    return RedirectResponse(
        f"/guia?importado={kind}&insertados={result['insertados']}&actualizados={result['actualizados']}&omitidos={result['omitidos']}",
        status_code=303,
    )
