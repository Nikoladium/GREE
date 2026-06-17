import os
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from models import database
from services import export_service, reservation_rules, reservation_service, sync_service


class TempDatabaseTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        self.original_auto_sync = os.environ.get("AUTO_SYNC_ENABLED")
        os.environ["AUTO_SYNC_ENABLED"] = "0"
        database.DB_PATH = str(Path(self.temp_dir.name) / "test_reservas.db")
        database.init_db(verbose=False)

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        if self.original_auto_sync is None:
            os.environ.pop("AUTO_SYNC_ENABLED", None)
        else:
            os.environ["AUTO_SYNC_ENABLED"] = self.original_auto_sync
        self.temp_dir.cleanup()

    def connect(self):
        return sqlite3.connect(database.DB_PATH)

    def test_init_db_is_idempotent_and_facturacion_is_complete(self):
        database.init_db(verbose=False)
        conn = self.connect()
        cur = conn.cursor()
        missing = cur.execute(
            """
            SELECT COUNT(*)
            FROM reservas r
            WHERE NOT EXISTS (
                SELECT 1 FROM facturacion f WHERE f.reserva_id = r.id
            )
            """
        ).fetchone()[0]
        duplicate_responsibles = cur.execute(
            """
            SELECT COUNT(*)
            FROM (
                SELECT departamento_codigo, nombre, COUNT(*) AS total
                FROM responsables
                WHERE activo = 1
                GROUP BY departamento_codigo, nombre
                HAVING total > 1
            )
            """
        ).fetchone()[0]
        conn.close()
        self.assertEqual(missing, 0)
        self.assertEqual(duplicate_responsibles, 0)

    def test_reservation_without_requester_is_valid(self):
        result = reservation_rules.validate_reservation(
            space={"id": 1, "nombre": "Sala", "max_pax_menu": 10, "max_pax_coctel": 10},
            event_type={"id": 1, "nombre": "Coffee", "tipo_aforo": "coctel"},
            reservations=[],
            start_value="10:00",
            end_value="11:00",
            pax_value="2",
            department_code="2000",
            responsible_code="R2000_1",
            requester_id="",
            event_id="1",
            responsibles=[{"codigo": "R2000_1", "departamento_codigo": "2000"}],
            requesters=[],
            intolerance_fields=[],
            extra_fields=[],
        )
        self.assertTrue(result["ok"])
        self.assertIsNone(result["requester_id"])

    def test_create_reservation_without_requester_persists_null_and_billing(self):
        conn = self.connect()
        cur = conn.cursor()
        space_id = cur.execute("SELECT id FROM espacios ORDER BY id LIMIT 1").fetchone()[0]
        event_id = cur.execute("SELECT id FROM tipos_eventos WHERE activo = 1 ORDER BY id LIMIT 1").fetchone()[0]
        conn.close()

        result = reservation_service.create_reservation(
            day_date=date(2099, 1, 10),
            space_id=space_id,
            start_time="10:00",
            end_time="11:00",
            pax_value="3",
            department_code="2000",
            responsible_code="R2000_1",
            requester_id="",
            event_id=str(event_id),
            comments="",
            intolerance_fields=[],
            extra_fields=[],
        )
        self.assertTrue(result["ok"])

        conn = self.connect()
        cur = conn.cursor()
        requester_id = cur.execute(
            "SELECT solicitante_id FROM reservas WHERE id = ?",
            (result["reservation_id"],),
        ).fetchone()[0]
        billing_lines = cur.execute(
            "SELECT COUNT(*) FROM facturacion WHERE reserva_id = ?",
            (result["reservation_id"],),
        ).fetchone()[0]
        conn.close()
        self.assertIsNone(requester_id)
        self.assertGreaterEqual(billing_lines, 1)

    def test_push_without_local_changes_skips_turso_connection(self):
        conn = self.connect()
        conn.execute(
            "INSERT INTO sync_state (key, value) VALUES ('last_push_at', '2099-01-01T00:00:00.000Z')"
        )
        conn.commit()
        conn.close()

        result = sync_service.push_local_snapshot_to_turso(ensure_schema=True)

        self.assertTrue(result["ok"])
        self.assertTrue(result["skipped"])

    def test_fast_pull_without_remote_changes_only_checks_change_log(self):
        class FakeResult:
            def __init__(self, columns, rows):
                self.columns = columns
                self.rows = rows

        class FakeClient:
            def __init__(self):
                self.batch_called = False
                self.executed = []

            def execute(self, sql, args=None):
                self.executed.append((sql, args))
                if "FROM sync_changes" in sql:
                    return FakeResult(
                        ["id", "table_name", "record_sync_id", "operation", "source_device_id"],
                        [],
                    )
                raise AssertionError(f"Unexpected remote query: {sql}")

            def batch(self, statements):
                self.batch_called = True
                raise AssertionError("No table scan should run when sync_changes is empty")

            def close(self):
                pass

        conn = self.connect()
        conn.execute(
            "INSERT INTO sync_state (key, value) VALUES ('last_remote_change_id', '10')"
        )
        conn.commit()
        conn.close()

        fake_client = FakeClient()
        original_create_client = sync_service._create_turso_client
        sync_service._create_turso_client = lambda: fake_client
        try:
            result = sync_service.pull_turso_to_local(ensure_schema=False, fast=True)
        finally:
            sync_service._create_turso_client = original_create_client

        self.assertTrue(result["ok"])
        self.assertTrue(result["skipped"])
        self.assertFalse(fake_client.batch_called)
        self.assertEqual(len(fake_client.executed), 1)

    def test_export_csv_and_pdf_are_generated_outside_project(self):
        export_dir = Path(self.temp_dir.name) / "exports"
        original_export_dir = export_service._default_export_dir
        export_service._default_export_dir = lambda: export_dir
        try:
            csv_result = export_service.export_report(
                {"date_from": "2099-01-01", "date_to": "2099-01-31"},
                "csv",
                open_after=False,
            )
            pdf_result = export_service.export_report(
                {"date_from": "2099-01-01", "date_to": "2099-01-31"},
                "pdf",
                open_after=False,
            )
        finally:
            export_service._default_export_dir = original_export_dir

        self.assertTrue(csv_result["ok"])
        self.assertTrue(pdf_result["ok"])
        self.assertTrue(Path(csv_result["path"]).exists())
        self.assertTrue(Path(pdf_result["path"]).read_bytes().startswith(b"%PDF-"))

    def test_export_filters_keep_calendar_date_from_iso_datetime(self):
        result = export_service.build_report(
            {
                "date_from": "2099-01-09T23:00:00.000Z",
                "date_to": "2099-01-30T23:00:00.000Z",
            }
        )

        self.assertTrue(result["ok"])
        self.assertEqual(result["filters"]["date_from"], "2099-01-10")
        self.assertEqual(result["filters"]["date_to"], "2099-01-31")


if __name__ == "__main__":
    unittest.main()
