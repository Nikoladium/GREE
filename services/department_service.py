from services import background_sync_service
from services import catch_db_errors
from models import department_repository


def _clean_optional(value):
    if value is None:
        return None
    value = value.strip()
    return value or None


@catch_db_errors(default_return=[])
def list_departments():
    return department_repository.fetch_departments()


@catch_db_errors()
def get_department_detail(department_code):
    department, responsibles, requesters = department_repository.fetch_department_detail(department_code)
    if department is None:
        return {
            "ok": False,
            "message": "Departamento no encontrado.",
        }
    return {
        "ok": True,
        "department": department,
        "responsibles": responsibles,
        "requesters": requesters,
    }


@catch_db_errors()
def save_department(department_code, name, description, comments):
    if not department_code:
        return {"ok": False, "message": "Departamento no encontrado."}
    if not name or not name.strip():
        return {"ok": False, "message": "El nombre del departamento es obligatorio."}

    department_repository.update_department(
        department_code,
        name.strip(),
        description.strip() if description else "",
        comments.strip() if comments else "",
    )
    background_sync_service.schedule_sync("update_department")
    return {"ok": True}


@catch_db_errors()
def add_requester(department_code, name, email=None, phone=None, comments=None):
    if not department_code:
        return {"ok": False, "message": "Selecciona un departamento."}
    if not name or not name.strip():
        return {"ok": False, "message": "El nombre del solicitante es obligatorio."}

    person_id = department_repository.add_requester(
        department_code,
        name.strip(),
        _clean_optional(email),
        _clean_optional(phone),
        _clean_optional(comments),
    )
    background_sync_service.schedule_sync("add_requester")
    return {"ok": True, "person_id": person_id}


@catch_db_errors()
def remove_requester(relation_id):
    if not relation_id:
        return {"ok": False, "message": "Solicitante no encontrado."}
    department_repository.deactivate_requester(relation_id)
    background_sync_service.schedule_sync("remove_requester")
    return {"ok": True}
