-- ============================================================================
-- GREE: Schema de Base de Datos (DDL limpio, sin datos)
-- ============================================================================
-- Proposito: definicion unica y clara de todas las tablas maestras.
-- Notas: Las migraciones (ALTER TABLE) se manejan por separado en migrations/

-- Tabla: ESPACIOS (salones con limites de PAX)
CREATE TABLE IF NOT EXISTS espacios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    abreviatura TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    max_pax_menu INTEGER NOT NULL,
    max_pax_coctel INTEGER NOT NULL,
    es_comodin BOOLEAN DEFAULT 0
);

-- Tabla: TIPOS_EVENTOS (catalogo de servicios gastronomicos)
CREATE TABLE IF NOT EXISTS tipos_eventos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT UNIQUE,
    nombre TEXT NOT NULL,
    categoria TEXT NOT NULL,
    tipo_aforo TEXT NOT NULL DEFAULT 'coctel',
    precio_sin_iva REAL NOT NULL,
    iva_incluido INTEGER NOT NULL DEFAULT 0,
    duracion_minutos INTEGER,
    requiere_camarero_extra INTEGER NOT NULL DEFAULT 0,
    activo INTEGER NOT NULL DEFAULT 1,
    orden INTEGER NOT NULL DEFAULT 0,
    notas_internas TEXT
);

-- Tabla: DEPARTAMENTOS (unidades organizativas)
CREATE TABLE IF NOT EXISTS departamentos (
    codigo TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    comentarios TEXT,
    descripcion TEXT,
    activo INTEGER NOT NULL DEFAULT 1,
    orden INTEGER NOT NULL DEFAULT 0
);

-- Tabla: RESPONSABLES (personas a cargo de departamentos)
CREATE TABLE IF NOT EXISTS responsables (
    codigo TEXT PRIMARY KEY,
    departamento_codigo TEXT NOT NULL,
    nombre TEXT NOT NULL,
    activo INTEGER NOT NULL DEFAULT 1,
    comentarios TEXT,
    FOREIGN KEY (departamento_codigo) REFERENCES departamentos (codigo)
);

-- Tabla: PERSONAS (base para solicitantes y otros roles)
CREATE TABLE IF NOT EXISTS personas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT UNIQUE NOT NULL,
    email TEXT,
    telefono TEXT,
    activo INTEGER NOT NULL DEFAULT 1,
    comentarios TEXT
);

-- Tabla: DEPARTAMENTO_PERSONAS (relacion N:M con roles)
CREATE TABLE IF NOT EXISTS departamento_personas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    departamento_codigo TEXT NOT NULL,
    persona_id INTEGER NOT NULL,
    rol TEXT NOT NULL,
    es_principal INTEGER NOT NULL DEFAULT 0,
    activo INTEGER NOT NULL DEFAULT 1,
    comentarios TEXT,
    FOREIGN KEY (departamento_codigo) REFERENCES departamentos (codigo),
    FOREIGN KEY (persona_id) REFERENCES personas (id),
    UNIQUE (departamento_codigo, persona_id, rol)
);

-- Tabla: RESERVAS (nucleo de la aplicacion)
CREATE TABLE IF NOT EXISTS reservas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    hora_inicio TEXT NOT NULL,
    hora_fin TEXT NOT NULL,
    pax INTEGER NOT NULL,
    departamento_codigo TEXT NOT NULL,
    responsable_codigo TEXT NOT NULL,
    evento_id INTEGER NOT NULL,
    espacio_id INTEGER NOT NULL,
    solicitante_id INTEGER,
    comentarios_excepcion TEXT,
    estado_aprobacion TEXT NOT NULL DEFAULT 'confirmada',
    FOREIGN KEY (departamento_codigo) REFERENCES departamentos (codigo),
    FOREIGN KEY (responsable_codigo) REFERENCES responsables (codigo),
    FOREIGN KEY (evento_id) REFERENCES tipos_eventos (id),
    FOREIGN KEY (espacio_id) REFERENCES espacios (id),
    FOREIGN KEY (solicitante_id) REFERENCES personas (id)
);

-- Tabla: FACTURACION (lineas desglosadas por reserva: servicio base + extras)
CREATE TABLE IF NOT EXISTS facturacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reserva_id INTEGER NOT NULL,
    codigo_departamento TEXT NOT NULL,
    concepto TEXT,
    cantidad INTEGER NOT NULL DEFAULT 1,
    precio_unitario_aplicado REAL NOT NULL,
    total REAL NOT NULL,
    tipo_linea TEXT NOT NULL DEFAULT 'servicio',
    comentarios TEXT,
    FOREIGN KEY (reserva_id) REFERENCES reservas (id),
    FOREIGN KEY (codigo_departamento) REFERENCES departamentos (codigo)
);

-- Tabla: INTOLERANCIAS (catalogo de alergenos/dietas)
CREATE TABLE IF NOT EXISTS intolerancias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_indice INTEGER UNIQUE NOT NULL,
    codigo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    descripcion TEXT
);

-- Tabla: RESERVA_INTOLERANCIAS (intolerancias por reserva)
CREATE TABLE IF NOT EXISTS reserva_intolerancias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reserva_id INTEGER NOT NULL,
    intolerancia_id INTEGER NOT NULL,
    pax INTEGER NOT NULL CHECK (pax > 0),
    FOREIGN KEY (reserva_id) REFERENCES reservas (id) ON DELETE CASCADE,
    FOREIGN KEY (intolerancia_id) REFERENCES intolerancias (id),
    UNIQUE (reserva_id, intolerancia_id)
);

-- Tabla: EVENTO_COMPONENTES (detalles de servicios: entradas, platos, etc.)
CREATE TABLE IF NOT EXISTS evento_componentes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evento_id INTEGER NOT NULL,
    grupo TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    orden INTEGER NOT NULL DEFAULT 0,
    es_nota_interna INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (evento_id) REFERENCES tipos_eventos (id) ON DELETE CASCADE,
    UNIQUE (evento_id, grupo, descripcion)
);

-- Tabla: EVENTO_EXTRAS (adicionales con precio)
CREATE TABLE IF NOT EXISTS evento_extras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evento_id INTEGER NOT NULL,
    codigo TEXT NOT NULL,
    nombre TEXT NOT NULL,
    precio_sin_iva REAL NOT NULL,
    aplica_por_pax INTEGER NOT NULL DEFAULT 1,
    activo INTEGER NOT NULL DEFAULT 1,
    orden INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (evento_id) REFERENCES tipos_eventos (id) ON DELETE CASCADE,
    UNIQUE (evento_id, codigo)
);

-- Tabla: RESERVA_EVENTO_EXTRAS (extras seleccionados en reserva)
CREATE TABLE IF NOT EXISTS reserva_evento_extras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reserva_id INTEGER NOT NULL,
    extra_id INTEGER NOT NULL,
    cantidad INTEGER NOT NULL DEFAULT 1,
    precio_unitario_aplicado REAL NOT NULL,
    FOREIGN KEY (reserva_id) REFERENCES reservas (id) ON DELETE CASCADE,
    FOREIGN KEY (extra_id) REFERENCES evento_extras (id),
    UNIQUE (reserva_id, extra_id)
);

-- ============================================================================
-- INDICES (para performance)
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_reserva_intolerancias_reserva
ON reserva_intolerancias (reserva_id);

CREATE INDEX IF NOT EXISTS idx_reserva_intolerancias_intolerancia
ON reserva_intolerancias (intolerancia_id);

CREATE INDEX IF NOT EXISTS idx_reservas_fecha
ON reservas (fecha);

CREATE INDEX IF NOT EXISTS idx_reservas_fecha_espacio
ON reservas (fecha, espacio_id);

CREATE INDEX IF NOT EXISTS idx_reservas_solicitante
ON reservas (solicitante_id);

CREATE INDEX IF NOT EXISTS idx_departamentos_activo
ON departamentos (activo, orden, codigo);

CREATE INDEX IF NOT EXISTS idx_responsables_departamento
ON responsables (departamento_codigo, activo);

CREATE UNIQUE INDEX IF NOT EXISTS idx_responsables_departamento_nombre_activo
ON responsables (departamento_codigo, nombre)
WHERE activo = 1;

CREATE INDEX IF NOT EXISTS idx_departamento_personas_departamento
ON departamento_personas (departamento_codigo, rol, activo);

CREATE INDEX IF NOT EXISTS idx_departamento_personas_persona
ON departamento_personas (persona_id);

CREATE UNIQUE INDEX IF NOT EXISTS idx_tipos_eventos_codigo
ON tipos_eventos (codigo)
WHERE codigo IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_tipos_eventos_categoria
ON tipos_eventos (categoria, activo, orden);

CREATE INDEX IF NOT EXISTS idx_evento_componentes_evento
ON evento_componentes (evento_id, orden);

CREATE INDEX IF NOT EXISTS idx_evento_extras_evento
ON evento_extras (evento_id, activo, orden);

CREATE INDEX IF NOT EXISTS idx_reserva_evento_extras_reserva
ON reserva_evento_extras (reserva_id);

-- Tabla: MODIFICACIONES_PENDIENTES (sistema de aprobacion de cambios)
CREATE TABLE IF NOT EXISTS modificaciones_pendientes (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    reserva_id             INTEGER NOT NULL,
    reserva_sync_id        TEXT NOT NULL,
    fecha_reserva          TEXT NOT NULL,
    tipo_cambio            TEXT NOT NULL,
    descripcion            TEXT NOT NULL,
    valores_anteriores     TEXT NOT NULL,
    valores_nuevos         TEXT NOT NULL,
    precio_anterior        REAL NOT NULL,
    precio_nuevo           REAL NOT NULL,
    diferencia_precio      REAL NOT NULL,
    estado                 TEXT NOT NULL DEFAULT 'pendiente',
    dispositivo_origen     TEXT NOT NULL,
    rol_origen             TEXT NOT NULL,
    fecha_modificacion     TEXT NOT NULL,
    dispositivo_resolucion TEXT,
    rol_resolucion         TEXT,
    fecha_resolucion       TEXT,
    sync_id                TEXT,
    created_at             TEXT,
    updated_at             TEXT,
    deleted_at             TEXT,
    source_device_id       TEXT,
    FOREIGN KEY (reserva_id) REFERENCES reservas(id)
);
