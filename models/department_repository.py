from models.database import DEVICE_ID, new_sync_id, utc_now_sql, with_db_session


@with_db_session
def fetch_departments(conn):
    rows = conn.execute(
        """
        SELECT
            d.codigo,
            d.nombre,
            d.descripcion,
            d.comentarios,
            d.activo,
            d.orden,
            COUNT(DISTINCT r.codigo) AS responsables_count,
            COUNT(DISTINCT dp.id) AS solicitantes_count
        FROM departamentos d
        LEFT JOIN responsables r
            ON r.departamento_codigo = d.codigo
           AND r.activo = 1
        LEFT JOIN departamento_personas dp
            ON dp.departamento_codigo = d.codigo
           AND dp.rol = 'solicitante'
           AND dp.activo = 1
        WHERE d.activo = 1
        GROUP BY d.codigo, d.nombre, d.descripcion, d.comentarios, d.activo, d.orden
        ORDER BY
            CASE WHEN d.codigo GLOB '[0-9]*' THEN 0 ELSE 1 END,
            d.orden,
            d.codigo
        """
    ).fetchall()
    return rows


@with_db_session
def fetch_department_detail(conn, department_code):
    department = conn.execute(
        """
        SELECT codigo, nombre, descripcion, comentarios, activo, orden
        FROM departamentos
        WHERE codigo = ?
        """,
        (department_code,),
    ).fetchone()
    responsibles = conn.execute(
        """
        SELECT codigo, departamento_codigo, nombre, comentarios
        FROM responsables
        WHERE departamento_codigo = ?
          AND activo = 1
        ORDER BY nombre
        """,
        (department_code,),
    ).fetchall()
    requesters = conn.execute(
        """
        SELECT
            dp.id AS relacion_id,
            dp.departamento_codigo,
            dp.es_principal,
            dp.comentarios AS relacion_comentarios,
            p.id AS persona_id,
            p.nombre,
            p.email,
            p.telefono,
            p.comentarios
        FROM departamento_personas dp
        JOIN personas p ON p.id = dp.persona_id
        WHERE dp.departamento_codigo = ?
          AND dp.rol = 'solicitante'
          AND dp.activo = 1
          AND p.activo = 1
        ORDER BY dp.es_principal DESC, p.nombre
        """,
        (department_code,),
    ).fetchall()
    return department, responsibles, requesters


@with_db_session
def update_department(conn, department_code, name, description, comments):
    conn.execute(
        """
        UPDATE departamentos
        SET nombre = ?,
            descripcion = ?,
            comentarios = ?
        WHERE codigo = ?
        """,
        (name, description, comments, department_code),
    )


@with_db_session
def add_requester(conn, department_code, name, email=None, phone=None, comments=None):
    cursor = conn.cursor()
    cursor.execute(
        f"""
        INSERT INTO personas (
            nombre, email, telefono, comentarios, activo, sync_id, created_at,
            updated_at, source_device_id
        )
        VALUES (?, ?, ?, ?, 1, ?, {utc_now_sql()}, {utc_now_sql()}, ?)
        ON CONFLICT(nombre) DO UPDATE SET
            email = COALESCE(excluded.email, personas.email),
            telefono = COALESCE(excluded.telefono, personas.telefono),
            comentarios = COALESCE(excluded.comentarios, personas.comentarios),
            activo = 1,
            updated_at = {utc_now_sql()},
            source_device_id = excluded.source_device_id
        """,
        (name, email, phone, comments, new_sync_id(), DEVICE_ID),
    )
    cursor.execute("SELECT id, sync_id FROM personas WHERE nombre = ?", (name,))
    person = cursor.fetchone()
    person_id = person["id"]
    person_sync_id = person["sync_id"]
    cursor.execute(
        f"""
        INSERT INTO departamento_personas (
            departamento_codigo, persona_id, persona_sync_id, rol, es_principal,
            activo, sync_id, created_at, updated_at, source_device_id
        )
        VALUES (?, ?, ?, 'solicitante', 0, 1, ?, {utc_now_sql()}, {utc_now_sql()}, ?)
        ON CONFLICT(departamento_codigo, persona_id, rol) DO UPDATE SET
            activo = 1,
            deleted_at = NULL,
            persona_sync_id = excluded.persona_sync_id,
            updated_at = {utc_now_sql()},
            source_device_id = excluded.source_device_id
        """,
        (department_code, person_id, person_sync_id, new_sync_id(), DEVICE_ID),
    )
    return person_id


@with_db_session
def deactivate_requester(conn, relation_id):
    conn.execute(
        f"""
        UPDATE departamento_personas
        SET activo = 0,
            deleted_at = {utc_now_sql()},
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE id = ?
          AND rol = 'solicitante'
        """,
        (DEVICE_ID, relation_id),
    )
