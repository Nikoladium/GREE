from datetime import date, datetime, timedelta

from utils.row_utils import as_dict, row_value

OPENING_MINUTES = 8 * 60
CLOSING_MINUTES = 22 * 60
CLEANUP_MINUTES = 60


def normalize_date(value):
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def earliest_allowed_date(today=None):
    """Primer dia permitido: lunes de la semana anterior."""
    today = today or date.today()
    return today - timedelta(days=today.weekday() + 7)


def is_outside_time_window(day_date, today=None):
    return normalize_date(day_date) < earliest_allowed_date(today)


def requires_financial_approval(
    day_date,
    start_time,
    role,
    action,
    today=None,
    current_minutes=None,
):
    """Decide si una accion economica debe aprobarla el otro equipo."""
    today = today or date.today()
    reservation_date = normalize_date(day_date)

    if action == "creacion" and role == "admin_cafeteria":
        if reservation_date == today - timedelta(days=1):
            return False

    if reservation_date < today:
        return True
    if reservation_date > today:
        return (
            action == "creacion"
            and reservation_date == today + timedelta(days=1)
            and role != "admin_cafeteria"
        )

    if current_minutes is None:
        now = datetime.now()
        current_minutes = now.hour * 60 + now.minute
    return parse_time_to_minutes(start_time) < current_minutes


def parse_time_to_minutes(value):
    hour, minute = str(value).split(":")[:2]
    return int(hour) * 60 + int(minute)


def is_slot_busy(reservations, space_id, slot_start, slot_end):
    return find_slot_reservation(reservations, space_id, slot_start, slot_end) is not None


def find_slot_reservation(reservations, space_id, slot_start, slot_end):
    for reservation in reservations:
        if reservation["espacio_id"] != space_id:
            continue
        reservation_start = parse_time_to_minutes(reservation["hora_inicio"])
        reservation_end = parse_time_to_minutes(reservation["hora_fin"])
        reservation_end_with_cleanup = reservation_end + CLEANUP_MINUTES
        if slot_start < reservation_end and slot_end > reservation_start:
            return {
                "reservation": reservation,
                "phase": "event",
            }
        if slot_start < reservation_end_with_cleanup and slot_end > reservation_end:
            return {
                "reservation": reservation,
                "phase": "cleanup",
            }
    return None


def has_reservation_conflict(reservations, space_id, start_minutes, end_minutes, ignore_reservation_id=None):
    new_end_with_cleanup = end_minutes + CLEANUP_MINUTES
    for reservation in reservations:
        if ignore_reservation_id is not None and reservation["id"] == ignore_reservation_id:
            continue
        if reservation["espacio_id"] != space_id:
            continue
        reservation_start = parse_time_to_minutes(reservation["hora_inicio"])
        reservation_end_with_cleanup = parse_time_to_minutes(reservation["hora_fin"]) + CLEANUP_MINUTES
        if start_minutes < reservation_end_with_cleanup and new_end_with_cleanup > reservation_start:
            return True
    return False


def get_capacity_for_event(space, event_type):
    if event_type["tipo_aforo"] == "menu":
        return space["max_pax_menu"], "sentado"
    return space["max_pax_coctel"], "de pie"


def parse_positive_int(value, field_name):
    try:
        parsed = int((value or "").strip())
    except ValueError:
        return None, f"{field_name} debe ser un numero entero."
    if parsed <= 0:
        return None, f"{field_name} debe ser mayor que cero."
    return parsed, None


def parse_intolerance_counts(intolerance_fields):
    """Parsea intolerancias desde una lista de DTOs simples:
    expectativa: intolerance_fields = [ { 'id': <id>, 'value': <str|int> }, ... ]
    """
    intolerance_counts = []
    for item in intolerance_fields or []:
        intolerance_id = item.get("id")
        raw_value = item.get("value")
        value = (str(raw_value) if raw_value is not None else "").strip()
        if not value:
            continue
        try:
            intolerance_pax = int(value)
        except ValueError:
            return None, "Las cantidades de intolerancias deben ser numeros enteros."
        if intolerance_pax < 0:
            return None, "Las cantidades de intolerancias no pueden ser negativas."
        if intolerance_pax > 0:
            intolerance_counts.append((int(intolerance_id), intolerance_pax))
    return intolerance_counts, None


def parse_selected_extras(extra_fields, event_id, pax=1):
    """Parsea extras desde una lista de DTOs simples:
    expectativa: extra_fields = [ { 'extra': <dict>, 'value': <any> }, ... ]
    cantidad = pax cuando el extra es por pax (aplica_por_pax).
    """
    selected_extras = []
    if not extra_fields:
        return selected_extras, None

    try:
        parsed_event_id = int(event_id)
    except (TypeError, ValueError):
        return None, "Servicio no encontrado."

    for item in extra_fields:
        extra = as_dict(item.get("extra") if isinstance(item, dict) else item[0])
        value = item.get("value") if isinstance(item, dict) else item[1].value
        if not value:
            continue
        try:
            extra_event_id = int(row_value(extra, "evento_id"))
        except (TypeError, ValueError):
            return None, "Servicio no encontrado."
        if extra_event_id != parsed_event_id:
            return None, "Hay extras seleccionados que no pertenecen al servicio elegido."
        applies_per_pax = bool(row_value(extra, "aplica_por_pax", 1))
        quantity = pax if applies_per_pax else 1
        selected_extras.append(
            {
                "id": extra["id"],
                "nombre": row_value(extra, "nombre", "Extra"),
                "codigo": row_value(extra, "codigo"),
                "cantidad": quantity,
                "precio_unitario_aplicado": extra["precio_sin_iva"],
                "aplica_por_pax": applies_per_pax,
            }
        )
    return selected_extras, None


def validate_reservation(
    space,
    event_type,
    reservations,
    start_value,
    end_value,
    pax_value,
    department_code,
    responsible_code,
    requester_id,
    event_id,
    responsibles,
    requesters,
    intolerance_fields,
    extra_fields=None,
    ignore_reservation_id=None,
):
    if space is None:
        return {"ok": False, "message": "Espacio no encontrado."}
    if event_type is None:
        return {"ok": False, "message": "Tipo de servicio no encontrado."}

    try:
        start_minutes = parse_time_to_minutes(start_value)
        end_minutes = parse_time_to_minutes(end_value)
    except ValueError:
        return {"ok": False, "message": "Revisa las horas seleccionadas."}

    pax, error = parse_positive_int(pax_value, "Pax")
    if error:
        return {"ok": False, "message": error}

    if end_minutes <= start_minutes:
        return {"ok": False, "message": "La hora de fin debe ser posterior a la hora de inicio."}
    if start_minutes < OPENING_MINUTES or end_minutes > CLOSING_MINUTES:
        return {"ok": False, "message": "La reserva debe estar entre las 08:00 y las 22:00."}
    if not department_code or not responsible_code or not event_id:
        return {"ok": False, "message": "Departamento, responsable y servicio son obligatorios."}

    responsible_belongs_to_department = any(
        item["codigo"] == responsible_code and item["departamento_codigo"] == department_code
        for item in responsibles
    )
    if not responsible_belongs_to_department:
        return {"ok": False, "message": "El responsable no pertenece al departamento seleccionado."}

    parsed_requester_id = None
    if requester_id:
        try:
            parsed_requester_id = int(requester_id)
        except (TypeError, ValueError):
            return {"ok": False, "message": "Solicitante no valido."}

        requester_belongs_to_department = any(
            int(item["persona_id"]) == parsed_requester_id and item["departamento_codigo"] == department_code
            for item in requesters
        )
        if not requester_belongs_to_department:
            return {"ok": False, "message": "El solicitante no esta autorizado para ese departamento."}

    capacity, capacity_mode = get_capacity_for_event(space, event_type)
    if pax > capacity:
        return {
            "ok": False,
            "message": f"{space['nombre']} admite maximo {capacity} pax para servicio {capacity_mode}.",
        }

    intolerance_counts, error = parse_intolerance_counts(intolerance_fields)
    if error:
        return {"ok": False, "message": error}
    for _intolerance_id, intolerance_pax in intolerance_counts:
        if intolerance_pax > pax:
            return {
                "ok": False,
                "message": "Ninguna intolerancia puede tener mas pax que el total de la reserva.",
            }

    selected_extras, error = parse_selected_extras(extra_fields, event_id, pax=pax)
    if error:
        return {"ok": False, "message": error}

    if has_reservation_conflict(
        reservations,
        space["id"],
        start_minutes,
        end_minutes,
        ignore_reservation_id=ignore_reservation_id,
    ):
        return {
            "ok": False,
            "message": "Ese espacio no esta disponible en esa franja o en la hora posterior.",
        }

    return {
        "ok": True,
        "pax": pax,
        "requester_id": parsed_requester_id,
        "intolerance_counts": intolerance_counts,
        "selected_extras": selected_extras,
    }
