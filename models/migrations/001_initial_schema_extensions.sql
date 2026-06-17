-- Migración: 001_initial_schema_extensions.sql
-- Propósito: Ampliar esquema base con campos que se agregaron iterativamente
-- Ejecución: Requiere que esquema base ya exista (database_schema.sql)
-- Versionado: Este archivo es inmutable; cambios futuros van en nuevas migraciones

-- Extienden tipos_eventos con campos adicionales (algunos duplicaban schema base pero se repiten por robustez)
-- Campo 'tipo_aforo' ya está en schema base, pero migraciones antiguas lo añadieron aquí.

-- Nota: En un verdadero DB histórico, estos serían ALTER TABLE
-- Aquí los omitimos porque database_schema.sql ya incluye estos campos.
-- Si la migración se ejecutara en DB vieja (sin schema_schema.sql), 
-- estos ALTERs serían necesarios. Mantenemos como comentarios de referencia:

-- ALTER TABLE tipos_eventos ADD COLUMN tipo_aforo TEXT NOT NULL DEFAULT 'coctel';
-- ALTER TABLE tipos_eventos ADD COLUMN codigo TEXT;
-- ALTER TABLE tipos_eventos ADD COLUMN iva_incluido INTEGER NOT NULL DEFAULT 0;
-- ALTER TABLE tipos_eventos ADD COLUMN duracion_minutos INTEGER;
-- ALTER TABLE tipos_eventos ADD COLUMN requiere_camarero_extra INTEGER NOT NULL DEFAULT 0;
-- ALTER TABLE tipos_eventos ADD COLUMN activo INTEGER NOT NULL DEFAULT 1;
-- ALTER TABLE tipos_eventos ADD COLUMN orden INTEGER NOT NULL DEFAULT 0;
-- ALTER TABLE tipos_eventos ADD COLUMN notas_internas TEXT;

-- Extensiones a departamentos
-- ALTER TABLE departamentos ADD COLUMN descripcion TEXT;
-- ALTER TABLE departamentos ADD COLUMN activo INTEGER NOT NULL DEFAULT 1;
-- ALTER TABLE departamentos ADD COLUMN orden INTEGER NOT NULL DEFAULT 0;

-- Extensiones a responsables
-- ALTER TABLE responsables ADD COLUMN activo INTEGER NOT NULL DEFAULT 1;
-- ALTER TABLE responsables ADD COLUMN comentarios TEXT;

-- Extensiones a reservas
-- ALTER TABLE reservas ADD COLUMN solicitante_id INTEGER;

-- Notas históricas:
-- - Estas columnas ya están en database_schema.sql como parte del schema moderno.
-- - Este archivo existe para documentar el flujo histórico de migraciones.
-- - Nuevas migraciones deben ir en archivos posteriores (002_*.sql, 003_*.sql, etc.)
