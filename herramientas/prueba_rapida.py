"""Prueba rápida antes de empaquetar: crea una base temporal, una cotización y su PDF."""
import os, sys, tempfile
from pathlib import Path

os.environ["COTIZAIRE_HOME"] = tempfile.mkdtemp(prefix="cotizaire_prueba_")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.services import quotes, catalog_service  # noqa: E402
from app.services.pdf import generate_quote_pdf  # noqa: E402

with TestClient(app) as client:
    for url in ("/", "/cotizaciones", "/cotizaciones/nueva", "/preferencias", "/inventario", "/servicios", "/clientes", "/guia", "/health"):
        r = client.get(url)
        assert r.status_code == 200, (url, r.status_code)
    cid = catalog_service.create_client({"name": "Cliente de prueba", "client_type": "Empresa"})
    items = [{"item_type": "Servicio", "item_id": None, "code": "", "description": "Concepto libre", "quantity": 2,
              "unit": "día", "unit_price": 100000, "tax_rate": 19}]
    opts = {"col_code": False, "show_signature": True, "extra_sections": [{"title": "Datos bancarios", "text": "Cuenta de ahorros"}]}
    qid, number = quotes.create_quote(cid, "2026-11-28", 30, 0, 19, items, {"pdf_options": opts})
    pdf = generate_quote_pdf(qid)
    assert Path(pdf).stat().st_size > 5000
    r = client.post("/preferencias", data={"valid_days": "15", "payment_terms": "Contado", "delivery_time": "",
                                          "warranty_terms": "", "exclusions": "", "pdf_options_json": "{}"},
                    follow_redirects=False)
    assert r.status_code == 303, r.status_code
print("Prueba rápida OK:", number)
