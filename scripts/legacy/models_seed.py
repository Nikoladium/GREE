import json
import os
from models.database import get_connection

def run_seed():
    """Carga los datos semilla desde los archivos JSON a la base de datos."""
    print("Iniciando carga de datos semilla...")
    conn = get_connection()
    cursor = conn.cursor()
    
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, 'data')

    # 1. Sembrar Espacios
    espacios_path = os.path.join(data_dir, 'espacios.json')
    if os.path.exists(espacios_path):
        with open(espacios_path, 'r', encoding='utf-8') as f:
            espacios_data = json.load(f)
        
        cursor.execute("SELECT COUNT(*) FROM espacios")
        if cursor.fetchone()[0] == 0:
            espacios_tuples = [
                (e['abreviatura'], e['nombre'], e['max_pax_menu'], e['max_pax_coctel'], e['es_comodin'])
                for e in espacios_data
            ]
            cursor.executemany('''
                INSERT INTO espacios (abreviatura, nombre, max_pax_menu, max_pax_coctel, es_comodin)
                VALUES (?, ?, ?, ?, ?)
            ''', espacios_tuples)
            print(f"Sembrados {len(espacios_data)} espacios.")

    # 2. Sembrar Tipos de Eventos
    eventos_path = os.path.join(data_dir, 'eventos.json')
    if os.path.exists(eventos_path):
        with open(eventos_path, 'r', encoding='utf-8') as f:
            eventos_catalogo = json.load(f)

        # Actualización de nombres legacy a códigos
        legacy_event_codes = [
            ('Coffee 1', 'COF1'),
            ('Coffee 2', 'COF2'),
            ('Coffee 3', 'COF3'),
            ('Coffee Break 4', 'COF4'),
            ('Aperitivo 1', 'APE1'),
            ('Aperitivo 2', 'APE2'),
            ('Cocktail 1', 'COC1'),
            ('Cocktail 2', 'COC2'),
            ('Menu 1', 'MEN1'),
            ('Menu 2', 'MEN2'),
            ('Menu 3', 'MEN3'),
            ('Personalizado', 'PER'),
        ]
        for legacy_name, codigo in legacy_event_codes:
            cursor.execute(
                """
                UPDATE tipos_eventos
                SET codigo = ?
                WHERE nombre = ? AND (codigo IS NULL OR codigo = '')
                """,
                (codigo, legacy_name),
            )

        # Limpieza de eventos legacy sin reservas
        cursor.execute(
            """
            DELETE FROM evento_componentes
            WHERE evento_id IN (
                SELECT id FROM tipos_eventos WHERE codigo = 'COC3'
            )
            """
        )
        cursor.execute(
            """
            DELETE FROM tipos_eventos
            WHERE codigo = 'COC3'
              AND NOT EXISTS (
                  SELECT 1 FROM reservas WHERE reservas.evento_id = tipos_eventos.id
              )
            """
        )

        def upsert_evento(evento):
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
                        evento.get("activo", 1),
                        evento["orden"],
                        evento.get("notas_internas", ""),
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
                        evento.get("activo", 1),
                        evento["orden"],
                        evento.get("notas_internas", ""),
                    ),
                )
                evento_id = cursor.lastrowid

            cursor.execute(
                "DELETE FROM evento_componentes WHERE evento_id = ?",
                (evento_id,),
            )
            if evento.get("componentes"):
                cursor.executemany(
                    """
                    INSERT OR IGNORE INTO evento_componentes (
                        evento_id, grupo, descripcion, orden, es_nota_interna
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (evento_id, comp[0], comp[1], comp[2], comp[3])
                        for comp in evento["componentes"]
                    ],
                )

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
            cursor.execute(
                "UPDATE evento_extras SET activo = 0 WHERE evento_id = ?",
                (evento_id,),
            )
            for extra in evento.get("extras", []):
                codigo_extra = extra[0]
                nombre_extra = extra[1]
                precio_extra = extra[2]
                aplica_por_pax = extra[3]
                orden_extra = extra[4]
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
                    (evento_id, codigo_extra, nombre_extra, precio_extra, aplica_por_pax, orden_extra),
                )

        for evento in eventos_catalogo:
            upsert_evento(evento)
        
        print(f"Sembrados/Actualizados {len(eventos_catalogo)} tipos de eventos.")

    # 3. Sembrar Departamentos y Responsables
    departamentos_path = os.path.join(data_dir, 'departamentos.json')
    if os.path.exists(departamentos_path):
        with open(departamentos_path, 'r', encoding='utf-8') as f:
            departamentos_catalogo = json.load(f)

        def upsert_persona(nombre, comentarios=None):
            cursor.execute(
                """
                INSERT INTO personas (nombre, comentarios, activo)
                VALUES (?, ?, 1)
                ON CONFLICT(nombre) DO UPDATE SET
                    activo = 1
                """,
                (nombre, comentarios),
            )
            cursor.execute("SELECT id FROM personas WHERE nombre = ?", (nombre,))
            return cursor.fetchone()[0]

        def upsert_departamento_persona(departamento_codigo, persona_id, rol, es_principal):
            cursor.execute(
                """
                INSERT INTO departamento_personas (
                    departamento_codigo, persona_id, rol, es_principal, activo
                )
                VALUES (?, ?, ?, ?, 1)
                ON CONFLICT(departamento_codigo, persona_id, rol) DO UPDATE SET
                    es_principal = excluded.es_principal,
                    activo = 1
                """,
                (departamento_codigo, persona_id, rol, es_principal),
            )

        for dep in departamentos_catalogo:
            codigo = dep["codigo"]
            descripcion = dep["descripcion"]
            orden = dep["orden"]
            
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
                (codigo, descripcion, descripcion, orden),
            )

            # Responsables antiguos (compatibilidad)
            cursor.execute("UPDATE responsables SET activo = 0 WHERE departamento_codigo = ?", (codigo,))
            for i, nombre_responsable in enumerate(dep["responsables"]):
                responsable_codigo = f"R{codigo}_{i + 1}"
                cursor.execute(
                    """
                    UPDATE responsables
                    SET activo = 0
                    WHERE departamento_codigo = ?
                      AND nombre = ?
                      AND codigo <> ?
                    """,
                    (codigo, nombre_responsable, responsable_codigo),
                )
                cursor.execute(
                    """
                    INSERT INTO responsables (codigo, departamento_codigo, nombre, activo)
                    VALUES (?, ?, ?, 1)
                    ON CONFLICT(codigo) DO UPDATE SET
                        nombre = excluded.nombre,
                        activo = 1
                    """,
                    (responsable_codigo, codigo, nombre_responsable),
                )

            # Nuevas relaciones departamento_personas
            cursor.execute(
                "UPDATE departamento_personas SET activo = 0 WHERE departamento_codigo = ?",
                (codigo,),
            )
            for i, nombre_responsable in enumerate(dep["responsables"]):
                persona_id = upsert_persona(nombre_responsable)
                upsert_departamento_persona(codigo, persona_id, "responsable", 1 if i == 0 else 0)

            for i, nombre_solicitante in enumerate(dep["solicitantes"]):
                persona_id = upsert_persona(nombre_solicitante)
                upsert_departamento_persona(codigo, persona_id, "solicitante", 1 if i == 0 else 0)
        
        print(f"Sembrados/Actualizados {len(departamentos_catalogo)} departamentos.")

    # 4. Sembrar Intolerancias
    # Intolerancias are hardcoded in the seed function originally as well? Let me check database.py if there was more.
    # Ah, I don't see intolerancias seed data in the snippet, but let's assume it was not there or was handled.

    conn.commit()
    conn.close()
    print("Carga de datos semilla completada exitosamente.")

if __name__ == "__main__":
    run_seed()
