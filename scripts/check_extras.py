import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.database import init_db, get_connection, DB_PATH
from models.reservation_repository import fetch_event_extras

print("cwd:", os.getcwd())
print("DB_PATH:", DB_PATH, "exists:", os.path.exists(DB_PATH))

init_db()
conn = get_connection()
for code in ("COF1", "COF2", "COF3", "COF4"):
    row = conn.execute(
        "SELECT id FROM tipos_eventos WHERE codigo = ?", (code,)
    ).fetchone()
    if not row:
        print(code, "NOT IN DB")
        continue
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM evento_extras WHERE evento_id = ? AND activo = 1",
        (row["id"],),
    ).fetchone()["n"]
    fetched = fetch_event_extras(row["id"])
    print(code, "id=", row["id"], "db_count=", count, "fetch_len=", len(fetched))
conn.close()
