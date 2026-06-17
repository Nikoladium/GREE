import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from models.database import DB_PATH, init_db


CHECKS = {
    "reservas_sin_facturacion": """
        SELECT COUNT(*)
        FROM reservas r
        WHERE NOT EXISTS (
            SELECT 1 FROM facturacion f WHERE f.reserva_id = r.id
              AND f.deleted_at IS NULL
        )
          AND r.deleted_at IS NULL
    """,
    "facturacion_huerfana": """
        SELECT COUNT(*)
        FROM facturacion f
        LEFT JOIN reservas r ON r.id = f.reserva_id
        WHERE r.id IS NULL
          AND f.deleted_at IS NULL
    """,
    "intolerancias_huerfanas": """
        SELECT COUNT(*)
        FROM reserva_intolerancias ri
        LEFT JOIN reservas r ON r.id = ri.reserva_id
        WHERE r.id IS NULL
          AND ri.deleted_at IS NULL
    """,
    "extras_huerfanos": """
        SELECT COUNT(*)
        FROM reserva_evento_extras re
        LEFT JOIN reservas r ON r.id = re.reserva_id
        WHERE r.id IS NULL
          AND re.deleted_at IS NULL
    """,
    "responsables_duplicados_activos": """
        SELECT COUNT(*)
        FROM (
            SELECT departamento_codigo, nombre, COUNT(*) AS total
            FROM responsables
            WHERE activo = 1
            GROUP BY departamento_codigo, nombre
            HAVING total > 1
        )
    """,
}


def main():
    init_db(verbose=False)
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        failures = []
        for name, query in CHECKS.items():
            value = cursor.execute(query).fetchone()[0]
            status = "OK" if value == 0 else "FAIL"
            print(f"{status} {name}: {value}")
            if value != 0:
                failures.append(name)
        reservas = cursor.execute("SELECT COUNT(*) FROM reservas WHERE deleted_at IS NULL").fetchone()[0]
        departamentos = cursor.execute("SELECT COUNT(*) FROM departamentos WHERE activo = 1").fetchone()[0]
        print(f"INFO reservas: {reservas}")
        print(f"INFO departamentos_activos: {departamentos}")
    finally:
        conn.close()

    if failures:
        print("Healthcheck con fallos:", ", ".join(failures))
        return 1
    print("Healthcheck correcto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
