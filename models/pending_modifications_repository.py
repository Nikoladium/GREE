"""CRUD para la tabla modificaciones_pendientes."""

import json
from datetime import datetime

from models import billing_repository, reservation_repository
from models.database import DEVICE_ID, new_sync_id, utc_now_sql, with_db_session


@with_db_session
def insert_pending_modification(
    conn,
    reserva_id,
    reserva_sync_id,
    fecha_reserva,
    tipo_cambio,
    descripcion,
    valores_anteriores,
    valores_nuevos,
    precio_anterior,
    precio_nuevo,
    dispositivo_origen,
    rol_origen,
):
    """Crea una modificacion y marca como obsoleta la pendiente anterior."""
    diferencia = round(precio_nuevo - precio_anterior, 2)
    now_iso = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")

    # Check if there's already a pending modification for this reservation
    existing = conn.execute(
        """SELECT id FROM modificaciones_pendientes
           WHERE reserva_id = ? AND estado = 'pendiente' AND deleted_at IS NULL""",
        (reserva_id,)
    ).fetchone()

    if existing:
        # Conservar el historial y marcar la pendiente anterior como obsoleta.
        conn.execute(
            f"""UPDATE modificaciones_pendientes SET
                estado = 'obsoleta',
                updated_at = {utc_now_sql()},
                source_device_id = ?
            WHERE id = ?""",
            (DEVICE_ID, existing["id"])
        )

    # Insert new pending modification
    cursor = conn.execute(
        f"""INSERT INTO modificaciones_pendientes (
            reserva_id, reserva_sync_id, fecha_reserva,
            tipo_cambio, descripcion,
            valores_anteriores, valores_nuevos,
            precio_anterior, precio_nuevo, diferencia_precio,
            estado, dispositivo_origen, rol_origen, fecha_modificacion,
            sync_id, created_at, updated_at, source_device_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pendiente', ?, ?, ?, ?, {utc_now_sql()}, {utc_now_sql()}, ?)""",
        (reserva_id, reserva_sync_id, fecha_reserva,
         tipo_cambio, descripcion,
         json.dumps(valores_anteriores, ensure_ascii=False),
         json.dumps(valores_nuevos, ensure_ascii=False),
         precio_anterior, precio_nuevo, diferencia,
         dispositivo_origen, rol_origen, now_iso,
         new_sync_id(), DEVICE_ID)
    )
    return cursor.lastrowid


@with_db_session
def fetch_pending_for_other_role(conn, my_role):
    """Obtiene las modificaciones pendientes creadas por el OTRO rol."""
    rows = conn.execute(
        """SELECT mp.*, r.hora_inicio, r.hora_fin, r.pax AS reserva_pax,
                  COALESCE(
                      NULLIF(json_extract(mp.valores_nuevos, '$.evento_nombre'), ''),
                      NULLIF(json_extract(mp.valores_anteriores, '$.evento_nombre'), ''),
                      'Evento sin nombre'
                  ) AS evento_nombre_modificacion,
                  e.nombre AS espacio_nombre,
                  d.nombre AS departamento_nombre,
                  resp.nombre AS responsable_nombre
           FROM modificaciones_pendientes mp
           JOIN reservas r ON r.id = mp.reserva_id
           LEFT JOIN espacios e ON e.id = r.espacio_id
           LEFT JOIN departamentos d ON d.codigo = r.departamento_codigo
           LEFT JOIN responsables resp ON resp.codigo = r.responsable_codigo
           WHERE mp.estado = 'pendiente'
             AND mp.rol_origen != ?
             AND mp.deleted_at IS NULL
             AND r.deleted_at IS NULL
           ORDER BY mp.fecha_modificacion DESC""",
        (my_role,)
    ).fetchall()
    return rows


@with_db_session
def fetch_pending_count_for_other_role(conn, my_role):
    """Cuenta las modificaciones pendientes del otro rol."""
    row = conn.execute(
        """SELECT COUNT(*) AS cnt FROM modificaciones_pendientes
           WHERE estado = 'pendiente' AND rol_origen != ?
             AND deleted_at IS NULL""",
        (my_role,)
    ).fetchone()
    return row["cnt"] if row else 0


@with_db_session
def approve_modification(conn, modification_id, device_id, role):
    """Marca una modificacion como aprobada."""
    modification = conn.execute(
        """SELECT reserva_id, tipo_cambio, valores_nuevos
           FROM modificaciones_pendientes
           WHERE id = ? AND estado = 'pendiente' AND deleted_at IS NULL
             AND rol_origen != ?""",
        (modification_id, role),
    ).fetchone()
    if modification is None:
        return False

    if modification["tipo_cambio"] == "creacion":
        conn.execute(
            f"""UPDATE reservas SET
                estado_aprobacion = 'confirmada',
                updated_at = {utc_now_sql()},
                source_device_id = ?
            WHERE id = ? AND deleted_at IS NULL""",
            (DEVICE_ID, modification["reserva_id"]),
        )
    elif modification["tipo_cambio"] == "cancelacion":
        reservation_repository.delete_reservation_in_session(
            conn,
            modification["reserva_id"],
            obsolete_pending=False,
        )

    if modification["tipo_cambio"] != "cancelacion":
        new_values = json.loads(modification["valores_nuevos"] or "{}")
        billing_lines = new_values.get("billing_lines")
        if billing_lines is not None:
            reservation = conn.execute(
                "SELECT departamento_codigo FROM reservas WHERE id = ?",
                (modification["reserva_id"],),
            ).fetchone()
            if reservation is not None:
                billing_repository.replace_facturacion_in_session(
                    conn,
                    modification["reserva_id"],
                    reservation["departamento_codigo"],
                    billing_lines,
                )

    now_iso = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")
    conn.execute(
        f"""UPDATE modificaciones_pendientes SET
            estado = 'aprobada',
            dispositivo_resolucion = ?,
            rol_resolucion = ?,
            fecha_resolucion = ?,
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE id = ? AND estado = 'pendiente'""",
        (device_id, role, now_iso, DEVICE_ID, modification_id)
    )
    return True


@with_db_session
def postpone_modification(conn, modification_id, role):
    """Mantiene una modificacion como pendiente (solo actualiza updated_at para sync)."""
    cursor = conn.execute(
        f"""UPDATE modificaciones_pendientes SET
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE id = ? AND estado = 'pendiente' AND rol_origen != ?""",
        (DEVICE_ID, modification_id, role)
    )
    return cursor.rowcount > 0


@with_db_session
def reject_modification(conn, modification_id, device_id, role):
    """Revierte la reserva a sus valores anteriores y marca el cambio como rechazado."""
    modification = conn.execute(
        """SELECT reserva_id, reserva_sync_id, tipo_cambio, valores_anteriores
           FROM modificaciones_pendientes
           WHERE id = ? AND estado = 'pendiente' AND deleted_at IS NULL
             AND rol_origen != ?""",
        (modification_id, role),
    ).fetchone()
    if modification is None:
        return False

    previous_values = json.loads(modification["valores_anteriores"])
    reservation_id = modification["reserva_id"]
    reservation_sync_id = modification["reserva_sync_id"]

    if modification["tipo_cambio"] == "creacion":
        reservation_repository.delete_reservation_in_session(
            conn,
            reservation_id,
            obsolete_pending=False,
        )
    elif modification["tipo_cambio"] != "cancelacion":
        conn.execute(
            f"""UPDATE reservas SET
                pax = ?,
                evento_id = ?,
                updated_at = {utc_now_sql()},
                source_device_id = ?
            WHERE id = ? AND deleted_at IS NULL""",
            (
                previous_values["pax"],
                previous_values["evento_id"],
                DEVICE_ID,
                reservation_id,
            ),
        )

    if modification["tipo_cambio"] != "creacion" and "extras" in previous_values:
        # Se conservan como tombstones para propagar las eliminaciones a Turso.
        conn.execute(
            f"""UPDATE reserva_evento_extras SET
                deleted_at = {utc_now_sql()},
                updated_at = {utc_now_sql()},
                source_device_id = ?
            WHERE reserva_id = ? AND deleted_at IS NULL""",
            (DEVICE_ID, reservation_id),
        )

        conn.executemany(
            """INSERT INTO reserva_evento_extras (
                reserva_id, reserva_sync_id, extra_id, cantidad,
                precio_unitario_aplicado, sync_id, created_at, updated_at,
                source_device_id
            )
            VALUES (?, ?, ?, ?, ?, ?,
                    strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                    strftime('%Y-%m-%dT%H:%M:%fZ','now'), ?)
            ON CONFLICT(reserva_id, extra_id) DO UPDATE SET
                reserva_sync_id = excluded.reserva_sync_id,
                cantidad = excluded.cantidad,
                precio_unitario_aplicado = excluded.precio_unitario_aplicado,
                deleted_at = NULL,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                source_device_id = excluded.source_device_id""",
            [
                (
                    reservation_id,
                    reservation_sync_id,
                    extra["extra_id"],
                    extra["cantidad"],
                    extra["precio_unitario"],
                    new_sync_id(),
                    DEVICE_ID,
                )
                for extra in previous_values["extras"]
            ],
        )

    if (
        modification["tipo_cambio"] not in ("creacion", "cancelacion")
        and "billing_lines" in previous_values
    ):
        reservation = conn.execute(
            "SELECT departamento_codigo FROM reservas WHERE id = ?",
            (reservation_id,),
        ).fetchone()
        billing_repository.replace_facturacion_in_session(
            conn,
            reservation_id,
            reservation["departamento_codigo"],
            previous_values["billing_lines"],
        )

    now_iso = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")
    conn.execute(
        f"""UPDATE modificaciones_pendientes SET
            estado = 'rechazada',
            dispositivo_resolucion = ?,
            rol_resolucion = ?,
            fecha_resolucion = ?,
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE id = ?""",
        (device_id, role, now_iso, DEVICE_ID, modification_id)
    )
    return True


@with_db_session
def fetch_modification_detail(conn, modification_id):
    """Obtiene el detalle completo de una modificacion."""
    row = conn.execute(
        """SELECT * FROM modificaciones_pendientes WHERE id = ? AND deleted_at IS NULL""",
        (modification_id,)
    ).fetchone()
    return row


@with_db_session
def fetch_history(conn, date_from=None, date_to=None, estado=None, departamento=None):
    """Obtiene el historial de modificaciones con filtros opcionales."""
    query = """SELECT mp.*, r.hora_inicio, r.hora_fin,
                      COALESCE(
                          NULLIF(json_extract(mp.valores_nuevos, '$.evento_nombre'), ''),
                          NULLIF(json_extract(mp.valores_anteriores, '$.evento_nombre'), ''),
                          'Evento sin nombre'
                      ) AS evento_nombre_modificacion,
                      e.nombre AS espacio_nombre,
                      d.nombre AS departamento_nombre,
                      resp.nombre AS responsable_nombre
               FROM modificaciones_pendientes mp
               JOIN reservas r ON r.id = mp.reserva_id
               LEFT JOIN espacios e ON e.id = r.espacio_id
               LEFT JOIN departamentos d ON d.codigo = r.departamento_codigo
               LEFT JOIN responsables resp ON resp.codigo = r.responsable_codigo
               WHERE mp.deleted_at IS NULL
                 AND mp.estado IN ('pendiente', 'aprobada', 'rechazada')"""
    params = []

    if date_from:
        query += " AND mp.fecha_reserva >= ?"
        params.append(date_from)
    if date_to:
        query += " AND mp.fecha_reserva <= ?"
        params.append(date_to)
    if estado and estado != "todos":
        query += " AND mp.estado = ?"
        params.append(estado)
    if departamento and departamento != "todos":
        query += " AND r.departamento_codigo = ?"
        params.append(departamento)

    query += " ORDER BY mp.fecha_modificacion DESC"
    return conn.execute(query, params).fetchall()


@with_db_session
def fetch_pending_reservation_ids(conn):
    """Obtiene los IDs de reservas que tienen modificaciones pendientes."""
    rows = conn.execute(
        """SELECT DISTINCT reserva_id FROM modificaciones_pendientes
           WHERE estado = 'pendiente' AND deleted_at IS NULL"""
    ).fetchall()
    return {row["reserva_id"] for row in rows}
