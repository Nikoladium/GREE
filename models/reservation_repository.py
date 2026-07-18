from datetime import date

from models.database import DEVICE_ID, new_sync_id, utc_now_sql, with_db_session


@with_db_session
def fetch_day_reservation_summary(conn, day_date):
    row = conn.execute(
        """
        SELECT COUNT(*) AS reservas_count, COALESCE(SUM(pax), 0) AS pax_total
        FROM reservas
        WHERE fecha = ?
          AND deleted_at IS NULL
        """,
        (day_date.isoformat(),)
    ).fetchone()
    return row["reservas_count"], row["pax_total"]


@with_db_session
def fetch_month_reservation_summaries(conn, year, month):
    import calendar as cal_module
    first_day = date(year, month, 1)
    last_day = date(year, month, cal_module.monthrange(year, month)[1])
    rows = conn.execute(
        """
        SELECT fecha, COUNT(*) AS reservas_count, COALESCE(SUM(pax), 0) AS pax_total
        FROM reservas
        WHERE fecha >= ? AND fecha <= ?
          AND deleted_at IS NULL
        GROUP BY fecha
        """,
        (first_day.isoformat(), last_day.isoformat()),
    ).fetchall()
    return {row["fecha"]: (row["reservas_count"], row["pax_total"]) for row in rows}


@with_db_session
def fetch_spaces(conn):
    rows = conn.execute(
        """
        SELECT id, nombre, max_pax_menu, max_pax_coctel, es_comodin
        FROM espacios
        ORDER BY id
        """
    ).fetchall()
    return rows


@with_db_session
def fetch_day_reservations(conn, day_date):
    rows = conn.execute(
        """
        SELECT id, espacio_id, hora_inicio, hora_fin, pax, estado_aprobacion
        FROM reservas
        WHERE fecha = ?
          AND deleted_at IS NULL
        ORDER BY hora_inicio
        """,
        (day_date.isoformat(),)
    ).fetchall()
    return rows


@with_db_session
def fetch_reservation_detail(conn, reservation_id):
    row = conn.execute(
        """
        SELECT
            r.id,
            r.sync_id,
            r.fecha,
            r.hora_inicio,
            r.hora_fin,
            r.pax,
            r.departamento_codigo,
            r.responsable_codigo,
            r.solicitante_id,
            r.evento_id,
            r.espacio_id,
            r.comentarios_excepcion,
            r.estado_aprobacion,
            e.nombre AS espacio_nombre,
            p.nombre AS solicitante_nombre,
            te.nombre AS evento_nombre,
            te.categoria AS evento_categoria,
            te.tipo_aforo AS evento_tipo_aforo,
            d.nombre AS departamento_nombre,
            res.nombre AS responsable_nombre
        FROM reservas r
        JOIN espacios e ON e.id = r.espacio_id
        JOIN tipos_eventos te ON te.id = r.evento_id
        LEFT JOIN personas p ON p.id = r.solicitante_id
        LEFT JOIN departamentos d ON d.codigo = r.departamento_codigo
        LEFT JOIN responsables res ON res.codigo = r.responsable_codigo
        WHERE r.id = ?
          AND r.deleted_at IS NULL
        """,
        (reservation_id,),
    ).fetchone()
    return row


@with_db_session
def fetch_reservation_intolerances(conn, reservation_id):
    rows = conn.execute(
        """
        SELECT intolerancia_id, pax
        FROM reserva_intolerancias
        WHERE reserva_id = ?
          AND deleted_at IS NULL
        """,
        (reservation_id,),
    ).fetchall()
    return rows


@with_db_session
def fetch_reservation_extras(conn, reservation_id):
    rows = conn.execute(
        """
        SELECT
            ree.extra_id,
            ree.cantidad,
            ree.precio_unitario_aplicado,
            ee.nombre,
            ee.precio_sin_iva,
            ee.aplica_por_pax
        FROM reserva_evento_extras ree
        JOIN evento_extras ee ON ee.id = ree.extra_id
        WHERE ree.reserva_id = ?
          AND ree.deleted_at IS NULL
        ORDER BY ee.orden, ee.id
        """,
        (reservation_id,),
    ).fetchall()
    return rows


@with_db_session
def fetch_departments(conn):
    rows = conn.execute(
        """
        SELECT codigo, nombre, descripcion, comentarios, activo, orden
        FROM departamentos
        WHERE activo = 1
        ORDER BY
            CASE WHEN codigo GLOB '[0-9]*' THEN 0 ELSE 1 END,
            orden,
            codigo
        """
    ).fetchall()
    return rows


@with_db_session
def fetch_responsibles(conn):
    rows = conn.execute(
        """
        SELECT codigo, departamento_codigo, nombre, activo, comentarios
        FROM responsables
        WHERE activo = 1
        ORDER BY departamento_codigo, nombre
        """
    ).fetchall()
    return rows


@with_db_session
def fetch_requesters(conn):
    rows = conn.execute(
        """
        SELECT
            dp.id AS relacion_id,
            dp.departamento_codigo,
            p.id AS persona_id,
            p.nombre,
            dp.es_principal
        FROM departamento_personas dp
        JOIN personas p ON p.id = dp.persona_id
        WHERE dp.rol = 'solicitante'
          AND dp.activo = 1
          AND p.activo = 1
        ORDER BY dp.departamento_codigo, dp.es_principal DESC, p.nombre
        """
    ).fetchall()
    return rows


@with_db_session
def fetch_event_types(conn):
    rows = conn.execute(
        """
        SELECT
            id,
            codigo,
            nombre,
            categoria,
            tipo_aforo,
            precio_sin_iva,
            iva_incluido,
            duracion_minutos,
            requiere_camarero_extra
        FROM tipos_eventos
        WHERE activo = 1
        ORDER BY orden, id
        """
    ).fetchall()
    return rows


@with_db_session
def fetch_event_extras(conn, event_id):
    if not event_id:
        return []
    rows = conn.execute(
        """
        SELECT id, evento_id, codigo, nombre, precio_sin_iva, aplica_por_pax, activo, orden
        FROM evento_extras
        WHERE evento_id = ? AND activo = 1
        ORDER BY orden, id
        """,
        (int(event_id),),
    ).fetchall()
    return [dict(row) for row in rows]


@with_db_session
def fetch_intolerances(conn):
    rows = conn.execute(
        "SELECT id, codigo_indice, codigo, nombre FROM intolerancias ORDER BY codigo_indice"
    ).fetchall()
    return rows


@with_db_session
def insert_reservation(
    conn,
    day_date,
    space_id,
    start_time,
    end_time,
    pax,
    department_code,
    responsible_code,
    requester_id,
    event_id,
    comments,
    intolerance_counts,
    selected_extras,
    estado_aprobacion="confirmada",
):
    cursor = conn.execute(
        f"""
        INSERT INTO reservas (
            fecha, hora_inicio, hora_fin, pax, departamento_codigo,
            responsable_codigo, solicitante_id, solicitante_sync_id, evento_id,
            espacio_id, comentarios_excepcion, estado_aprobacion, sync_id,
            created_at, updated_at, source_device_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, (SELECT sync_id FROM personas WHERE id = ?), ?, ?, ?, ?, ?, {utc_now_sql()}, {utc_now_sql()}, ?)
        """,
        (
            day_date.isoformat(),
            start_time,
            end_time,
            pax,
            department_code,
            responsible_code,
            requester_id,
            requester_id,
            event_id,
            space_id,
            comments,
            estado_aprobacion,
            new_sync_id(),
            DEVICE_ID,
        ),
    )
    reservation_id = cursor.lastrowid
    reservation_sync_id = conn.execute(
        "SELECT sync_id FROM reservas WHERE id = ?",
        (reservation_id,),
    ).fetchone()["sync_id"]
    if intolerance_counts:
        conn.executemany(
            """
            INSERT INTO reserva_intolerancias (
                reserva_id, reserva_sync_id, intolerancia_id, pax, sync_id,
                created_at, updated_at, source_device_id
            )
            VALUES (?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now'), ?)
            ON CONFLICT(reserva_id, intolerancia_id) DO UPDATE SET
                reserva_sync_id = excluded.reserva_sync_id,
                pax = excluded.pax,
                deleted_at = NULL,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                source_device_id = excluded.source_device_id
            """,
            [
                (reservation_id, reservation_sync_id, intolerance_id, intolerance_pax, new_sync_id(), DEVICE_ID)
                for intolerance_id, intolerance_pax in intolerance_counts
            ],
        )
    if selected_extras:
        conn.executemany(
            """
            INSERT INTO reserva_evento_extras (
                reserva_id, reserva_sync_id, extra_id, cantidad,
                precio_unitario_aplicado, sync_id, created_at, updated_at,
                source_device_id
            )
            VALUES (?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now'), ?)
            ON CONFLICT(reserva_id, extra_id) DO UPDATE SET
                reserva_sync_id = excluded.reserva_sync_id,
                cantidad = excluded.cantidad,
                precio_unitario_aplicado = excluded.precio_unitario_aplicado,
                deleted_at = NULL,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                source_device_id = excluded.source_device_id
            """,
            [
                (
                    reservation_id,
                    reservation_sync_id,
                    extra["id"],
                    extra["cantidad"],
                    extra["precio_unitario_aplicado"],
                    new_sync_id(),
                    DEVICE_ID,
                )
                for extra in selected_extras
            ],
        )
    return reservation_id


@with_db_session
def update_reservation(
    conn,
    reservation_id,
    day_date,
    space_id,
    start_time,
    end_time,
    pax,
    department_code,
    responsible_code,
    requester_id,
    event_id,
    comments,
    intolerance_counts,
    selected_extras,
):
    conn.execute(
        f"""
        UPDATE reservas
        SET
            fecha = ?,
            hora_inicio = ?,
            hora_fin = ?,
            pax = ?,
            departamento_codigo = ?,
            responsable_codigo = ?,
            solicitante_id = ?,
            solicitante_sync_id = (SELECT sync_id FROM personas WHERE id = ?),
            evento_id = ?,
            espacio_id = ?,
            comentarios_excepcion = ?,
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE id = ?
        """,
        (
            day_date.isoformat(),
            start_time,
            end_time,
            pax,
            department_code,
            responsible_code,
            requester_id,
            requester_id,
            event_id,
            space_id,
            comments,
            DEVICE_ID,
            reservation_id,
        ),
    )
    reservation_sync_id = conn.execute(
        "SELECT sync_id FROM reservas WHERE id = ?",
        (reservation_id,),
    ).fetchone()["sync_id"]
    conn.execute(
        f"""
        UPDATE reserva_intolerancias
        SET deleted_at = {utc_now_sql()},
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE reserva_id = ?
        """,
        (DEVICE_ID, reservation_id),
    )
    conn.execute(
        f"""
        UPDATE reserva_evento_extras
        SET deleted_at = {utc_now_sql()},
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE reserva_id = ?
        """,
        (DEVICE_ID, reservation_id),
    )
    if intolerance_counts:
        conn.executemany(
            """
            INSERT INTO reserva_intolerancias (
                reserva_id, reserva_sync_id, intolerancia_id, pax, sync_id,
                created_at, updated_at, source_device_id
            )
            VALUES (?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now'), ?)
            ON CONFLICT(reserva_id, intolerancia_id) DO UPDATE SET
                reserva_sync_id = excluded.reserva_sync_id,
                pax = excluded.pax,
                deleted_at = NULL,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                source_device_id = excluded.source_device_id
            """,
            [
                (reservation_id, reservation_sync_id, intolerance_id, intolerance_pax, new_sync_id(), DEVICE_ID)
                for intolerance_id, intolerance_pax in intolerance_counts
            ],
        )
    if selected_extras:
        conn.executemany(
            """
            INSERT INTO reserva_evento_extras (
                reserva_id, reserva_sync_id, extra_id, cantidad,
                precio_unitario_aplicado, sync_id, created_at, updated_at,
                source_device_id
            )
            VALUES (?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), strftime('%Y-%m-%dT%H:%M:%fZ','now'), ?)
            ON CONFLICT(reserva_id, extra_id) DO UPDATE SET
                reserva_sync_id = excluded.reserva_sync_id,
                cantidad = excluded.cantidad,
                precio_unitario_aplicado = excluded.precio_unitario_aplicado,
                deleted_at = NULL,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                source_device_id = excluded.source_device_id
            """,
            [
                (
                    reservation_id,
                    reservation_sync_id,
                    extra["id"],
                    extra["cantidad"],
                    extra["precio_unitario_aplicado"],
                    new_sync_id(),
                    DEVICE_ID,
                )
                for extra in selected_extras
            ],
        )


def delete_reservation_in_session(conn, reservation_id, obsolete_pending=True):
    """Elimina logicamente una reserva usando una conexion existente."""
    if obsolete_pending:
        conn.execute(
            f"""UPDATE modificaciones_pendientes
                SET estado = 'obsoleta',
                    updated_at = {utc_now_sql()},
                    source_device_id = ?
                WHERE reserva_id = ?
                  AND estado = 'pendiente'
                  AND deleted_at IS NULL""",
            (DEVICE_ID, reservation_id),
        )
    for table_name in (
        "facturacion",
        "reserva_intolerancias",
        "reserva_evento_extras",
    ):
        conn.execute(
            f"""UPDATE {table_name}
                SET deleted_at = {utc_now_sql()},
                    updated_at = {utc_now_sql()},
                    source_device_id = ?
                WHERE reserva_id = ?""",
            (DEVICE_ID, reservation_id),
        )
    conn.execute(
        f"""
        UPDATE reservas
        SET deleted_at = {utc_now_sql()},
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE id = ?
        """,
        (DEVICE_ID, reservation_id),
    )


@with_db_session
def delete_reservation(conn, reservation_id):
    delete_reservation_in_session(conn, reservation_id)


@with_db_session
def reschedule_reservation(conn, reservation_id, space_id, start_time, end_time):
    conn.execute(
        f"""
        UPDATE reservas
        SET espacio_id = ?,
            hora_inicio = ?,
            hora_fin = ?,
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE id = ?
        """,
        (space_id, start_time, end_time, DEVICE_ID, reservation_id),
    )

