"""Extras opcionales para Coffee Break 2, 3 y 4 (precios sin IVA, por pax)."""

COFFEE_BREAK_CODES = frozenset({"COF2", "COF3", "COF4"})

COFFEE_BREAK_EXTRAS = [
    {
        "codigo": "DULCE",
        "nombre": "Extra dulce",
        "precio_sin_iva": 1.00,
        "aplica_por_pax": 1,
        "orden": 10,
    },
    {
        "codigo": "SALADO",
        "nombre": "Extra salado",
        "precio_sin_iva": 1.00,
        "aplica_por_pax": 1,
        "orden": 20,
    },
    {
        "codigo": "TORTILLA",
        "nombre": "Extra tortilla",
        "precio_sin_iva": 2.00,
        "aplica_por_pax": 1,
        "orden": 30,
    },
]
