# Scripts legacy

Estos scripts se conservan solo como referencia historica. No forman parte del
flujo normal de la aplicacion.

No ejecutarlos contra la base de datos real sin revisarlos antes:

- `clean_db.py`
- `dump_data.py`
- `extract_eventos.py`
- `refactor_repos.py`
- `models_seed.py`

El flujo actual de inicializacion usa:

- `models/database.py`
- `models/database_schema.sql`
- `models/database_seeding.py`
- `data/seeds/*.json`
