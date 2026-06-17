"""
Módulo de Seeding de Base de Datos (database_seeding.py)

Responsabilidad: Leer catálogos desde archivos JSON y ejecutar upserts idempotentes.

Separación de concerns:
- database.py: esquema + migraciones + orquestación
- database_seeding.py: lógica de upsert + lectura de JSON
- data/seeds/*.json: fuente única de verdad para datos maestros
"""

import json
import os
from pathlib import Path

from config.coffee_extras import COFFEE_BREAK_CODES, COFFEE_BREAK_EXTRAS


def load_seed_file(filename):
    """Lee un archivo JSON de seed data."""
    seed_path = Path(__file__).parent.parent / "data" / "seeds" / filename
    if not seed_path.exists():
        raise FileNotFoundError(f"Seed file not found: {seed_path}")
    with open(seed_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _extras_for_evento(evento):
    """Coffee 2/3/4 comparten los mismos extras opcionales de catalogo."""
    if evento["codigo"] in COFFEE_BREAK_CODES:
        return COFFEE_BREAK_EXTRAS
    return evento.get("extras", [])


def seed_espacios(cursor):
    """Upsert idempotente de espacios."""
    espacios = load_seed_file("espacios.json")
    cursor.execute("SELECT COUNT(*) FROM espacios")
    if cursor.fetchone()[0] > 0:
        return  # Ya existen datos
    
    cursor.executemany('''
        INSERT INTO espacios (abreviatura, nombre, max_pax_menu, max_pax_coctel, es_comodin)
        VALUES (?, ?, ?, ?, ?)
    ''', [(e["abreviatura"], e["nombre"], e["max_pax_menu"], e["max_pax_coctel"], e["es_comodin"]) 
          for e in espacios])


def seed_tipos_eventos(cursor):
    """Upsert idempotente de tipos_eventos con componentes y extras."""
    eventos = load_seed_file("tipos_eventos.json")
    
    for evento in eventos:
        # Upsert evento
        existing = cursor.execute(
            "SELECT id FROM tipos_eventos WHERE codigo = ?",
            (evento["codigo"],),
        ).fetchone()
        
        if existing:
            evento_id = existing[0]
            cursor.execute(
                """
                UPDATE tipos_eventos
                SET nombre = ?, categoria = ?, tipo_aforo = ?, precio_sin_iva = ?,
                    iva_incluido = ?, duracion_minutos = ?, requiere_camarero_extra = ?,
                    activo = ?, orden = ?, notas_internas = ?
                WHERE id = ?
                """,
                (
                    evento["nombre"],
                    evento["categoria"],
                    evento["tipo_aforo"],
                    evento["precio_sin_iva"],
                    evento["iva_incluido"],
                    evento["duracion_minutos"],
                    evento["requiere_camarero_extra"],
                    evento["activo"],
                    evento["orden"],
                    evento["notas_internas"],
                    evento_id,
                ),
            )
        else:
            cursor.execute(
                """
                INSERT INTO tipos_eventos (
                    codigo, nombre, categoria, tipo_aforo, precio_sin_iva,
                    iva_incluido, duracion_minutos, requiere_camarero_extra,
                    activo, orden, notas_internas
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evento["codigo"],
                    evento["nombre"],
                    evento["categoria"],
                    evento["tipo_aforo"],
                    evento["precio_sin_iva"],
                    evento["iva_incluido"],
                    evento["duracion_minutos"],
                    evento["requiere_camarero_extra"],
                    evento["activo"],
                    evento["orden"],
                    evento["notas_internas"],
                ),
            )
            evento_id = cursor.lastrowid
        
        # Upsert componentes
        cursor.execute("DELETE FROM evento_componentes WHERE evento_id = ?", (evento_id,))
        if evento.get("componentes"):
            cursor.executemany(
                """
                INSERT OR IGNORE INTO evento_componentes (
                    evento_id, grupo, descripcion, orden, es_nota_interna
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [(evento_id, c["grupo"], c["descripcion"], c["orden"], c["es_nota_interna"]) 
                 for c in evento["componentes"]]
            )
        
        # Upsert extras
        cursor.execute(
            """
            DELETE FROM evento_extras
            WHERE evento_id = ?
              AND NOT EXISTS (
                  SELECT 1 FROM reserva_evento_extras
                  WHERE reserva_evento_extras.extra_id = evento_extras.id
              )
            """,
            (evento_id,),
        )
        cursor.execute("UPDATE evento_extras SET activo = 0 WHERE evento_id = ?", (evento_id,))
        
        for extra in _extras_for_evento(evento):
            cursor.execute(
                """
                INSERT INTO evento_extras (
                    evento_id, codigo, nombre, precio_sin_iva,
                    aplica_por_pax, activo, orden
                )
                VALUES (?, ?, ?, ?, ?, 1, ?)
                ON CONFLICT(evento_id, codigo) DO UPDATE SET
                    nombre = excluded.nombre,
                    precio_sin_iva = excluded.precio_sin_iva,
                    aplica_por_pax = excluded.aplica_por_pax,
                    activo = 1,
                    orden = excluded.orden
                """,
                (evento_id, extra["codigo"], extra["nombre"], extra["precio_sin_iva"], 
                 extra["aplica_por_pax"], extra["orden"]),
            )


def upsert_persona(cursor, nombre, comentarios=None):
    """Helpers interno: upsert persona y devuelve ID."""
    cursor.execute(
        """
        INSERT INTO personas (nombre, comentarios, activo)
        VALUES (?, ?, 1)
        ON CONFLICT(nombre) DO UPDATE SET activo = 1
        """,
        (nombre, comentarios),
    )
    cursor.execute("SELECT id FROM personas WHERE nombre = ?", (nombre,))
    return cursor.fetchone()[0]


def seed_departamentos_responsables_personas(cursor):
    """Upsert idempotente de departamentos, responsables, personas y relaciones."""
    data = load_seed_file("departamentos_responsables_personas.json")
    
    for entry in data:
        departamento = entry["departamento"]
        
        # Upsert departamento
        cursor.execute(
            """
            INSERT INTO departamentos (codigo, nombre, descripcion, comentarios, activo, orden)
            VALUES (?, ?, ?, '', 1, ?)
            ON CONFLICT(codigo) DO UPDATE SET
                nombre = excluded.nombre,
                descripcion = excluded.descripcion,
                activo = 1,
                orden = excluded.orden
            """,
            (departamento["codigo"], departamento["nombre"], departamento["descripcion"], 
             departamento["orden"] * 10),
        )
        
        # Upsert responsables. Desactiva codigos antiguos del mismo nombre para
        # evitar duplicados visibles si se ejecuto un seed anterior.
        for responsable in entry["responsables"]:
            cursor.execute(
                """
                UPDATE responsables
                SET activo = 0
                WHERE departamento_codigo = ?
                  AND nombre = ?
                  AND codigo <> ?
                """,
                (departamento["codigo"], responsable["nombre"], responsable["codigo"]),
            )
            cursor.execute(
                """
                INSERT INTO responsables (codigo, departamento_codigo, nombre, activo)
                VALUES (?, ?, ?, 1)
                ON CONFLICT(codigo) DO UPDATE SET
                    departamento_codigo = excluded.departamento_codigo,
                    nombre = excluded.nombre,
                    activo = 1
                """,
                (responsable["codigo"], departamento["codigo"], responsable["nombre"]),
            )
            persona_id = upsert_persona(cursor, responsable["nombre"], 
                                       "Responsable impreso en la hoja de departamentos.")
            cursor.execute(
                """
                INSERT INTO departamento_personas (
                    departamento_codigo, persona_id, rol, es_principal, activo
                )
                VALUES (?, ?, 'responsable', ?, 1)
                ON CONFLICT(departamento_codigo, persona_id, rol) DO UPDATE SET
                    es_principal = excluded.es_principal, activo = 1
                """,
                (departamento["codigo"], persona_id, responsable.get("es_principal", 0)),
            )
        
        # Upsert solicitantes
        for solicitante in entry["solicitantes"]:
            persona_id = upsert_persona(cursor, solicitante["nombre"], 
                                       solicitante.get("comentarios", ""))
            cursor.execute(
                """
                INSERT INTO departamento_personas (
                    departamento_codigo, persona_id, rol, es_principal, activo
                )
                VALUES (?, ?, 'solicitante', 1, 1)
                ON CONFLICT(departamento_codigo, persona_id, rol) DO UPDATE SET
                    activo = 1
                """,
                (departamento["codigo"], persona_id),
            )


def seed_intolerancias(cursor):
    """Upsert idempotente de intolerancias y dietas."""
    cursor.execute("SELECT COUNT(*) FROM intolerancias")
    if cursor.fetchone()[0] > 0:
        return  # Ya existen datos
    
    intolerances = load_seed_file("intolerancias.json")
    cursor.executemany(
        """
        INSERT OR IGNORE INTO intolerancias (codigo_indice, codigo, nombre, descripcion)
        VALUES (?, ?, ?, ?)
        """,
        [(i["codigo_indice"], i["codigo"], i["nombre"], i["descripcion"]) 
         for i in intolerances]
    )


def backfill_missing_facturacion(cursor):
    """Crea lineas de facturacion para reservas antiguas que no las tengan."""
    reservations = cursor.execute(
        """
        SELECT
            r.id,
            r.departamento_codigo,
            r.pax,
            te.codigo AS evento_codigo,
            te.nombre AS evento_nombre,
            te.precio_sin_iva
        FROM reservas r
        JOIN tipos_eventos te ON te.id = r.evento_id
        WHERE NOT EXISTS (
            SELECT 1
            FROM facturacion f
            WHERE f.reserva_id = r.id
        )
        """
    ).fetchall()

    for reservation in reservations:
        reservation_id = reservation["id"]
        department_code = reservation["departamento_codigo"]
        pax = int(reservation["pax"])
        unit_price = float(reservation["precio_sin_iva"])
        cursor.execute(
            """
            INSERT INTO facturacion (
                reserva_id,
                codigo_departamento,
                concepto,
                cantidad,
                precio_unitario_aplicado,
                total,
                tipo_linea,
                comentarios
            )
            VALUES (?, ?, ?, ?, ?, ?, 'servicio', ?)
            """,
            (
                reservation_id,
                department_code,
                reservation["evento_nombre"],
                pax,
                unit_price,
                round(unit_price * pax, 2),
                reservation["evento_codigo"] or "",
            ),
        )

        extras = cursor.execute(
            """
            SELECT
                ee.codigo,
                ee.nombre,
                ree.cantidad,
                ree.precio_unitario_aplicado
            FROM reserva_evento_extras ree
            JOIN evento_extras ee ON ee.id = ree.extra_id
            WHERE ree.reserva_id = ?
            ORDER BY ee.orden, ee.id
            """,
            (reservation_id,),
        ).fetchall()
        for extra in extras:
            quantity = int(extra["cantidad"])
            unit = float(extra["precio_unitario_aplicado"])
            cursor.execute(
                """
                INSERT INTO facturacion (
                    reserva_id,
                    codigo_departamento,
                    concepto,
                    cantidad,
                    precio_unitario_aplicado,
                    total,
                    tipo_linea,
                    comentarios
                )
                VALUES (?, ?, ?, ?, ?, ?, 'extra', ?)
                """,
                (
                    reservation_id,
                    department_code,
                    extra["nombre"],
                    quantity,
                    unit,
                    round(unit * quantity, 2),
                    extra["codigo"] or "",
                ),
            )


def run_all_seeds(cursor, verbose=True):
    """Ejecuta todas las operaciones de seed en orden."""
    log = print if verbose else (lambda *_args, **_kwargs: None)

    log("Seeding espacios...")
    seed_espacios(cursor)
    
    log("Seeding tipos_eventos (con componentes y extras)...")
    seed_tipos_eventos(cursor)
    
    log("Seeding departamentos, responsables y personas...")
    seed_departamentos_responsables_personas(cursor)
    
    log("Seeding intolerancias...")
    seed_intolerancias(cursor)

    log("Backfilling facturacion faltante...")
    backfill_missing_facturacion(cursor)
    
    log("Seed data cargado exitosamente.")
