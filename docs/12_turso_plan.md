'# Plan Turso

El proyecto ya tiene una frontera unica de conexion en `models/database.py`.
Hoy el proveedor activo debe ser `sqlite`, para mantener estable la app local.

## Estado actual

- `DB_PROVIDER=sqlite` usa `DB_PATH` y conserva el comportamiento existente.
- La app sigue usando SQLite local como base principal de trabajo.
- Turso ya puede inicializarse como base remota compartida desde `scripts/sync_now.py`.
- La app lanza sincronizacion bidireccional automatica en segundo plano tras
  crear, editar o cancelar reservas, y tras agregar/quitar solicitantes.
- El schema base esta centralizado en `models/database_schema.sql`.
- Las tablas locales criticas tienen `sync_id`, `created_at`, `updated_at`,
  `deleted_at` y `source_device_id` para preparar sincronizacion local-first.
- Turso mantiene una tabla ligera `sync_changes` con `id`, `changed_at`,
  `table_name`, `record_sync_id`, `operation` y `source_device_id`. La app
  guarda en SQLite local `last_remote_change_id` y, en modo rapido, consulta
  solo `sync_changes WHERE id > last_remote_change_id`. Si no devuelve filas,
  no lee tablas operativas remotas.
- Cuando el push sube cambios locales, escribe la fila afectada en su tabla
  real y registra el cambio en `sync_changes`.
- La regla de conflicto acordada es: gana el cambio con `updated_at` mas reciente.

## Ejecutar bootstrap

Con `.env` configurado:

```powershell
.\venv\Scripts\python.exe scripts\sync_now.py
```

Esto crea/prepara el schema remoto y sube el estado local actual como punto de
partida.

## Sincronizacion automatica

La sincronizacion automatica se controla desde `.env`:

```text
AUTO_SYNC_ENABLED=1
AUTO_SYNC_DELAY_SECONDS=1.5
```

El guardado local siempre ocurre primero. Despues la app intenta sincronizar
contra Turso en segundo plano: baja cambios remotos, sube cambios locales y
vuelve a bajar para cerrar el ciclo. Si falla internet, la app no se bloquea.

Comandos utiles:

```powershell
.\venv\Scripts\python.exe scripts\sync_bidirectional.py
.\venv\Scripts\python.exe scripts\pull_from_turso.py
.\venv\Scripts\python.exe scripts\simulate_two_pcs_sync.py
```

## Proximo paso tecnico

1. Agregar un boton/estado visual de sincronizacion en la UI.
2. Probar dos PCs reales creando reservas distintas sin internet y reconciliando al volver la conexion.
3. Cubrir conflictos reales de reserva con tests automatizados.

## Riesgo principal

La sincronizacion bidireccional ya existe, pero sigue siendo una primera
version. No se debe poner `DB_PROVIDER=turso` para uso normal: el flujo correcto
es mantener SQLite local y sincronizar contra Turso mediante servicios de sync.
