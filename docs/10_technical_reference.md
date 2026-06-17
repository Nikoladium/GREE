# GuÃ­a TÃ©cnica

PropÃ³sito: referencia tÃ©cnica detallada para desarrolladores que trabajen sobre el proyecto.

1) Alcance
- DescripciÃ³n: informaciÃ³n precisa de los mÃ³dulos, sus responsabilidades y puntos de integraciÃ³n.
- Usos: debugging, cambios de lÃ³gica, refactor y despliegues.

2) Estructura del proyecto (resumen tÃ©cnico)
- Capa de vistas: `views/` â€” ficheros Flet UI.
  - `views/pages/calendar/calendar_module.py` â€” coordinador del calendario.
  - `views/pages/calendar/reservation_form.py` â€” construcciÃ³n del formulario y editor.
  - `views/pages/events_page.py` â€” listado y detalles de servicios.
- Capa de controladores: `services/` â€” servicios y reglas.
  - `services/reservation_service.py` â€” operaciones de negocio (crear/editar/cancelar reservas).
  - `services/reservation_rules.py` â€” validaciones de negocio.
  - `services/calendar_service.py` â€” lecturas del calendario (nuevo, separaciÃ³n de responsabilidades).
- Capa de modelos: `models/` â€” acceso a datos (SQL/SQLite).
  - `models/reservation_repository.py` â€” consultas y mutaciones sobre `reservas`.
  - `models/department_repository.py` â€” fuente Ãºnica para departamentos.
  - `models/database.py` â€” `get_connection()` e `init_db()`.
- Utilidades UI compartidas: `views/components/ui_helpers.py` â€” `create_border`, `format_price`, `format_extra`.

3) Puntos de refactor recientes (referencias concretas)
- Se aÃ±adiÃ³ `services/calendar_service.py` para evitar import directo de repositorios desde la UI. Revisa `views/pages/calendar/calendar_module.py` que ahora importa `calendar_service`.
- Se creÃ³ `views/components/ui_helpers.py` y se movieron:
  - `create_border` desde `views/pages/calendar/ui_helpers.py`.
  - `format_price` y `format_extra` desde `views/pages/events_page.py`.
- Se unificÃ³ la fuente de `fetch_departments()` en `models/department_repository.py`. `models/reservation_repository.py` delega a `department_repository` para compatibilidad.
- Se redujo duplicaciÃ³n en `views/pages/calendar/reservation_form.py` mediante `create_reservation_controls()`.
- Se redujo duplicaciÃ³n en `services/reservation_service.py` mediante `_prepare_reservation_context()`.
- Se desacoplaron reglas de negocio (services/reservation_rules.py) de controles Flet: ahora `parse_intolerance_counts()` y `parse_selected_extras()` aceptan DTOs simples (listas de dicts), no tuplas con controles. La vista construye estos DTOs antes de llamar al servicio.
  - DTOs de intolerancias: `[{"id": <id>, "value": <str|int>}, ...]`
  - DTOs de extras: `[{"extra": <dict>, "value": <any>}, ...]`
  - Beneficio: reglas de negocio testables sin mocking de Flet; UI completamente independiente de lÃ³gica.

4) PatrÃ³n de DTOs (desacoplamiento Reglas â†” UI)
- Las reglas de validaciÃ³n (`services/reservation_rules.py`) reciben DTOs simples (listas de dicts) en lugar de objetos Flet.
- ConstrucciÃ³n de DTOs en la vista (`views/pages/calendar/calendar_module.py`):
  ```python
  # En save_reservation y update_reservation:
  intolerance_dtos = [
      {"id": item[0], "value": (item[1].value if item[1] is not None else None)}
      for item in (intolerance_fields or [])
  ]
  extra_dtos = [
      {"extra": item[0], "value": (item[1].value if item[1] is not None else None)}
      for item in (extra_fields or [])
  ]
  ```
- Ventajas:
  - Las reglas pueden testearse sin mocking de Flet.
  - Las vistas no exponen detalles internos de controles UI.
  - FÃ¡cil aÃ±adir nuevas UI (web, CLI, etc.) sin cambiar reglas.

5) GuÃ­a rÃ¡pida de cambios (para desarrolladores)
- Para aÃ±adir un nuevo campo en el formulario de reserva:
  1. Actualizar `views/pages/calendar/reservation_form.py` en `create_reservation_controls()` (secciÃ³n tÃ©cnica).
  2. Ajustar `services/reservation_service.py` para procesar el nuevo campo en `create_reservation()` y `update_reservation()` -> preferir aÃ±adir parsing/normalizaciÃ³n en `_prepare_reservation_context()` o similar.
  3. Cambios de persistencia en `models/reservation_repository.py` (aÃ±adir columna y migraciÃ³n en `models/database.py`).
  4. AÃ±adir nota de cambio en `docs/00_guia_general_de_mantenimiento.md` y en este archivo con fecha y resumen.

6) Tests manuales recomendados post-cambio
- Ejecutar la app y probar creaciÃ³n/ediciÃ³n/cancelaciÃ³n de reserva en UI.
- Verificar que `event extras` aparecen y se guardan.
- Verificar que intolerancias se cargan y se guardan correctamente.
- Ejecutar `py -m py_compile` sobre los ficheros modificados.
- Tests unitarios de `parse_intolerance_counts()` y `parse_selected_extras()` (prÃ³ximas tareas) sin dependencias de Flet.

7) Migraciones y compatibilidad
- Evitar eliminar columnas sin migraciÃ³n. Usar `models/database.py` para ALTER TABLE donde sea necesario, manteniendo compatibilidad hacia atrÃ¡s.

8) Notas para integraciones futuras
- Si se aÃ±ade cache o sincronizaciÃ³n remota, implementar un adaptador en `services/calendar_service.py` (o capa de repositorio) para no tocar las vistas.

---

Registro de cambios:
- 2026-06-09: Normalizacion de fechas de reportes de facturacion como fecha de calendario (`YYYY-MM-DD`); si Flet/API entrega un ISO datetime con zona horaria, se convierte primero a fecha local para evitar el salto al dia anterior. (Autor: Codex)
- 2026-05-23: AÃ±adidos `calendar_service`, `ui_helpers`, refactors en `reservation_service` y `reservation_form`. Desacopladas reglas de UI mediante DTOs. (Autor: Copilot)

