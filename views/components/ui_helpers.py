import flet as ft


def create_border(width, color):
    side = ft.BorderSide(width, color)
    return ft.Border(top=side, right=side, bottom=side, left=side)


def format_price(value, iva_included):
    iva_label = "IVA incl." if iva_included else "IVA no incl."
    return f"{value:.2f} EUR p/pax - {iva_label}"


def format_extra(extra):
    scope = "p/pax" if extra["aplica_por_pax"] else "por unidad"
    if float(extra["precio_sin_iva"]) == 0:
        return f"{extra['nombre']} (precio a confirmar)"
    return f"{extra['nombre']} (+{extra['precio_sin_iva']:.2f} EUR {scope})"
