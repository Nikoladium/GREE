import flet as ft

from config.settings import AppSettings
from utils.row_utils import as_dict
from views.pages.calendar.ui_helpers import create_border


def format_extra_label(extra):
    scope = "p/pax" if extra["aplica_por_pax"] else "por unidad"
    if float(extra["precio_sin_iva"]) == 0:
        return f"{extra['nombre']} (precio a confirmar)"
    return f"{extra['nombre']} (+{extra['precio_sin_iva']:.2f} EUR {scope})"


def populate_extras_container(module, extras_container, event_id, extra_fields, selected_extra_ids=None):
    selected_extra_ids = {int(item) for item in (selected_extra_ids or set())}
    extra_fields.clear()
    extras = [as_dict(row) for row in (module.get_event_extras(event_id) if event_id else [])]

    if not extras:
        extras_container.visible = False
        extras_container.content = ft.Column(controls=[], spacing=2)
        return

    controls = [
        ft.Text(
            "Extras opcionales",
            size=13,
            weight=ft.FontWeight.BOLD,
            color=AppSettings.COLOR_TEXT_MAIN,
        )
    ]
    for extra in extras:
        checkbox = ft.Checkbox(
            label=format_extra_label(extra),
            value=int(extra["id"]) in selected_extra_ids,
        )
        extra_fields.append((extra, checkbox))
        controls.append(checkbox)

    extras_container.content = ft.Column(controls=controls, spacing=2)
    extras_container.visible = True


def create_extras_container():
    return ft.Container(
        width=612,
        padding=10,
        border=create_border(1, AppSettings.COLOR_BORDER),
        border_radius=8,
        bgcolor=AppSettings.COLOR_SURFACE_ALT,
        visible=False,
    )
