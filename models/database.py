"""Conexion, esquema, migraciones y carga inicial de la base de datos."""

import logging
import os
import sqlite3
import socket
import uuid
from functools import wraps
from pathlib import Path

import sys
from dotenv import load_dotenv

from models import database_seeding

OS_DEVICE_ID = os.environ.get("DEVICE_ID")

IS_FROZEN = getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')

if IS_FROZEN:
    env_path = os.path.join(sys._MEIPASS, '.env')
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

DB_PROVIDER = os.getenv("DB_PROVIDER", "sqlite").strip().lower()
TURSO_URL = os.getenv("TURSO_URL", "").strip()
TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "").strip()

_DB_PATH_ENV = os.getenv("DB_PATH", "reservas_local.db").strip()

if Path(_DB_PATH_ENV).is_absolute():
    DB_PATH = str(Path(_DB_PATH_ENV))
else:
    if IS_FROZEN:
        app_data_dir = os.getenv("APPDATA")
        if app_data_dir:
            gree_dir = Path(app_data_dir) / "GREE"
            gree_dir.mkdir(parents=True, exist_ok=True)
            DB_PATH = str(gree_dir / _DB_PATH_ENV)
        else:
            exe_dir = Path(sys.executable).parent
            DB_PATH = str(exe_dir / _DB_PATH_ENV)
    else:
        BASE_DIR = Path(__file__).parent
        PROJECT_ROOT = BASE_DIR.parent
        DB_PATH = str(PROJECT_ROOT / _DB_PATH_ENV)

BASE_DIR = Path(__file__).parent
SCHEMA_PATH = (Path(sys._MEIPASS) / "models" / "database_schema.sql") if IS_FROZEN else (BASE_DIR / "database_schema.sql")
MIGRATIONS_DIR = (Path(sys._MEIPASS) / "models" / "migrations") if IS_FROZEN else (BASE_DIR / "migrations")

_RESOLVED_DEVICE_ID = None
if OS_DEVICE_ID:
    _RESOLVED_DEVICE_ID = OS_DEVICE_ID.strip()
else:
    try:
        if Path(DB_PATH).exists():
            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sync_state'")
                if cursor.fetchone():
                    row = cursor.execute("SELECT value FROM sync_state WHERE key = 'device_id'").fetchone()
                    if row:
                        _RESOLVED_DEVICE_ID = row["value"]
    except Exception:
        pass

if not _RESOLVED_DEVICE_ID:
    import random
    import string
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    try:
        hostname = socket.gethostname()
    except Exception:
        hostname = "device"
    _RESOLVED_DEVICE_ID = f"{hostname.strip()}-{suffix}"

DEVICE_ID = _RESOLVED_DEVICE_ID


class DatabaseError(Exception):
    """Error controlado de base de datos."""


def _get_sqlite_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _get_turso_connection():
    if not TURSO_URL or not TURSO_AUTH_TOKEN:
        raise DatabaseError(
            "DB_PROVIDER=turso requiere TURSO_URL y TURSO_AUTH_TOKEN en el entorno."
        )
    raise DatabaseError(
        "El adaptador Turso todavia no esta activado. "
        "La app sigue usando SQLite local hasta implementar la compatibilidad libSQL."
    )


def get_connection():
    if DB_PROVIDER == "sqlite":
        return _get_sqlite_connection()
    if DB_PROVIDER == "turso":
        return _get_turso_connection()
    raise DatabaseError(f"DB_PROVIDER no soportado: {DB_PROVIDER!r}")


def with_db_session(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = get_connection()
        try:
            result = func(conn, *args, **kwargs)
            conn.commit()
            return result
        except sqlite3.Error as exc:
            conn.rollback()
            logging.error("Database error in %s: %s", func.__name__, exc)
            raise DatabaseError(f"Error de base de datos: {exc}") from exc
        finally:
            conn.close()

    return wrapper


def _execute_sql_script(cursor, sql_text):
    cursor.executescript(sql_text)


def _apply_schema(cursor):
    _execute_sql_script(cursor, SCHEMA_PATH.read_text(encoding="utf-8"))


def _column_exists(cursor, table_name, column_name):
    columns = [row[1] for row in cursor.execute(f"PRAGMA table_info({table_name})").fetchall()]
    return column_name in columns


def _add_column_if_missing(cursor, table_name, column_name, column_sql):
    if not _column_exists(cursor, table_name, column_name):
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_sql}")


def utc_now_sql():
    return "strftime('%Y-%m-%dT%H:%M:%fZ','now')"


def new_sync_id():
    return uuid.uuid4().hex


def _ensure_sync_columns(cursor):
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
            "created_at": "TEXT",
            "updated_at": "TEXT",
            "deleted_at": "TEXT",
            "source_device_id": "TEXT",
        },
    }
    for table_name, columns in sync_columns.items():
        for column_name, column_sql in columns.items():
            _add_column_if_missing(cursor, table_name, column_name, column_sql)


def _backfill_sync_metadata(cursor):
    sync_tables = [
        "personas",
        "departamento_personas",
        "reservas",
        "facturacion",
        "reserva_intolerancias",
        "reserva_evento_extras",
        "modificaciones_pendientes",
    ]
    for table_name in sync_tables:
        rows = cursor.execute(
            f"SELECT id FROM {table_name} WHERE sync_id IS NULL OR sync_id = ''"
        ).fetchall()
        cursor.executemany(
            f"UPDATE {table_name} SET sync_id = ? WHERE id = ?",
            [(new_sync_id(), row[0]) for row in rows],
        )
        cursor.execute(
            f"""
            UPDATE {table_name}
            SET
                created_at = COALESCE(created_at, {utc_now_sql()}),
                updated_at = COALESCE(updated_at, created_at, {utc_now_sql()}),
                source_device_id = COALESCE(source_device_id, ?)
            """,
            (DEVICE_ID,),
        )

    cursor.execute(
        """
        UPDATE departamento_personas
        SET persona_sync_id = (
            SELECT p.sync_id
            FROM personas p
            WHERE p.id = departamento_personas.persona_id
        )
        WHERE persona_sync_id IS NULL OR persona_sync_id = ''
        """
    )
    for table_name in ("facturacion", "reserva_intolerancias", "reserva_evento_extras"):
        cursor.execute(
            f"""
            UPDATE {table_name}
            SET reserva_sync_id = (
                SELECT r.sync_id
                FROM reservas r
                WHERE r.id = {table_name}.reserva_id
            )
            WHERE reserva_sync_id IS NULL OR reserva_sync_id = ''
            """
        )
    cursor.execute(
        """
        UPDATE reservas
        SET solicitante_sync_id = (
            SELECT p.sync_id
            FROM personas p
            WHERE p.id = reservas.solicitante_id
        )
        WHERE solicitante_id IS NOT NULL
          AND (solicitante_sync_id IS NULL OR solicitante_sync_id = '')
        """
    )


def _ensure_sync_tables(cursor):
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sync_state (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        INSERT OR IGNORE INTO sync_state (key, value)
        VALUES ('device_id', ?)
        """,
        (DEVICE_ID,)
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sync_errors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            context TEXT NOT NULL,
            message TEXT NOT NULL
        )
        """
    )


def _ensure_sync_indexes(cursor):
    for table_name in (
        "personas",
        "departamento_personas",
        "reservas",
        "facturacion",
        "reserva_intolerancias",
        "reserva_evento_extras",
        "modificaciones_pendientes",
    ):
        cursor.execute(
            f"""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_{table_name}_sync_id
            ON {table_name} (sync_id)
            WHERE sync_id IS NOT NULL
            """
        )
        cursor.execute(
            f"""
            CREATE INDEX IF NOT EXISTS idx_{table_name}_updated_at
            ON {table_name} (updated_at)
            """
        )


def _ensure_sync_metadata(cursor):
    _ensure_sync_columns(cursor)
    _backfill_sync_metadata(cursor)
    _ensure_sync_tables(cursor)
    _ensure_sync_indexes(cursor)


def _ensure_legacy_columns(cursor):
    """Compatibilidad para bases creadas antes del schema SQL actual."""
    legacy_columns = {
        "tipos_eventos": {
            "tipo_aforo": "TEXT NOT NULL DEFAULT 'coctel'",
            "codigo": "TEXT",
            "iva_incluido": "INTEGER NOT NULL DEFAULT 0",
            "duracion_minutos": "INTEGER",
            "requiere_camarero_extra": "INTEGER NOT NULL DEFAULT 0",
            "activo": "INTEGER NOT NULL DEFAULT 1",
            "orden": "INTEGER NOT NULL DEFAULT 0",
            "notas_internas": "TEXT",
        },
        "departamentos": {
            "descripcion": "TEXT",
            "activo": "INTEGER NOT NULL DEFAULT 1",
            "orden": "INTEGER NOT NULL DEFAULT 0",
        },
        "responsables": {
            "activo": "INTEGER NOT NULL DEFAULT 1",
            "comentarios": "TEXT",
        },
        "reservas": {
            "solicitante_id": "INTEGER",
            "estado_aprobacion": "TEXT NOT NULL DEFAULT 'confirmada'",
        },
        "facturacion": {
            "concepto": "TEXT",
            "cantidad": "INTEGER NOT NULL DEFAULT 1",
            "tipo_linea": "TEXT NOT NULL DEFAULT 'servicio'",
        },
    }
    for table_name, columns in legacy_columns.items():
        for column_name, column_sql in columns.items():
            _add_column_if_missing(cursor, table_name, column_name, column_sql)


def _apply_migrations(cursor):
    if not MIGRATIONS_DIR.exists():
        return
    for migration_path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        sql_text = migration_path.read_text(encoding="utf-8")
        statements = [
            line
            for line in sql_text.splitlines()
            if line.strip() and not line.strip().startswith("--")
        ]
        if statements:
            _execute_sql_script(cursor, "\n".join(statements))


def init_db(verbose=True):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        _apply_schema(cursor)
        _ensure_legacy_columns(cursor)
        _ensure_sync_metadata(cursor)
        _apply_migrations(cursor)
        conn.commit()
    finally:
        conn.close()

    conn = get_connection()
    try:
        cursor = conn.cursor()
        database_seeding.run_all_seeds(cursor, verbose=verbose)
        _ensure_sync_metadata(cursor)
        conn.commit()
    finally:
        conn.close()

    if verbose:
        print("Base de datos inicializada con exito y esquema creado.")
