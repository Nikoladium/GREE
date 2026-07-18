"""Sincronizacion local-first contra Turso/libSQL.

La app sigue leyendo y escribiendo en SQLite local. Este servicio prepara Turso
como base compartida y permite subir un snapshot inicial controlado.
"""

from __future__ import annotations

import os
import sqlite3
import time
import threading
from pathlib import Path

import libsql_client
import sys
from dotenv import load_dotenv

from models import database
from utils.crypto import encrypt_pii, decrypt_pii, PII_FIELDS, EncryptionError


IS_FROZEN = getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')

if IS_FROZEN:
    env_path = os.path.join(sys._MEIPASS, '.env')
    load_dotenv(dotenv_path=env_path)
    
    app_data_dir = os.getenv("APPDATA")
    if app_data_dir:
        gree_dir = Path(app_data_dir) / "GREE"
        gree_dir.mkdir(parents=True, exist_ok=True)
        SYNC_LOG_PATH = gree_dir / "sync_log.txt"
    else:
        exe_dir = Path(sys.executable).parent
        SYNC_LOG_PATH = exe_dir / "sync_log.txt"
else:
    load_dotenv()
    PROJECT_ROOT = Path(__file__).resolve().parents[1]
    SYNC_LOG_PATH = PROJECT_ROOT / "sync_log.txt"
REMOTE_SCHEMA_TABLES = (
    "espacios",
    "tipos_eventos",
    "departamentos",
    "responsables",
    "personas",
    "departamento_personas",
    "reservas",
    "facturacion",
    "intolerancias",
    "reserva_intolerancias",
    "evento_componentes",
    "evento_extras",
    "reserva_evento_extras",
    "modificaciones_pendientes",
)
OPERATIONAL_SYNC_TABLES = (
    "personas",
    "departamento_personas",
    "reservas",
    "facturacion",
    "reserva_intolerancias",
    "reserva_evento_extras",
    "modificaciones_pendientes",
)
PULL_TABLES = (
    "personas",
    "departamento_personas",
    "reservas",
    "facturacion",
    "reserva_intolerancias",
    "reserva_evento_extras",
    "modificaciones_pendientes",
)
SYNC_ID_TABLES = set(PULL_TABLES)
REMOTE_CHANGE_FETCH_LIMIT = 500


class SyncError(Exception):
    """Error controlado de sincronizacion."""


def _encrypt_pii_fields(table_name, row):
    """Cifra los campos PII de una fila antes de subirla a Turso."""
    fields = PII_FIELDS.get(table_name)
    if not fields:
        return row
    row = dict(row)
    for field in fields:
        if field in row and row[field] is not None:
            row[field] = encrypt_pii(row[field])
    return row


def _decrypt_pii_fields(table_name, row):
    """Descifra los campos PII de una fila descargada de Turso."""
    fields = PII_FIELDS.get(table_name)
    if not fields:
        return row
    row = dict(row)
    for field in fields:
        if field in row and row[field] is not None:
            row[field] = decrypt_pii(row[field])
    return row


def _log_sync_event(message):
    try:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with SYNC_LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(f"[{timestamp}] {message}\n")
    except Exception:
        pass


def _turso_credentials():
    url = os.getenv("TURSO_URL", "").strip()
    token = os.getenv("TURSO_AUTH_TOKEN", "").strip()
    if not url or (not token and not url.startswith("file:")):
        raise SyncError("Faltan TURSO_URL y TURSO_AUTH_TOKEN en el entorno.")
    if url.startswith("libsql://"):
        url = "https://" + url.removeprefix("libsql://")
    return url, token


def _create_turso_client():
    url, token = _turso_credentials()
    return libsql_client.create_client_sync(url, auth_token=token)


def _split_sql_script(sql_text):
    statements = []
    current = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(current).strip().rstrip(";"))
            current = []
    if current:
        statements.append("\n".join(current).strip().rstrip(";"))
    return statements


# Session-level flag: once schema is verified, skip on subsequent calls
_schema_verified = False
_change_log_verified = False


def _local_sync_state_value(key):
    conn = database.get_connection()
    try:
        row = conn.execute("SELECT value FROM sync_state WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None
    finally:
        conn.close()


def _set_local_sync_state_value(key, value):
    conn = database.get_connection()
    try:
        conn.execute(
            """
            INSERT INTO sync_state (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, str(value)),
        )
        conn.commit()
    finally:
        conn.close()


def _conn_sync_state_value(conn, key):
    row = conn.execute("SELECT value FROM sync_state WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def _conn_set_sync_state_value(conn, key, value):
    conn.execute(
        """
        INSERT INTO sync_state (key, value)
        VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (key, str(value)),
    )


def _ensure_remote_sync_metadata(client):
    """Add sync columns to remote tables using batched HTTP calls."""
    sync_columns = {
        "personas": {
            "sync_id": "TEXT",
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
        "departamento_personas": {
            "sync_id": "TEXT",
            "persona_sync_id": "TEXT",
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
        "reservas": {
            "sync_id": "TEXT",
            "solicitante_sync_id": "TEXT",
            "estado_aprobacion": "TEXT NOT NULL DEFAULT 'confirmada'",
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
        "facturacion": {
            "sync_id": "TEXT",
            "reserva_sync_id": "TEXT",
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
        "reserva_intolerancias": {
            "sync_id": "TEXT",
            "reserva_sync_id": "TEXT",
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
        "reserva_evento_extras": {
            "sync_id": "TEXT",
            "reserva_sync_id": "TEXT",
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
        "modificaciones_pendientes": {
            "sync_id": "TEXT",
            "reserva_sync_id": "TEXT",
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
    }

    # Step 1: Fetch existing columns for ALL tables in ONE batch
    pragma_stmts = [
        libsql_client.Statement(f"PRAGMA table_info({tbl})")
        for tbl in sync_columns
    ]
    pragma_results = client.batch(pragma_stmts)
    existing_cols = {}
    for tbl, res in zip(sync_columns, pragma_results):
        existing_cols[tbl] = {row[1] for row in res.rows}

    # Step 2: Build ALTER TABLE + CREATE TABLE/INDEX statements in ONE batch
    alter_stmts = []
    for table_name, columns in sync_columns.items():
        for column_name, column_sql in columns.items():
            if column_name not in existing_cols.get(table_name, set()):
                alter_stmts.append(libsql_client.Statement(
                    f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_sql}"
                ))

    alter_stmts.append(libsql_client.Statement(
        "CREATE TABLE IF NOT EXISTS sync_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    ))
    alter_stmts.append(libsql_client.Statement(
        "CREATE TABLE IF NOT EXISTS sync_errors (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), "
        "context TEXT NOT NULL, message TEXT NOT NULL)"
    ))
    alter_stmts.extend(_remote_change_log_ddl())
    for table_name in sync_columns:
        alter_stmts.append(libsql_client.Statement(
            f"CREATE UNIQUE INDEX IF NOT EXISTS idx_{table_name}_sync_id "
            f"ON {table_name} (sync_id) WHERE sync_id IS NOT NULL"
        ))
        alter_stmts.append(libsql_client.Statement(
            f"CREATE INDEX IF NOT EXISTS idx_{table_name}_updated_at "
            f"ON {table_name} (updated_at)"
        ))

    if alter_stmts:
        client.batch(alter_stmts)


def _remote_change_log_ddl():
    return [
        libsql_client.Statement(
            "CREATE TABLE IF NOT EXISTS sync_changes ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "table_name TEXT NOT NULL, "
            "record_sync_id TEXT NOT NULL, "
            "operation TEXT NOT NULL DEFAULT 'UPSERT', "
            "source_device_id TEXT, "
            "changed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))"
        ),
        libsql_client.Statement(
            "CREATE INDEX IF NOT EXISTS idx_sync_changes_id ON sync_changes (id)"
        ),
        libsql_client.Statement(
            "CREATE INDEX IF NOT EXISTS idx_sync_changes_record "
            "ON sync_changes (table_name, record_sync_id, id)"
        ),
    ]


def _ensure_remote_change_log(client):
    global _change_log_verified
    if _change_log_verified or _local_sync_state_value("remote_change_log_ready") == "1":
        _change_log_verified = True
        return
    client.batch(_remote_change_log_ddl())
    _set_local_sync_state_value("remote_change_log_ready", "1")
    _change_log_verified = True


def _remote_change_statement(table_name, record_sync_id, operation="UPSERT"):
    return libsql_client.Statement(
        """
        INSERT INTO sync_changes (
            table_name, record_sync_id, operation, source_device_id
        )
        VALUES (?, ?, ?, ?)
        """,
        [
            table_name,
            record_sync_id,
            (operation or "UPSERT").upper(),
            getattr(database, "DEVICE_ID", "default_device_id"),
        ],
    )


def _append_remote_change_logs(statements, changes):
    logged_statements = []
    for stmt, change in zip(statements, changes):
        logged_statements.append(stmt)
        table_name, record_sync_id, operation = change
        if table_name in SYNC_ID_TABLES and record_sync_id:
            logged_statements.append(
                _remote_change_statement(table_name, record_sync_id, operation)
            )
    return logged_statements


def ensure_turso_schema():
    global _schema_verified
    if _schema_verified:
        return {"ok": True}

    client = _create_turso_client()
    try:
        schema_text = database.SCHEMA_PATH.read_text(encoding="utf-8")
        # Batch ALL DDL statements in one HTTP call
        ddl_stmts = [
            libsql_client.Statement(stmt)
            for stmt in _split_sql_script(schema_text)
        ]
        if ddl_stmts:
            client.batch(ddl_stmts)
        _ensure_remote_sync_metadata(client)
    finally:
        client.close()
    _schema_verified = True
    return {"ok": True}


def _local_table_rows(conn, table_name, last_push_at=None):
    if last_push_at and table_name in SYNC_ID_TABLES:
        rows = conn.execute(f"SELECT * FROM {table_name} WHERE updated_at >= ?", (last_push_at,)).fetchall()
    else:
        rows = conn.execute(f"SELECT * FROM {table_name}").fetchall()
    return [dict(row) for row in rows]


def _remote_table_rows(client, table_name):
    result = client.execute(f"SELECT * FROM {table_name}")
    return [dict(zip(result.columns, row)) for row in result.rows]


def _chunks(values, size):
    for i in range(0, len(values), size):
        yield values[i:i + size]


def _remote_max_change_id(client):
    try:
        result = client.execute("SELECT COALESCE(MAX(id), 0) FROM sync_changes")
    except Exception:
        _ensure_remote_change_log(client)
        result = client.execute("SELECT COALESCE(MAX(id), 0) FROM sync_changes")
    return int(result.rows[0][0]) if result.rows else 0


def _remote_change_entries(client, after_id):
    try:
        result = client.execute(
            """
            SELECT id, table_name, record_sync_id, operation, source_device_id
            FROM sync_changes
            WHERE id > ?
            ORDER BY id
            LIMIT ?
            """,
            [int(after_id), REMOTE_CHANGE_FETCH_LIMIT],
        )
    except Exception:
        _ensure_remote_change_log(client)
        result = client.execute(
            """
            SELECT id, table_name, record_sync_id, operation, source_device_id
            FROM sync_changes
            WHERE id > ?
            ORDER BY id
            LIMIT ?
            """,
            [int(after_id), REMOTE_CHANGE_FETCH_LIMIT],
        )
    return [dict(zip(result.columns, row)) for row in result.rows]


def _rows_for_remote_changes(client, entries):
    changes_by_table = {table_name: set() for table_name in PULL_TABLES}
    for entry in entries:
        table_name = entry.get("table_name")
        record_sync_id = entry.get("record_sync_id")
        if table_name in changes_by_table and record_sync_id:
            changes_by_table[table_name].add(record_sync_id)

    statements = []
    statement_tables = []
    for table_name in PULL_TABLES:
        sync_ids = sorted(changes_by_table[table_name])
        for chunk in _chunks(sync_ids, 200):
            placeholders = ", ".join(["?"] * len(chunk))
            statements.append(
                libsql_client.Statement(
                    f"SELECT * FROM {table_name} WHERE sync_id IN ({placeholders})",
                    chunk,
                )
            )
            statement_tables.append(table_name)

    rows_by_table = {table_name: [] for table_name in PULL_TABLES}
    if not statements:
        return rows_by_table

    results = client.batch(statements)
    for table_name, result in zip(statement_tables, results):
        rows_by_table[table_name].extend(
            dict(zip(result.columns, row)) for row in result.rows
        )
    return rows_by_table


def _local_columns(conn, table_name):
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return [row["name"] for row in rows]


import libsql_client

def _build_upsert_statement(client, table_name, row):
    columns = list(row.keys())
    if table_name in SYNC_ID_TABLES and row.get("sync_id"):
        remote_id = _remote_id_by_sync_id(client, table_name, row["sync_id"])
        if remote_id is not None:
            update_columns = [column for column in columns if column != "sync_id"]
            if not update_columns:
                return None
            update_sql = ", ".join([f"{column} = ?" for column in update_columns])
            latest_wins_sql = ""
            if "updated_at" in columns:
                latest_wins_sql = (
                    f" AND ({table_name}.updated_at IS NULL"
                    f" OR ? IS NULL"
                    f" OR ? >= {table_name}.updated_at)"
                )
                return libsql_client.Statement(
                    f"UPDATE {table_name} SET {update_sql} WHERE sync_id = ?{latest_wins_sql}",
                    [row[column] for column in update_columns]
                    + [row["sync_id"], row.get("updated_at"), row.get("updated_at")],
                )
            else:
                return libsql_client.Statement(
                    f"UPDATE {table_name} SET {update_sql} WHERE sync_id = ?",
                    [row[column] for column in update_columns] + [row["sync_id"]],
                )
        else:
            placeholders = ", ".join(["?"] * len(columns))
            column_sql = ", ".join(columns)
            return libsql_client.Statement(
                f"INSERT INTO {table_name} ({column_sql}) VALUES ({placeholders})",
                [row[column] for column in columns],
            )

    elif table_name not in SYNC_ID_TABLES:
        placeholders = ", ".join(["?"] * len(columns))
        column_sql = ", ".join(columns)
        return libsql_client.Statement(
            f"INSERT OR REPLACE INTO {table_name} ({column_sql}) VALUES ({placeholders})",
            [row[column] for column in columns],
        )


_remote_id_cache = {}
_remote_extra_id_cache = {}
_local_extra_id_cache = {}

def _clear_remote_id_cache():
    global _remote_id_cache, _remote_extra_id_cache, _local_extra_id_cache
    _remote_id_cache = {}
    _remote_extra_id_cache = {}
    _local_extra_id_cache = {}

def _remote_id_by_sync_id(client, table_name, sync_id):
    if not sync_id:
        return None
    global _remote_id_cache
    if table_name not in _remote_id_cache:
        try:
            result = client.execute(f"SELECT sync_id, id FROM {table_name} WHERE sync_id IS NOT NULL")
            _remote_id_cache[table_name] = {r[0]: r[1] for r in result.rows}
        except Exception:
            _remote_id_cache[table_name] = {}
    return _remote_id_cache[table_name].get(sync_id)

def _remote_extra_id_by_local_id(client, conn, local_extra_id):
    if not local_extra_id:
        return None
    global _remote_extra_id_cache
    if local_extra_id in _remote_extra_id_cache:
        return _remote_extra_id_cache[local_extra_id]
    local_row = conn.execute("SELECT evento_id, codigo FROM evento_extras WHERE id = ?", (local_extra_id,)).fetchone()
    if not local_row:
        return None
    evento_id, codigo = local_row[0], local_row[1]
    try:
        res = client.execute("SELECT id FROM evento_extras WHERE evento_id = ? AND codigo = ?", [evento_id, codigo])
        if res.rows:
            remote_id = res.rows[0][0]
            _remote_extra_id_cache[local_extra_id] = remote_id
            return remote_id
    except Exception as e:
        _log_sync_event(f"Error looking up remote extra_id: {e}")
    return None

def _local_extra_id_by_remote_id(client, conn, remote_extra_id):
    if not remote_extra_id:
        return None
    global _local_extra_id_cache
    if remote_extra_id in _local_extra_id_cache:
        return _local_extra_id_cache[remote_extra_id]
    try:
        res = client.execute("SELECT evento_id, codigo FROM evento_extras WHERE id = ?", [remote_extra_id])
        if res.rows:
            evento_id, codigo = res.rows[0][0], res.rows[0][1]
            local_row = conn.execute("SELECT id FROM evento_extras WHERE evento_id = ? AND codigo = ?", (evento_id, codigo)).fetchone()
            if local_row:
                local_id = local_row[0]
                _local_extra_id_cache[remote_extra_id] = local_id
                return local_id
    except Exception as e:
        _log_sync_event(f"Error looking up local extra_id: {e}")
    return None

def _prepare_remote_row(client, table_name, row, conn=None):
    row = dict(row)
    if table_name in SYNC_ID_TABLES:
        row.pop("id", None)
    if table_name == "departamento_personas":
        person_id = _remote_id_by_sync_id(client, "personas", row.get("persona_sync_id"))
        if person_id is None:
            return None
        row["persona_id"] = person_id
    elif table_name == "reservas":
        row["solicitante_id"] = _remote_id_by_sync_id(
            client,
            "personas",
            row.get("solicitante_sync_id"),
        )
    elif table_name in (
        "facturacion",
        "reserva_intolerancias",
        "reserva_evento_extras",
        "modificaciones_pendientes",
    ):
        reservation_id = _remote_id_by_sync_id(client, "reservas", row.get("reserva_sync_id"))
        if reservation_id is None:
            return None
        row["reserva_id"] = reservation_id
        if table_name == "reserva_evento_extras" and conn:
            remote_extra_id = _remote_extra_id_by_local_id(client, conn, row.get("extra_id"))
            if remote_extra_id is None:
                return None
            row["extra_id"] = remote_extra_id
    return row


def _find_local_by_sync_id(conn, table_name, sync_id):
    if not sync_id:
        return None
    return conn.execute(
        f"SELECT * FROM {table_name} WHERE sync_id = ?",
        (sync_id,),
    ).fetchone()


def _remote_is_newer(remote_row, local_row):
    remote_updated = remote_row.get("updated_at") or ""
    local_updated = local_row["updated_at"] if "updated_at" in local_row.keys() else ""
    return not local_updated or not remote_updated or remote_updated >= local_updated


def _insert_local_row(conn, table_name, row, columns):
    write_columns = [column for column in columns if column in row]
    if table_name in SYNC_ID_TABLES:
        write_columns = [column for column in write_columns if column != "id"]
    placeholders = ", ".join(["?"] * len(write_columns))
    column_sql = ", ".join(write_columns)
    conn.execute(
        f"INSERT INTO {table_name} ({column_sql}) VALUES ({placeholders})",
        [row[column] for column in write_columns],
    )


def _update_local_row(conn, table_name, row, columns, local_id):
    update_columns = [column for column in columns if column in row and column != "id"]
    if not update_columns:
        return
    update_sql = ", ".join([f"{column} = ?" for column in update_columns])
    conn.execute(
        f"UPDATE {table_name} SET {update_sql} WHERE id = ?",
        [row[column] for column in update_columns] + [local_id],
    )


def _upsert_local_by_sync_id(conn, table_name, row):
    columns = _local_columns(conn, table_name)
    local_row = _find_local_by_sync_id(conn, table_name, row.get("sync_id"))
    matched_by_natural_key = False
    if local_row is None and table_name == "personas" and row.get("nombre"):
        local_row = conn.execute(
            "SELECT * FROM personas WHERE nombre = ?",
            (row["nombre"],),
        ).fetchone()
        matched_by_natural_key = local_row is not None
    if (
        local_row is None
        and table_name == "departamento_personas"
        and row.get("departamento_codigo")
        and row.get("persona_id")
        and row.get("rol")
    ):
        local_row = conn.execute(
            """
            SELECT *
            FROM departamento_personas
            WHERE departamento_codigo = ?
              AND persona_id = ?
              AND rol = ?
            """,
            (row["departamento_codigo"], row["persona_id"], row["rol"]),
        ).fetchone()
        matched_by_natural_key = local_row is not None
    if (
        local_row is None
        and table_name == "reserva_intolerancias"
        and row.get("reserva_id")
        and row.get("intolerancia_id")
    ):
        local_row = conn.execute(
            """
            SELECT *
            FROM reserva_intolerancias
            WHERE reserva_id = ?
              AND intolerancia_id = ?
            """,
            (row["reserva_id"], row["intolerancia_id"]),
        ).fetchone()
        matched_by_natural_key = local_row is not None
    if (
        local_row is None
        and table_name == "reserva_evento_extras"
        and row.get("reserva_id")
        and row.get("extra_id")
    ):
        local_row = conn.execute(
            """
            SELECT *
            FROM reserva_evento_extras
            WHERE reserva_id = ?
              AND extra_id = ?
            """,
            (row["reserva_id"], row["extra_id"]),
        ).fetchone()
        matched_by_natural_key = local_row is not None
    if local_row is None:
        _insert_local_row(conn, table_name, row, columns)
        return "inserted"
    if matched_by_natural_key or _remote_is_newer(row, local_row):
        _update_local_row(conn, table_name, row, columns, local_row["id"])
        return "updated"
    return "skipped"


def _local_person_id(conn, persona_sync_id):
    if not persona_sync_id:
        return None
    row = _find_local_by_sync_id(conn, "personas", persona_sync_id)
    return row["id"] if row is not None else None


def _local_reservation_id(conn, reserva_sync_id):
    if not reserva_sync_id:
        return None
    row = _find_local_by_sync_id(conn, "reservas", reserva_sync_id)
    return row["id"] if row is not None else None


def _prepare_local_row(conn, table_name, row, client=None):
    row = dict(row)
    if table_name == "departamento_personas":
        person_id = _local_person_id(conn, row.get("persona_sync_id"))
        if person_id is None:
            return None
        row["persona_id"] = person_id
    elif table_name == "reservas":
        row["solicitante_id"] = _local_person_id(conn, row.get("solicitante_sync_id"))
    elif table_name in (
        "facturacion",
        "reserva_intolerancias",
        "reserva_evento_extras",
        "modificaciones_pendientes",
    ):
        reservation_id = _local_reservation_id(conn, row.get("reserva_sync_id"))
        if reservation_id is None:
            return None
        row["reserva_id"] = reservation_id
        if table_name == "reserva_evento_extras" and client:
            local_extra_id = _local_extra_id_by_remote_id(client, conn, row.get("extra_id"))
            if local_extra_id is None:
                return None
            row["extra_id"] = local_extra_id
    return row


def push_local_snapshot_to_turso(include_catalogs=False, ensure_schema=True):
    """Sube el estado local actual a Turso."""

    start_time = time.perf_counter()
    conn = database.get_connection()
    tables = REMOTE_SCHEMA_TABLES if include_catalogs else OPERATIONAL_SYNC_TABLES
    client = None
    
    try:
        # Capturar timestamp ANTES de leer filas locales para cerrar la
        # ventana de carrera: cualquier escritura posterior a este instante
        # se incluira en el proximo ciclo de push.
        snapshot_ts = conn.execute(
            "SELECT strftime('%Y-%m-%dT%H:%M:%fZ','now')"
        ).fetchone()[0]

        last_push_at_row = conn.execute("SELECT value FROM sync_state WHERE key = 'last_push_at'").fetchone()
        last_push_at = last_push_at_row["value"] if last_push_at_row else None
        local_rows_by_table = {
            table_name: _local_table_rows(conn, table_name, last_push_at)
            for table_name in tables
        }
        if (
            not include_catalogs
            and last_push_at
            and not any(local_rows_by_table.values())
        ):
            _log_sync_event(
                f"push skipped no-local-changes elapsed={time.perf_counter() - start_time:.3f}s"
            )
            return {"ok": True, "tables": tables, "skipped": True}

        if ensure_schema:
            ensure_turso_schema()

        client = _create_turso_client()
        _clear_remote_id_cache()

        pushed_statements = 0
        for table_name in tables:
            statements = []
            statement_changes = []
            for row in local_rows_by_table[table_name]:
                row = _prepare_remote_row(client, table_name, row, conn)
                if row is None:
                    continue
                row = _encrypt_pii_fields(table_name, row)
                try:
                    stmt = _build_upsert_statement(client, table_name, row)
                    if stmt:
                        statements.append(stmt)
                        statement_changes.append((table_name, row.get("sync_id"), "UPSERT"))
                except Exception as exc:
                    print(f"Error parseando tabla {table_name}: {exc}")
                    
            if statements:
                _ensure_remote_change_log(client)
                # Execute in chunks of 50
                for i in range(0, len(statements), 50):
                    chunk = statements[i:i+50]
                    chunk_changes = statement_changes[i:i+50]
                    try:
                        client.batch(_append_remote_change_logs(chunk, chunk_changes))
                        pushed_statements += len(chunk)
                    except Exception as exc:
                        raise SyncError(f"Error sincronizando lote en tabla {table_name}: {exc}") from exc
                
                # Clear cache for this table to refresh any newly inserted IDs needed by children
                if table_name in _remote_id_cache:
                    del _remote_id_cache[table_name]

        # Usar el timestamp pre-capturado (snapshot_ts) en vez de 'now'
        # para evitar que escrituras concurrentes queden huerfanas.
        conn.execute(
            """
            INSERT INTO sync_state (key, value)
            VALUES ('last_push_at', ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (snapshot_ts,),
        )
        conn.commit()
        client.execute(
            """
            INSERT INTO sync_state (key, value)
            VALUES ('last_bootstrap_device', ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            [getattr(database, 'DEVICE_ID', 'default_device_id')],
        )
        _log_sync_event(
            f"push completed statements={pushed_statements} elapsed={time.perf_counter() - start_time:.3f}s"
        )
    except EncryptionError:
        raise
    except Exception as e:
        raise SyncError(f"Error general en push_local_snapshot_to_turso: {e}")
    finally:
        conn.close()
        if client is not None:
            client.close()
    return {"ok": True, "tables": tables, "skipped": False}


def pull_turso_to_local(ensure_schema=True, fast=False):
    """Descarga cambios remotos hacia SQLite local aplicando latest-wins."""

    start_time = time.perf_counter()
    if ensure_schema and not fast:
        ensure_turso_schema()

    client = _create_turso_client()
    conn = database.get_connection()
    stats = {table_name: {"inserted": 0, "updated": 0, "skipped": 0, "deferred": 0} for table_name in PULL_TABLES}
    try:
        if fast:
            last_remote_change_id = _conn_sync_state_value(conn, "last_remote_change_id")
            last_pull_at = _conn_sync_state_value(conn, "last_pull_at")
            if last_remote_change_id is None and last_pull_at:
                max_change_id = _remote_max_change_id(client)
                _conn_set_sync_state_value(conn, "last_remote_change_id", max_change_id)
                conn.commit()
                _log_sync_event(
                    f"pull fast initialized-change-cursor max_id={max_change_id} elapsed={time.perf_counter() - start_time:.3f}s"
                )
                return {"ok": True, "stats": stats, "remote_changes": 0, "skipped": True}
            if last_remote_change_id is not None:
                all_entries = _remote_change_entries(client, last_remote_change_id)
                if not all_entries:
                    _log_sync_event(
                        f"pull fast skipped no-remote-changes cursor={last_remote_change_id} elapsed={time.perf_counter() - start_time:.3f}s"
                    )
                    return {"ok": True, "stats": stats, "remote_changes": 0, "skipped": True}

                new_remote_change_id = max(entry["id"] for entry in all_entries)
                remote_entries = [
                    entry
                    for entry in all_entries
                    if entry.get("source_device_id") != getattr(database, "DEVICE_ID", "default_device_id")
                ]
                if not remote_entries:
                    _conn_set_sync_state_value(conn, "last_remote_change_id", new_remote_change_id)
                    conn.commit()
                    _log_sync_event(
                        f"pull fast skipped only-own-changes entries={len(all_entries)} new_cursor={new_remote_change_id} elapsed={time.perf_counter() - start_time:.3f}s"
                    )
                    return {"ok": True, "stats": stats, "remote_changes": 0, "skipped": True}

                rows_by_table = _rows_for_remote_changes(client, remote_entries)
                for table_name in PULL_TABLES:
                    for remote_row in rows_by_table.get(table_name, []):
                        remote_row = _decrypt_pii_fields(table_name, remote_row)
                        local_row = _prepare_local_row(conn, table_name, remote_row, client)
                        if local_row is None:
                            stats[table_name]["deferred"] += 1
                            continue
                        action = _upsert_local_by_sync_id(conn, table_name, local_row)
                        stats[table_name][action] += 1
                _conn_set_sync_state_value(conn, "last_remote_change_id", new_remote_change_id)
                _conn_set_sync_state_value(
                    conn,
                    "last_pull_at",
                    conn.execute("SELECT strftime('%Y-%m-%dT%H:%M:%fZ','now')").fetchone()[0],
                )
                conn.commit()
                _log_sync_event(
                    f"pull fast applied remote_changes={len(remote_entries)} new_cursor={new_remote_change_id} elapsed={time.perf_counter() - start_time:.3f}s"
                )
                return {
                    "ok": True,
                    "stats": stats,
                    "remote_changes": len(remote_entries),
                    "skipped": False,
                }

        last_pull_at_row = conn.execute("SELECT value FROM sync_state WHERE key = 'last_pull_at'").fetchone()
        last_pull_at = last_pull_at_row["value"] if last_pull_at_row else None

        # BATCH FETCH ALL TABLES in ONE HTTP call
        statements = []
        for table_name in PULL_TABLES:
            if last_pull_at and table_name in SYNC_ID_TABLES:
                statements.append(libsql_client.Statement(f"SELECT * FROM {table_name} WHERE updated_at >= ?", [last_pull_at]))
            else:
                statements.append(libsql_client.Statement(f"SELECT * FROM {table_name}"))
        results = client.batch(statements)

        for i, table_name in enumerate(PULL_TABLES):
            res = results[i]
            columns = res.columns
            rows = [dict(zip(columns, row)) for row in res.rows]
            
            for remote_row in rows:
                remote_row = _decrypt_pii_fields(table_name, remote_row)
                local_row = _prepare_local_row(conn, table_name, remote_row, client)
                if local_row is None:
                    stats[table_name]["deferred"] += 1
                    continue
                action = _upsert_local_by_sync_id(conn, table_name, local_row)
                stats[table_name][action] += 1
        conn.execute(
            """
            INSERT INTO sync_state (key, value)
            VALUES ('last_pull_at', strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """
        )
        if fast:
            _conn_set_sync_state_value(conn, "last_remote_change_id", _remote_max_change_id(client))
        conn.commit()
        _log_sync_event(
            f"pull full completed fast={fast} elapsed={time.perf_counter() - start_time:.3f}s"
        )
    except sqlite3.Error as e:
        conn.rollback()
        raise SyncError(f"Error en SQLite local durante pull: {e}")
    finally:
        conn.close()
        client.close()
    return {"ok": True, "stats": stats}


_sync_lock = threading.Lock()

def sync_bidirectional(fast=True):
    """Sincroniza en ambos sentidos.

    En modo rapido evita verificar todo el esquema remoto y consulta primero
    la tabla ligera de cambios.
    """
    global _sync_lock
    with _sync_lock:
        start_time = time.perf_counter()
        _log_sync_event(f"sync start fast={fast}")
        # Garantiza nuevas columnas remotas antes de pull/push. La comprobacion
        # queda cacheada y solo tiene coste en el primer sync del proceso.
        ensure_turso_schema()

        first_pull = pull_turso_to_local(ensure_schema=False, fast=fast)
        push_result = push_local_snapshot_to_turso(include_catalogs=False, ensure_schema=False)
        _log_sync_event(
            f"sync completed fast={fast} pull_skipped={first_pull.get('skipped')} push_skipped={push_result.get('skipped')} elapsed={time.perf_counter() - start_time:.3f}s"
        )
        return {
            "ok": True,
            "pushed_tables": push_result["tables"],
            "first_pull_stats": first_pull["stats"],
        }
