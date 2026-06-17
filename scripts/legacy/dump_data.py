import json
import os
import sys

# Ensure data dir exists
os.makedirs('data', exist_ok=True)

# 1. Espacios
espacios = [
    {"abreviatura": "C1", "nombre": "Comedor 1", "max_pax_menu": 8, "max_pax_coctel": 8, "es_comodin": 0},
    {"abreviatura": "C2", "nombre": "Comedor 2", "max_pax_menu": 24, "max_pax_coctel": 40, "es_comodin": 0},
    {"abreviatura": "SM", "nombre": "Sala Multiusos", "max_pax_menu": 30, "max_pax_coctel": 50, "es_comodin": 0},
    {"abreviatura": "CF", "nombre": "Cafetería", "max_pax_menu": 100, "max_pax_coctel": 100, "es_comodin": 0},
    {"abreviatura": "CL", "nombre": "Comedor de Línea", "max_pax_menu": 100, "max_pax_coctel": 100, "es_comodin": 0},
    {"abreviatura": "OT", "nombre": "Otros", "max_pax_menu": 999, "max_pax_coctel": 999, "es_comodin": 1}
]

with open('data/espacios.json', 'w', encoding='utf-8') as f:
    json.dump(espacios, f, ensure_ascii=False, indent=4)

# 2. Departamentos
departamentos_catalogo = [
    ("2000", "ACTIVIDADES C/ALUMNOS", ["Vicente Fuerte"], []),
    ("2002", "SERVICIOS DPTO", ["Vicente Fuerte"], []),
    ("2020", "INVESTIGACION", ["Maria Guijarro"], []),
    ("2101", "ACTIVIDADES C/ALUMNOS", ["MJ Gadea", "Aitana Claramunt"], []),
    ("2100", "SERVICIOS DPTO", ["MJ Gadea", "Aitana Claramunt"], []),
    ("2200", "ACTIVIDADES C/ALUMNOS", ["Jorge Cachinero"], []),
    ("2201", "SERVICIOS DPTO", ["Jorge Cachinero"], []),
    ("2004", "CALIDAD UNIV", ["Tamara Rodil"], []),
    ("2203", "CALIDAD B2C", ["Tamara Rodil"], []),
    ("2804", "MASESIC", ["Charrancha", "Marcelo"], []),
    ("3016", "UDP", ["Belen Macias"], []),
    ("3206", "ADMISIONES UNIV", ["Alberto Ramos"], []),
    ("3207", "ADMISIONES POSTGRADO", ["Alberto Ramos"], []),
    ("3517", "MARKETING", ["Alberto Ramos"], []),
    ("3301", "DIRECCION CAMPUS", ["Agustin Carrilero"], []),
    ("3503", "COMUNICACION", ["Zarza Leon"], []),
    ("3701", "INNOVACION DIGITAL", ["David Reolid"], []),
    ("4001", "SERVICIOS GENERALES", ["Sofia Piqueras", "Teresa Salvador"], []),
    ("D999", "EXTERNO / OTROS", ["Responsable Externo"], []),
]

departamentos = []
for orden, (codigo, descripcion, responsables, solicitantes) in enumerate(departamentos_catalogo, start=1):
    departamentos.append({
        "codigo": codigo,
        "nombre": descripcion,
        "descripcion": descripcion,
        "orden": orden * 10,
        "responsables": responsables,
        "solicitantes": solicitantes
    })

with open('data/departamentos.json', 'w', encoding='utf-8') as f:
    json.dump(departamentos, f, ensure_ascii=False, indent=4)

print("Datos extraidos correctamente")
