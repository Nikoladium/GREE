import os
import sqlite3
import sys
from datetime import date
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ["AUTO_SYNC_ENABLED"] = "0"

from models import database
from services import reservation_service, sync_service


def _count_marker(db_path, marker):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM reservas WHERE comentarios_excepcion = ?",
            (marker,),
        ).fetchone()[0]
    finally:
        conn.close()


def _billing_count_for_marker(db_path, marker):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(
            """
            SELECT COUNT(*)
            FROM facturacion f
            JOIN reservas r ON r.id = f.reserva_id
            WHERE r.comentarios_excepcion = ?
            """,
            (marker,),
        ).fetchone()[0]
    finally:
        conn.close()


def main():
    root = PROJECT_ROOT / "data" / "sync_simulation"
    root.mkdir(parents=True, exist_ok=True)
    pc_a = root / "reservas_pc_a.db"
    pc_b = root / "reservas_pc_b.db"
    for path in (pc_a, pc_b):
        if path.exists():
            path.unlink()

    original_db_path = database.DB_PATH
    marker = "SIM_SYNC_TWO_PCS"
    try:
        sync_service.ensure_turso_schema()

        database.DB_PATH = str(pc_a)
        database.init_db(verbose=False)
        sync_service.pull_turso_to_local(ensure_schema=False)

        conn = sqlite3.connect(database.DB_PATH)
        try:
            space_id = conn.execute("SELECT id FROM espacios ORDER BY id LIMIT 1").fetchone()[0]
            event_id = conn.execute(
                "SELECT id FROM tipos_eventos WHERE activo = 1 ORDER BY id LIMIT 1"
            ).fetchone()[0]
        finally:
            conn.close()

        result = reservation_service.create_reservation(
            day_date=date(2099, 3, 31),
            space_id=space_id,
            start_time="10:00",
            end_time="11:00",
            pax_value="4",
            department_code="2000",
            responsible_code="R2000_1",
            requester_id="",
            event_id=str(event_id),
            comments=marker,
            intolerance_fields=[],
            extra_fields=[],
        )
        if not result["ok"]:
            raise RuntimeError(result)

        sync_service.sync_bidirectional()

        database.DB_PATH = str(pc_b)
        database.init_db(verbose=False)
        before = _count_marker(pc_b, marker)
        pull_result = sync_service.pull_turso_to_local(ensure_schema=False)
        after = _count_marker(pc_b, marker)
        billing_lines = _billing_count_for_marker(pc_b, marker)
    finally:
        database.DB_PATH = original_db_path

    print("Simulacion dos PCs OK")
    print(f"PC A reserva marcador: {_count_marker(pc_a, marker)}")
    print(f"PC B antes de descargar: {before}")
    print(f"PC B despues de descargar: {after}")
    print(f"PC B lineas facturacion: {billing_lines}")
    print(f"Pull reservas: {pull_result['stats']['reservas']}")


if __name__ == "__main__":
    main()
