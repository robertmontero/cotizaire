from app.database import connection
from pydantic import ValidationError
from app.models.catalog import ClientInput, ProductInput, ServiceInput
from app.repositories import catalog_repository as repo

class DuplicateRecordError(Exception):
    pass

def clients():
    return repo.list_clients()

def products():
    return repo.list_products()

def services():
    return repo.list_services()

def create_client(data):
    validated = ClientInput.model_validate(data).model_dump()
    try:
        return repo.create_client(validated)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise DuplicateRecordError("El cliente ya existe.") from exc
        raise

def _assign_code(validated, table):
    code = repo.normalize_code(validated.get("code"))
    with connection() as con:
        if not code:
            code = repo._next_code_in_connection(con)
        other = repo.code_owner(con, code, table)
    if other:
        raise DuplicateRecordError(f"El código {code} ya está usado en {'productos' if other == 'products' else 'servicios'}.")
    validated["code"] = code
    return validated


def create_product(data):
    validated = ProductInput.model_validate(data).model_dump()
    validated["category"] = "Producto"
    _assign_code(validated, "products")
    try:
        return repo.create_product(validated)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise DuplicateRecordError(f"El código {validated['code']} ya existe.") from exc
        raise

def create_service(data):
    validated = ServiceInput.model_validate(data).model_dump()
    _assign_code(validated, "services")
    try:
        return repo.create_service(validated)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise DuplicateRecordError(f"El código {validated['code']} ya existe.") from exc
        raise


def get_product(product_id):
    return repo.get_product(product_id)


def get_service(service_id):
    return repo.get_service(service_id)


def _check_code_for_update(validated, table, row_id):
    code = repo.normalize_code(validated.get("code"))
    with connection() as con:
        if not code:
            row = con.execute(f"SELECT code FROM {table} WHERE id=?", (int(row_id),)).fetchone()
            code = row[0] if row else repo._next_code_in_connection(con)
        other = repo.code_in_use(con, code, table, row_id)
    if other:
        raise DuplicateRecordError(f"El código {code} ya está usado en {'productos' if other == 'products' else 'servicios'}.")
    validated["code"] = code
    return validated


def update_product(product_id, data):
    validated = ProductInput.model_validate(data).model_dump()
    _check_code_for_update(validated, "products", product_id)
    repo.update_product(product_id, validated)


def update_service(service_id, data):
    validated = ServiceInput.model_validate(data).model_dump()
    _check_code_for_update(validated, "services", service_id)
    repo.update_service(service_id, validated)


def remove_product(product_id):
    repo.deactivate("products", product_id)


def remove_service(service_id):
    repo.deactivate("services", service_id)


def get_client(client_id):
    return repo.get_client(client_id)


def update_client(client_id, data):
    validated = ClientInput.model_validate(data).model_dump()
    repo.update_client(client_id, validated)
