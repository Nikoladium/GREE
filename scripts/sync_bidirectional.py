import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services import sync_service


def main():
    result = sync_service.sync_bidirectional()
    print("Sincronizacion bidireccional OK")
    print("Tablas subidas:", ", ".join(result["pushed_tables"]))
    print("Descarga:")
    for table_name, stats in result["pull_stats"].items():
        print(
            f"{table_name}: "
            f"inserted={stats['inserted']} "
            f"updated={stats['updated']} "
            f"skipped={stats['skipped']} "
            f"deferred={stats['deferred']}"
        )


if __name__ == "__main__":
    main()
