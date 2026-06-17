from models import event_repository
from services import catch_db_errors


@catch_db_errors(default_return=[])
def list_categories():
    return event_repository.fetch_categories()


@catch_db_errors(default_return=[])
def list_events(category=None, active_only=True):
    return event_repository.fetch_events(
        category=category,
        active_only=active_only,
    )


@catch_db_errors()
def get_event_detail(event_id, include_internal_notes=True):
    event = event_repository.fetch_event_detail(event_id)
    if event is None:
        return {
            "ok": False,
            "message": "Oferta gastronomica no encontrada.",
        }

    components = event_repository.fetch_event_components(
        event_id,
        include_internal_notes=include_internal_notes,
    )
    extras = event_repository.fetch_event_extras(event_id)
    components_by_group = {}
    for component in components:
        components_by_group.setdefault(component["grupo"], []).append(component)

    return {
        "ok": True,
        "event": event,
        "components": components,
        "components_by_group": components_by_group,
        "extras": extras,
    }
