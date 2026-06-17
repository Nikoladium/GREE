from services import background_sync_service, billing_service, reservation_rules
from services import catch_db_errors
from models import billing_repository, reservation_repository


def _load_reservation_catalogs(day_date):
    spaces = reservation_repository.fetch_spaces()
    event_types = reservation_repository.fetch_event_types()
    reservations = reservation_repository.fetch_day_reservations(day_date)
    responsibles = reservation_repository.fetch_responsibles()
    requesters = reservation_repository.fetch_requesters()
    return spaces, event_types, reservations, responsibles, requesters


def _find_by_id(items, item_id):
    return next((item for item in items if str(item["id"]) == str(item_id)), None)


def _prepare_reservation_context(day_date, space_id, event_id):
    spaces, event_types, reservations, responsibles, requesters = _load_reservation_catalogs(day_date)
    return (
        spaces,
        event_types,
        reservations,
        responsibles,
        requesters,
        _find_by_id(spaces, space_id),
        _find_by_id(event_types, event_id),
    )


def create_reservation(
    day_date,
    space_id,
    start_time,
    end_time,
    pax_value,
    department_code,
    responsible_code,
    requester_id,
    event_id,
    comments,
    intolerance_fields,
    extra_fields=None,
):
    spaces, event_types, reservations, responsibles, requesters, space, event_type = _prepare_reservation_context(
        day_date,
        space_id,
        event_id,
    )

    result = reservation_rules.validate_reservation(
        space=space,
        event_type=event_type,
        reservations=reservations,
        start_value=start_time,
        end_value=end_time,
        pax_value=pax_value,
        department_code=department_code,
        responsible_code=responsible_code,
        requester_id=requester_id,
        event_id=event_id,
        responsibles=responsibles,
        requesters=requesters,
        intolerance_fields=intolerance_fields,
        extra_fields=extra_fields,
    )
    if not result["ok"]:
        return result

    reservation_id = reservation_repository.insert_reservation(
        day_date=day_date,
        space_id=space_id,
        start_time=start_time,
        end_time=end_time,
        pax=result["pax"],
        department_code=department_code,
        responsible_code=responsible_code,
        requester_id=result["requester_id"],
        event_id=int(event_id),
        comments=comments,
        intolerance_counts=result["intolerance_counts"],
        selected_extras=result["selected_extras"],
    )
    billing_lines = billing_service.build_facturacion_lines(
        event_type,
        result["pax"],
        result["selected_extras"],
    )
    billing_repository.replace_facturacion_for_reservation(
        reservation_id,
        department_code,
        billing_lines,
    )
    background_sync_service.schedule_sync("create_reservation")
    return {
        "ok": True,
        "reservation_id": reservation_id,
    }


@catch_db_errors()
def get_reservation_detail(reservation_id):
    reservation = reservation_repository.fetch_reservation_detail(reservation_id)
    if reservation is None:
        return {
            "ok": False,
            "message": "Reserva no encontrada.",
        }
    return {
        "ok": True,
        "reservation": reservation,
        "intolerances": reservation_repository.fetch_reservation_intolerances(reservation_id),
        "extras": reservation_repository.fetch_reservation_extras(reservation_id),
    }


def update_reservation(
    reservation_id,
    day_date,
    space_id,
    start_time,
    end_time,
    pax_value,
    department_code,
    responsible_code,
    requester_id,
    event_id,
    comments,
    intolerance_fields,
    extra_fields=None,
):
    if reservation_repository.fetch_reservation_detail(reservation_id) is None:
        return {
            "ok": False,
            "message": "Reserva no encontrada.",
        }

    spaces, event_types, reservations, responsibles, requesters, space, event_type = _prepare_reservation_context(
        day_date,
        space_id,
        event_id,
    )

    result = reservation_rules.validate_reservation(
        space=space,
        event_type=event_type,
        reservations=reservations,
        start_value=start_time,
        end_value=end_time,
        pax_value=pax_value,
        department_code=department_code,
        responsible_code=responsible_code,
        requester_id=requester_id,
        event_id=event_id,
        responsibles=responsibles,
        requesters=requesters,
        intolerance_fields=intolerance_fields,
        extra_fields=extra_fields,
        ignore_reservation_id=int(reservation_id),
    )
    if not result["ok"]:
        return result

    reservation_repository.update_reservation(
        reservation_id=reservation_id,
        day_date=day_date,
        space_id=space_id,
        start_time=start_time,
        end_time=end_time,
        pax=result["pax"],
        department_code=department_code,
        responsible_code=responsible_code,
        requester_id=result["requester_id"],
        event_id=int(event_id),
        comments=comments,
        intolerance_counts=result["intolerance_counts"],
        selected_extras=result["selected_extras"],
    )
    billing_lines = billing_service.build_facturacion_lines(
        event_type,
        result["pax"],
        result["selected_extras"],
    )
    billing_repository.replace_facturacion_for_reservation(
        reservation_id,
        department_code,
        billing_lines,
    )
    background_sync_service.schedule_sync("update_reservation")
    return {
        "ok": True,
        "reservation_id": reservation_id,
    }


@catch_db_errors()
def cancel_reservation(reservation_id):
    if reservation_repository.fetch_reservation_detail(reservation_id) is None:
        return {
            "ok": False,
            "message": "Reserva no encontrada.",
        }
    reservation_repository.delete_reservation(reservation_id)
    background_sync_service.schedule_sync("cancel_reservation")
    return {
        "ok": True,
    }


@catch_db_errors()
def reschedule_reservation(reservation_id, day_date, space_id, start_minutes, duration_minutes):
    # 1. Fetch current reservations
    reservations = reservation_repository.fetch_day_reservations(day_date)
    
    # 2. Check conflicts
    conflict = reservation_rules.has_reservation_conflict(
        reservations,
        space_id,
        start_minutes,
        start_minutes + duration_minutes,
        ignore_reservation_id=reservation_id
    )
    
    if conflict:
        return {
            "ok": False,
            "message": "Conflicto de horario: el espacio está ocupado o en reacondicionamiento."
        }
        
    # 3. Format times
    start_time_str = f"{start_minutes // 60:02d}:{start_minutes % 60:02d}"
    end_time_str = f"{(start_minutes + duration_minutes) // 60:02d}:{(start_minutes + duration_minutes) % 60:02d}"
    
    # 4. Update in repository
    reservation_repository.reschedule_reservation(
        reservation_id=reservation_id,
        space_id=space_id,
        start_time=start_time_str,
        end_time=end_time_str
    )
    
    background_sync_service.schedule_sync("reschedule_reservation")
    return {"ok": True}

