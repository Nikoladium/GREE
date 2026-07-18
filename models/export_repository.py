from models.database import with_db_session


def _optional_filter(filters, key):
    value = filters.get(key)
    if value in (None, "", "todos"):
        return None
    return value


@with_db_session
def fetch_billing_rows(conn, filters):
    conditions = [
        "r.fecha BETWEEN ? AND ?",
        "r.deleted_at IS NULL",
        "COALESCE(r.estado_aprobacion, 'confirmada') = 'confirmada'",
    ]
    params = [filters["date_from"], filters["date_to"]]

    filter_map = [
        ("department_code", "r.departamento_codigo = ?"),
        ("responsible_code", "r.responsable_codigo = ?"),
        ("requester_id", "r.solicitante_id = ?"),
        ("event_id", "r.evento_id = ?"),
        ("category", "te.categoria = ?"),
        ("space_id", "r.espacio_id = ?"),
    ]
    for key, condition in filter_map:
        value = _optional_filter(filters, key)
        if value is not None:
            conditions.append(condition)
            params.append(value)

    if filters.get("only_with_extras"):
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM facturacion fx
                WHERE fx.reserva_id = r.id
                  AND fx.tipo_linea = 'extra'
                  AND fx.deleted_at IS NULL
            )
            """
        )

    where_sql = " AND ".join(conditions)
    rows = conn.execute(
        f"""
        SELECT
            r.id AS reserva_id,
            r.fecha,
            r.departamento_codigo,
            d.nombre AS departamento_nombre,
            r.responsable_codigo,
            resp.nombre AS responsable_nombre,
            r.solicitante_id,
            sol.nombre AS solicitante_nombre,
            COALESCE(json_extract(mp.valores_anteriores, '$.evento_id'), r.evento_id) AS evento_id,
            te.codigo AS evento_codigo,
            te.nombre AS evento_nombre,
            te.categoria AS evento_categoria,
            e.id AS espacio_id,
            e.nombre AS espacio_nombre,
            COALESCE(json_extract(mp.valores_anteriores, '$.pax'), r.pax) AS pax,
            r.comentarios_excepcion,
            COALESCE(SUM(CASE WHEN f.tipo_linea = 'servicio' THEN f.total ELSE 0 END), 0) AS total_servicio,
            COALESCE(SUM(CASE WHEN f.tipo_linea = 'extra' THEN f.total ELSE 0 END), 0) AS total_extras,
            COALESCE(SUM(f.total), 0) AS total_facturar,
            COALESCE(MAX(CASE WHEN f.tipo_linea = 'servicio' THEN f.precio_unitario_aplicado END), 0) AS precio_unitario_servicio,
            COALESCE(GROUP_CONCAT(
                CASE
                    WHEN f.tipo_linea = 'extra'
                    THEN f.concepto || ' x' || f.cantidad || ' = ' || printf('%.2f', f.total)
                END,
                '; '
            ), '') AS extras_detalle
        FROM reservas r
        LEFT JOIN modificaciones_pendientes mp
            ON mp.reserva_id = r.id
           AND mp.estado = 'pendiente'
           AND mp.deleted_at IS NULL
        JOIN departamentos d ON d.codigo = r.departamento_codigo
        JOIN responsables resp ON resp.codigo = r.responsable_codigo
        LEFT JOIN personas sol ON sol.id = r.solicitante_id
        JOIN tipos_eventos te
          ON te.id = COALESCE(json_extract(mp.valores_anteriores, '$.evento_id'), r.evento_id)
        JOIN espacios e ON e.id = r.espacio_id
        LEFT JOIN facturacion f
            ON f.reserva_id = r.id
           AND f.deleted_at IS NULL
        WHERE {where_sql}
        GROUP BY
            r.id,
            r.fecha,
            r.departamento_codigo,
            d.nombre,
            r.responsable_codigo,
            resp.nombre,
            r.solicitante_id,
            sol.nombre,
            COALESCE(json_extract(mp.valores_anteriores, '$.evento_id'), r.evento_id),
            te.codigo,
            te.nombre,
            te.categoria,
            e.id,
            e.nombre,
            COALESCE(json_extract(mp.valores_anteriores, '$.pax'), r.pax),
            r.comentarios_excepcion
        ORDER BY r.fecha, d.nombre, te.nombre, r.id
        """,
        params,
    ).fetchall()
    return [dict(row) for row in rows]


@with_db_session
def fetch_pending_count_for_period(conn, date_from, date_to):
    row = conn.execute(
        """SELECT COUNT(*) AS total
           FROM modificaciones_pendientes
           WHERE fecha_reserva BETWEEN ? AND ?
             AND estado = 'pendiente'
             AND deleted_at IS NULL""",
        (date_from, date_to),
    ).fetchone()
    return row["total"] if row else 0


@with_db_session
def fetch_export_filter_options(conn):
    departments = conn.execute(
        """
        SELECT codigo, nombre
        FROM departamentos
        WHERE activo = 1
        ORDER BY
            CASE WHEN codigo GLOB '[0-9]*' THEN 0 ELSE 1 END,
            orden,
            codigo
        """
    ).fetchall()
    responsibles = conn.execute(
        """
        SELECT codigo, departamento_codigo, nombre
        FROM responsables
        WHERE activo = 1
        ORDER BY departamento_codigo, nombre
        """
    ).fetchall()
    requesters = conn.execute(
        """
        SELECT DISTINCT p.id, p.nombre
        FROM personas p
        JOIN departamento_personas dp ON dp.persona_id = p.id
        WHERE p.activo = 1
          AND dp.activo = 1
          AND dp.rol = 'solicitante'
        ORDER BY p.nombre
        """
    ).fetchall()
    events = conn.execute(
        """
        SELECT id, codigo, nombre, categoria
        FROM tipos_eventos
        WHERE activo = 1
        ORDER BY categoria, orden, nombre
        """
    ).fetchall()
    categories = conn.execute(
        """
        SELECT DISTINCT categoria
        FROM tipos_eventos
        WHERE activo = 1
        ORDER BY categoria
        """
    ).fetchall()
    spaces = conn.execute(
        """
        SELECT id, nombre
        FROM espacios
        ORDER BY id
        """
    ).fetchall()
    return {
        "departments": [dict(row) for row in departments],
        "responsibles": [dict(row) for row in responsibles],
        "requesters": [dict(row) for row in requesters],
        "events": [dict(row) for row in events],
        "categories": [dict(row) for row in categories],
        "spaces": [dict(row) for row in spaces],
    }
