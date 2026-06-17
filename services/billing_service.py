"""Generación de líneas de facturación a partir de una reserva."""

from utils.row_utils import as_dict, row_value


def build_facturacion_lines(event_type, pax, selected_extras):
    """Construye líneas desglosadas: servicio base + cada extra marcado."""
    event = as_dict(event_type)
    lines = []
    unit_price = float(event["precio_sin_iva"])
    lines.append(
        {
            "concepto": event["nombre"],
            "cantidad": pax,
            "precio_unitario_aplicado": unit_price,
            "total": round(unit_price * pax, 2),
            "tipo_linea": "servicio",
            "comentarios": row_value(event, "codigo") or "",
        }
    )

    for extra in selected_extras or []:
        extra_row = as_dict(extra)
        quantity = int(extra_row["cantidad"])
        unit = float(extra_row["precio_unitario_aplicado"])
        lines.append(
            {
                "concepto": row_value(extra_row, "nombre", "Extra"),
                "cantidad": quantity,
                "precio_unitario_aplicado": unit,
                "total": round(unit * quantity, 2),
                "tipo_linea": "extra",
                "comentarios": row_value(extra_row, "codigo") or "",
            }
        )

    return lines
