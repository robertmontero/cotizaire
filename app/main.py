import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import Response
from app.config import APP_NAME, APP_VERSION, BASE_DIR, INSTALLATION_ID
from app.database import init_db
from app.logging_config import configure_logging
from app.routers import dashboard, catalog, quotes, data_tools, settings

configure_logging()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando %s versión %s", APP_NAME, APP_VERSION)
    try:
        init_db()
        logger.info("Base de datos inicializada correctamente")
    except Exception:
        logger.exception("No fue posible inicializar la base de datos")
        raise
    yield
    logger.info("Cierre solicitado de %s", APP_NAME)

app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")
app.include_router(dashboard.router)
app.include_router(catalog.router)
app.include_router(quotes.router)
app.include_router(data_tools.router)
app.include_router(settings.router)

@app.get("/health")
def health():
    return {"status":"ok","product_id":"cotizaire","application":APP_NAME,"version":APP_VERSION,"installation_id":INSTALLATION_ID}

@app.get("/favicon.ico")
def favicon():
    return Response(status_code=204)
