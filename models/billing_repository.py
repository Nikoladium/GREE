from models.database import DEVICE_ID, new_sync_id, utc_now_sql, with_db_session


def replace_facturacion_in_session(conn, reservation_id, department_code, lines):
    """Reemplaza la facturacion usando una conexion/transaccion existente."""
    conn.execute(
        f"""
        UPDATE facturacion
        SET deleted_at = {utc_now_sql()},
            updated_at = {utc_now_sql()},
            source_device_id = ?
        WHERE reserva_id = ?
        """,
        (DEVICE_ID, reservation_id),
    )
    reservation_sync_id = conn.execute(
        "SELECT sync_id FROM reservas WHERE id = ?",
        (reservation_id,),
    ).fetchone()["sync_id"]
    for line in lines:
        conn.execute(
            f"""
            INSERT INTO facturacion (
                reserva_id,
                reserva_sync_id,
                codigo_departamento,
                concepto,
                cantidad,
                precio_unitario_aplicado,
                total,
                tipo_linea,
                comentarios,
                sync_id,
                created_at,
                updated_at,
                source_device_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, {utc_now_sql()}, {utc_now_sql()}, ?)
            """,
            (
                reservation_id,
                reservation_sync_id,
                department_code,
                line["concepto"],
                line["cantidad"],
                line["precio_unitario_aplicado"],
                line["total"],
                line["tipo_linea"],
                line.get("comentarios") or "",
                new_sync_id(),
                DEVICE_ID,
            ),
        )


@with_db_session
def replace_facturacion_for_reservation(conn, reservation_id, department_code, lines):
    replace_facturacion_in_session(conn, reservation_id, department_code, lines)


@with_db_session
def fetch_facturacion_for_reservation(conn, reservation_id):
    rows = conn.execute(
        """
        SELECT
            id,
            reserva_id,
            codigo_departamento,
            concepto,
            cantidad,
            precio_unitario_aplicado,
            total,
            tipo_linea,
            comentarios
        FROM facturacion
        WHERE reserva_id = ?
          AND deleted_at IS NULL
        ORDER BY
            CASE tipo_linea WHEN 'servicio' THEN 0 ELSE 1 END,
            id
        """,
        (reservation_id,),
    ).fetchall()
    return rows
