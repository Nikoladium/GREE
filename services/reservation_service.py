import json
from datetime import date, timedelta

from config.device_identity import get_pc_role
from services import background_sync_service, billing_service, reservation_rules
from services import catch_db_errors
from models import billing_repository, pending_modifications_repository, reservation_repository
from models.database import DEVICE_ID


def _get_pc_role():
    return get_pc_role()


def _requires_financial_approval(day_date, start_time, action):
    return reservation_rules.requires_financial_approval(
        day_date=day_date,
        start_time=start_time,
        role=_get_pc_role(),
        action=action,
    )


def _capture_price_snapshot(reservation, extras_rows, billing_rows=None):
    """Captura un snapshot de los campos que afectan al precio de una reserva existente."""
    extras = []
    for ex in extras_rows:
        extras.append({
            "extra_id": ex["extra_id"],
            "cantidad": ex["cantidad"],
            "precio_unitario": ex["precio_unitario_aplicado"],
            "nombre": ex["nombre"] if "nombre" in ex.keys() else "",
        })
    snapshot = {
        "pax": reservation["pax"],
        "evento_id": reservation["evento_id"],
        "evento_nombre": reservation["evento_nombre"] if "evento_nombre" in reservation.keys() else "",
        "extras": extras,
    }
    if billing_rows is not None:
        snapshot["billing_lines"] = [
            {
                "concepto": row["concepto"],
                "cantidad": row["cantidad"],
                "precio_unitario_aplicado": row["precio_unitario_aplicado"],
                "total": row["total"],
                "tipo_linea": row["tipo_linea"],
                "comentarios": row["comentarios"] or "",
            }
            for row in billing_rows
        ]
    return snapshot


def _capture_price_snapshot_from_new_data(
    pax, evento_id, event_type, selected_extras, billing_lines=None
):
    """Captura un snapshot de los nuevos valores tras la modificacion."""
    extras = []
    for ex in (selected_extras or []):
        extras.append({
            "extra_id": ex["id"],
            "cantidad": ex["cantidad"],
            "precio_unitario": ex["precio_unitario_aplicado"],
            "nombre": ex.get("nombre", ""),
        })
    snapshot = {
        "pax": pax,
        "evento_id": evento_id,
        "evento_nombre": event_type["nombre"] if event_type else "",
        "extras": extras,
    }
    if billing_lines is not None:
        snapshot["billing_lines"] = billing_lines
    return snapshot


def _calculate_total_price(snapshot, event_types=None, event_type=None):
    """Calcula el precio total a partir de un snapshot."""
    # Intentar obtener precio del evento
    precio_evento = 0.0
    if event_type:
        precio_evento = float(event_type["precio_sin_iva"])
    total = precio_evento * snapshot["pax"]
    for ex in snapshot.get("extras", []):
        total += float(ex["precio_unitario"]) * int(ex["cantidad"])
    return round(total, 2)


def _build_change_description(before, after):
    """Genera una descripcion legible de los cambios."""
    parts = []
    if before["pax"] != after["pax"]:
        parts.append(f"PAX: {before['pax']} → {after['pax']}")
    if before["evento_id"] != after["evento_id"]:
        parts.append(f"Cambio a {after.get('evento_nombre', after['evento_id'])}")
    # Compare extras
    before_extra_ids = {ex["extra_id"] for ex in before.get("extras", [])}
    after_extra_ids = {ex["extra_id"] for ex in after.get("extras", [])}
    added = after_extra_ids - before_extra_ids
    removed = before_extra_ids - after_extra_ids
    if added:
        parts.append("Extra añadido" if len(added) == 1 else "Extras añadidos")
    if removed:
        parts.append("Extra eliminado" if len(removed) == 1 else "Extras eliminados")
    # Check quantity changes in common extras
    before_extras_map = {ex["extra_id"]: ex for ex in before.get("extras", [])}
    after_extras_map = {ex["extra_id"]: ex for ex in after.get("extras", [])}
    for eid in before_extra_ids & after_extra_ids:
        if before_extras_map[eid]["cantidad"] != after_extras_map[eid]["cantidad"]:
            parts.append("Cantidad de extra modificada")
            break
    return " | ".join(parts) if parts else "Sin cambios de precio"


def _detect_change_type(before, after):
    """Detecta el tipo de cambio: pax, evento, extras, o multiple."""
    changes = []
    if before["pax"] != after["pax"]:
        changes.append("pax")
    if before["evento_id"] != after["evento_id"]:
        changes.append("evento")
    before_extras = {ex["extra_id"]: ex for ex in before.get("extras", [])}
    after_extras = {ex["extra_id"]: ex for ex in after.get("extras", [])}
    if before_extras != after_extras:
        changes.append("extras")
    if len(changes) > 1:
        return "multiple"
    return changes[0] if changes else ""


def _maybe_create_pending_modification(reservation_id, current_reservation, day_date, snapshot_before, snapshot_after):
    """Crea un registro de modificacion pendiente si hubo cambio de precio."""
    tipo_cambio = _detect_change_type(snapshot_before, snapshot_after)
    if not tipo_cambio:
        return  # No hubo cambio de precio, nada que hacer

    # Necesitamos el event_type para calcular precios
    event_types = reservation_repository.fetch_event_types()
    old_event = next((et for et in event_types if et["id"] == snapshot_before["evento_id"]), None)
    new_event = next((et for et in event_types if et["id"] == snapshot_after["evento_id"]), None)

    precio_anterior = _calculate_total_price(snapshot_before, event_type=old_event)
    precio_nuevo = _calculate_total_price(snapshot_after, event_type=new_event)

    descripcion = _build_change_description(snapshot_before, snapshot_after)

    fecha_reserva = day_date.isoformat() if isinstance(day_date, date) else str(day_date)

    # Obtener sync_id de la reserva
    reserva_sync_id = ""
    try:
        from models.database import get_connection
        conn = get_connection()
        row = conn.execute("SELECT sync_id FROM reservas WHERE id = ?", (reservation_id,)).fetchone()
        if row:
            reserva_sync_id = row["sync_id"] or ""
        conn.close()
    except Exception:
        pass

    from models.pending_modifications_repository import insert_pending_modification
    insert_pending_modification(
        reserva_id=reservation_id,
        reserva_sync_id=reserva_sync_id,
        fecha_reserva=fecha_reserva,
        tipo_cambio=tipo_cambio,
        descripcion=descripcion,
        valores_anteriores=snapshot_before,
        valores_nuevos=snapshot_after,
        precio_anterior=precio_anterior,
        precio_nuevo=precio_nuevo,
        dispositivo_origen=DEVICE_ID,
        rol_origen=_get_pc_role(),
    )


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
    if reservation_rules.is_outside_time_window(day_date):
        return {
            "ok": False,
            "message": "No se puede crear la reserva: la fecha esta fuera de plazo.",
        }

    approval_state = (
        "pendiente"
        if _requires_financial_approval(day_date, start_time, "creacion")
        else "confirmada"
    )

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
        estado_aprobacion=approval_state,
    )
    billing_lines = billing_service.build_facturacion_lines(
        event_type,
        result["pax"],
        result["selected_extras"],
    )
    if approval_state == "confirmada":
        billing_repository.replace_facturacion_for_reservation(
            reservation_id,
            department_code,
            billing_lines,
        )

    if approval_state == "pendiente":
        reservation = reservation_repository.fetch_reservation_detail(reservation_id)
        snapshot = _capture_price_snapshot_from_new_data(
            result["pax"], int(event_id), event_type, result["selected_extras"], billing_lines
        )
        reservation_date = reservation_rules.normalize_date(day_date)
        if reservation_date == date.today() + timedelta(days=1):
            description = "Nueva reserva con poca antelacion"
        else:
            description = "Nueva reserva retrospectiva"
        pending_modifications_repository.insert_pending_modification(
            reserva_id=reservation_id,
            reserva_sync_id=reservation["sync_id"],
            fecha_reserva=reservation_rules.normalize_date(day_date).isoformat(),
            tipo_cambio="creacion",
            descripcion=description,
            valores_anteriores={},
            valores_nuevos=snapshot,
            precio_anterior=0.0,
            precio_nuevo=_calculate_total_price(snapshot, event_type=event_type),
            dispositivo_origen=DEVICE_ID,
            rol_origen=_get_pc_role(),
        )

    background_sync_service.schedule_sync("create_reservation")
    return {
        "ok": True,
        "reservation_id": reservation_id,
        "estado_aprobacion": approval_state,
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
    current_reservation = reservation_repository.fetch_reservation_detail(reservation_id)
    if current_reservation is None:
        return {
            "ok": False,
            "message": "Reserva no encontrada.",
        }

    current_extras = reservation_repository.fetch_reservation_extras(reservation_id)
    current_billing = billing_repository.fetch_facturacion_for_reservation(reservation_id)
    snapshot_before = _capture_price_snapshot(
        current_reservation,
        current_extras,
        current_billing,
    )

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

    billing_lines = billing_service.build_facturacion_lines(
        event_type,
        result["pax"],
        result["selected_extras"],
    )
    snapshot_after = _capture_price_snapshot_from_new_data(
        result["pax"], int(event_id), event_type, result["selected_extras"], billing_lines
    )
    price_change_type = _detect_change_type(snapshot_before, snapshot_after)
    if price_change_type and reservation_rules.is_outside_time_window(
        current_reservation["fecha"]
    ):
        return {
            "ok": False,
            "message": "Los campos de precio no se pueden modificar: la reserva esta fuera de plazo.",
        }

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
    requires_approval = price_change_type and _requires_financial_approval(
        current_reservation["fecha"],
        current_reservation["hora_inicio"],
        "modificacion",
    )
    if requires_approval:
        _maybe_create_pending_modification(
            reservation_id, current_reservation, day_date,
            snapshot_before, snapshot_after
        )
    else:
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
    reservation = reservation_repository.fetch_reservation_detail(reservation_id)
    if reservation is None:
        return {
            "ok": False,
            "message": "Reserva no encontrada.",
        }
    if reservation_rules.is_outside_time_window(reservation["fecha"]):
        return {
            "ok": False,
            "message": "No se puede cancelar la reserva: la fecha esta fuera de plazo.",
        }

    if _requires_financial_approval(
        reservation["fecha"],
        reservation["hora_inicio"],
        "cancelacion",
    ):
        extras = reservation_repository.fetch_reservation_extras(reservation_id)
        snapshot = _capture_price_snapshot(reservation, extras)
        event_types = reservation_repository.fetch_event_types()
        event_type = next(
            (item for item in event_types if item["id"] == snapshot["evento_id"]),
            None,
        )
        pending_modifications_repository.insert_pending_modification(
            reserva_id=reservation_id,
            reserva_sync_id=reservation["sync_id"],
            fecha_reserva=reservation["fecha"],
            tipo_cambio="cancelacion",
            descripcion="Cancelacion de reserva",
            valores_anteriores=snapshot,
            valores_nuevos={},
            precio_anterior=_calculate_total_price(snapshot, event_type=event_type),
            precio_nuevo=0.0,
            dispositivo_origen=DEVICE_ID,
            rol_origen=_get_pc_role(),
        )
        background_sync_service.schedule_sync("request_cancel_reservation")
        return {
            "ok": True,
            "estado_aprobacion": "pendiente",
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

