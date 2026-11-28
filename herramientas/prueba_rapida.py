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
    for size in ("grande", "muy_grande"):
        q2, _ = quotes.create_quote(cid, "2026-11-28", 30, 0, 19, items, {"pdf_options": {"font_size": size}})
        assert Path(generate_quote_pdf(q2)).stat().st_size > 5000
    assert client.get(f"/cotizaciones/{qid}").status_code == 200
    r = client.post("/preferencias", data={"valid_days": "15", "payment_terms": "Contado", "delivery_time": "",
                                          "warranty_terms": "", "exclusions": "", "pdf_options_json": "{}"},
                    follow_redirects=False)
    assert r.status_code == 303, r.status_code
    ejemplos = Path(__file__).resolve().parent.parent / "data" / "data_testing"
    for archivo, tipo in (("1_Servicios_ejemplo.xlsx", "servicios"), ("2_Productos_ejemplo.xlsx", "productos"),
                          ("3_Clientes_ejemplo.xlsx", "clientes")):
        with open(ejemplos / archivo, "rb") as fh:
            r = client.post(f"/datos/{tipo}/importar", files={"file": (archivo, fh.read())},
                            data={"mode": "actualizar"}, follow_redirects=False)
        assert r.status_code == 303 and "importado=" in r.headers["location"], (archivo, r.headers.get("location"))
        print(archivo, "->", r.headers["location"])
    serv = catalog_service.services()[0]
    assert client.get(f"/servicios/{serv['id']}/editar").status_code == 200
    r = client.post(f"/servicios/{serv['id']}/editar", data={"code": serv["code"], "name": "Servicio editado",
                    "description": "", "unit": "visita", "price": "123456"}, follow_redirects=False)
    assert r.status_code == 303 and "editado=" in r.headers["location"], r.headers.get("location")
    assert catalog_service.get_service(serv["id"])["price"] == 123456
    prod = catalog_service.products()[0]
    assert client.get(f"/inventario/{prod['id']}/editar").status_code == 200
    r = client.post(f"/inventario/{prod['id']}/quitar", follow_redirects=False)
    assert r.status_code == 303 and catalog_service.get_product(prod["id"]) is None
    # 2.5: unidades, listas rápidas, clientes, tratamiento de datos y ejemplos descargables
    import json as _json
    from app.services import settings_service as ss
    rows = [{"old": u, "new": u} for u in ss.get_units("servicio")] + [{"old": "", "new": "semana"}]
    r = client.post("/unidades/servicio", data={"units_json": _json.dumps(rows)}, follow_redirects=False)
    assert r.status_code == 303 and "unidades_ok" in r.headers["location"], r.headers.get("location")
    assert "semana" in ss.get_units("servicio")
    r = client.post("/listas/payment_terms", data={"text": "Contado"})
    assert r.status_code == 200 and "Contado" in r.json()["items"]
    assert client.get(f"/clientes/{cid}/editar").status_code == 200
    r = client.post(f"/clientes/{cid}/editar", data={"name": "Cliente editado", "client_type": "Jurídica"}, follow_redirects=False)
    assert r.status_code == 303 and catalog_service.get_client(cid)["client_type"] == "Jurídica"
    for f in ("1_Servicios_ejemplo.xlsx", "2_Productos_ejemplo.xlsx", "3_Clientes_ejemplo.xlsx"):
        assert client.get(f"/static/ejemplos/{f}").status_code == 200, f
    assert client.get("/preferencias").status_code == 200
    # 2.6: exento de IVA y tarifas rápidas
    q3, _ = quotes.create_quote(cid, "2026-11-28", 30, 0, 19, items, {}, "exento")
    assert quotes.get_quote(q3)[0]["tax_amount"] == 0
    assert Path(generate_quote_pdf(q3)).stat().st_size > 5000
    r = client.post("/tarifas", data={"name": "IVA 8%", "rate": "8"})
    assert r.status_code == 200 and any(t["rate"] == 8 for t in r.json()["items"])
    for tipo in ("productos", "servicios", "clientes"):
        assert client.get(f"/datos/{tipo}/plantilla").status_code == 200
print("Prueba rápida OK:", number)
