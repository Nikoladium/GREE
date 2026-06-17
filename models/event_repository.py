from models.database import with_db_session


@with_db_session
def fetch_categories(conn):
    rows = conn.execute(
        """
        SELECT categoria, COUNT(*) AS total
        FROM tipos_eventos
        WHERE activo = 1
        GROUP BY categoria
        ORDER BY MIN(orden), categoria
        """
    ).fetchall()
    return rows


@with_db_session
def fetch_events(conn, category=None, active_only=True):
    filters = []
    params = []

    if active_only:
        filters.append("activo = 1")
    if category:
        filters.append("categoria = ?")
        params.append(category)

    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""
    rows = conn.execute(
        f"""
        SELECT
            id,
            codigo,
            nombre,
            categoria,
            tipo_aforo,
            precio_sin_iva,
            iva_incluido,
            duracion_minutos,
            requiere_camarero_extra,
            activo,
            orden,
            notas_internas
        FROM tipos_eventos
        {where_clause}
        ORDER BY orden, id
        """,
        params,
    ).fetchall()
    return rows


@with_db_session
def fetch_event_detail(conn, event_id):
    row = conn.execute(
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
            requiere_camarero_extra,
            activo,
            orden,
            notas_internas
        FROM tipos_eventos
        WHERE id = ?
        """,
        (event_id,),
    ).fetchone()
    return row


@with_db_session
def fetch_event_components(conn, event_id, include_internal_notes=True):
    if include_internal_notes:
        rows = conn.execute(
            """
            SELECT id, evento_id, grupo, descripcion, orden, es_nota_interna
            FROM evento_componentes
            WHERE evento_id = ?
            ORDER BY orden, id
            """,
            (event_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT id, evento_id, grupo, descripcion, orden, es_nota_interna
            FROM evento_componentes
            WHERE evento_id = ? AND es_nota_interna = 0
            ORDER BY orden, id
            """,
            (event_id,),
        ).fetchall()
    return rows


@with_db_session
def fetch_event_extras(conn, event_id):
    rows = conn.execute(
        """
        SELECT id, evento_id, codigo, nombre, precio_sin_iva, aplica_por_pax, activo, orden
        FROM evento_extras
        WHERE evento_id = ? AND activo = 1
        ORDER BY orden, id
        """,
        (event_id,),
    ).fetchall()
    return rows
