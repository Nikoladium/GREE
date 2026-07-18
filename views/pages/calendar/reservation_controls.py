import flet as ft

from config.settings import AppSettings
from services import reservation_rules
from utils.row_utils import as_dict
from views.pages.calendar.extras_controls import create_extras_container, populate_extras_container
from views.pages.calendar.ui_helpers import create_border, format_minutes, time_options, create_icon_button


def update_control(control):
    try:
        page = control.page
    except RuntimeError:
        page = None
    if page:
        page.update()
    else:
        control.update()


def apply_people_options(
    department_code,
    responsible_dropdown,
    requester_dropdown,
    responsibles,
    requesters,
    preferred_responsible=None,
    preferred_requester=None,
):
    department_responsibles = [
        row for row in responsibles
        if row["departamento_codigo"] == department_code
    ]
    department_requesters = [
        row for row in requesters
        if row["departamento_codigo"] == department_code
    ]

    responsible_dropdown.options = [
        ft.DropdownOption(key=row["codigo"], text=row["nombre"])
        for row in department_responsibles
    ]
    responsible_keys = {row["codigo"] for row in department_responsibles}
    if preferred_responsible in responsible_keys:
        responsible_dropdown.value = preferred_responsible
    elif responsible_dropdown.value in responsible_keys:
        responsible_dropdown.value = responsible_dropdown.value
    else:
        responsible_dropdown.value = department_responsibles[0]["codigo"] if department_responsibles else None

    requester_dropdown.options = [
        ft.DropdownOption(key="", text="Sin solicitante"),
        *[
        ft.DropdownOption(key=str(row["persona_id"]), text=row["nombre"])
        for row in department_requesters
        ],
    ]
    requester_keys = {str(row["persona_id"]) for row in department_requesters}
    preferred_requester = str(preferred_requester) if preferred_requester else None
    if preferred_requester in requester_keys:
        requester_dropdown.value = preferred_requester
    elif requester_dropdown.value in requester_keys:
        requester_dropdown.value = requester_dropdown.value
    else:
        requester_dropdown.value = ""


def create_intolerances_grid(module, intolerances, intolerance_fields, selected_counts=None, visible=False):
    intolerance_controls = []
    highlighted_codes = {"GLUTEN", "LECHE", "VEGETARIANO", "MUSULMAN_HALAL"}
    selected_counts = selected_counts or {}

    for intolerance in intolerances:
        is_highlighted = intolerance["codigo"] in highlighted_codes
        intolerance_field = ft.TextField(
            value=str(selected_counts.get(intolerance["id"], "")),
            hint_text="0",
            hint_style=ft.TextStyle(color=AppSettings.COLOR_TEXT_SUBTLE),
            color=AppSettings.COLOR_TEXT_MAIN,
            bgcolor=AppSettings.COLOR_CONTENT,
            border_color=AppSettings.COLOR_BORDER,
            focused_border_color=AppSettings.COLOR_ESIC_BLUE,
            width=58,
            dense=True,
            text_align=ft.TextAlign.RIGHT,
        )
        intolerance_fields.append((intolerance["id"], intolerance_field))
        intolerance_row = ft.Row(
            controls=[
                ft.Text(
                    f"{intolerance['codigo_indice']}. {intolerance['nombre']}",
                    size=11,
                    color=AppSettings.COLOR_TEXT_MAIN,
                    weight=ft.FontWeight.BOLD if is_highlighted else None,
                    expand=True,
                ),
                intolerance_field,
            ],
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        intolerance_controls.append(
            ft.Container(
                content=intolerance_row,
                padding=6,
                border_radius=6,
                bgcolor=AppSettings.COLOR_DAY_WARNING_BG if is_highlighted else None,
                border=(
                    create_border(1, AppSettings.COLOR_TIMELINE_CLEANUP_BORDER)
                    if is_highlighted
                    else None
                ),
            )
        )

    midpoint = (len(intolerance_controls) + 1) // 2
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("Intolerancias / alergenos (pax)", size=13, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                ft.Row(
                    controls=[
                        ft.Column(controls=intolerance_controls[:midpoint], spacing=3, expand=True),
                        ft.Column(controls=intolerance_controls[midpoint:], spacing=3, expand=True),
                    ],
                    spacing=18,
                ),
            ],
            spacing=6,
        ),
        width=640,
        padding=10,
        border=create_border(1, AppSettings.COLOR_BORDER),
        border_radius=8,
        bgcolor=AppSettings.COLOR_SURFACE_ALT,
        visible=visible,
    )


def create_reservation_controls(
    module,
    departments,
    responsibles,
    requesters,
    event_types,
    intolerances,
    start_value,
    end_value,
    pax_value="",
    department_value=None,
    responsible_value=None,
    requester_value=None,
    event_value=None,
    comments_value="",
    selected_counts=None,
    selected_extra_ids=None,
    spaces=None,
    space_value=None,
):
    selected_counts = selected_counts or {}
    extra_fields = []
    intolerance_fields = []

    space_dropdown = None
    if spaces is not None:
        space_dropdown = ft.Dropdown(
            label="Espacio",
            label_style=ft.TextStyle(color="#0284c7"),
            value=str(space_value) if space_value is not None else None,
            options=[
                ft.DropdownOption(key=str(row["id"]), text=row["nombre"])
                for row in spaces
            ],
            expand=True,
            border_radius=8,
            menu_height=220,
        )

    start_dropdown = ft.Dropdown(
        label="Inicio",
        label_style=ft.TextStyle(color="#0284c7"),
        value=start_value,
        options=time_options(reservation_rules.OPENING_MINUTES, reservation_rules.CLOSING_MINUTES - 30),
        expand=True,
        border_radius=8,
    )
    end_dropdown = ft.Dropdown(
        label="Fin",
        label_style=ft.TextStyle(color="#0284c7"),
        value=end_value,
        options=time_options(reservation_rules.OPENING_MINUTES + 30, reservation_rules.CLOSING_MINUTES),
        expand=True,
        border_radius=8,
    )
    pax_field = ft.TextField(
        label="Pax",
        label_style=ft.TextStyle(color="#0284c7"),
        value=pax_value,
        expand=True,
        border_radius=8,
    )
    department_dropdown = ft.Dropdown(
        label="Departamento",
        label_style=ft.TextStyle(color="#0284c7"),
        value=department_value,
        options=[
            ft.DropdownOption(key=row["codigo"], text=f"{row['codigo']} - {row['nombre']}")
            for row in departments
        ],
        expand=True,
        border_radius=8,
        menu_height=260,
    )
    responsible_dropdown = ft.Dropdown(
        label="Responsable",
        label_style=ft.TextStyle(color="#0284c7"),
        options=[],
        expand=True,
        border_radius=8,
        menu_height=220,
    )
    requester_dropdown = ft.Dropdown(
        label="Solicitante",
        label_style=ft.TextStyle(color="#0284c7"),
        options=[],
        expand=True,
        border_radius=8,
        menu_height=220,
    )
    apply_people_options(
        department_dropdown.value,
        responsible_dropdown,
        requester_dropdown,
        responsibles,
        requesters,
        preferred_responsible=responsible_value,
        preferred_requester=requester_value,
    )
    extras_container = create_extras_container()

    def refresh_extras(event_id=None):
        selected_id = event_id if event_id is not None else event_dropdown.value
        populate_extras_container(
            module,
            extras_container,
            selected_id,
            extra_fields,
            selected_extra_ids=selected_extra_ids,
        )
        if module.container.page:
            module.container.page.update()
        else:
            update_control(extras_container)

    def update_extras(e):
        refresh_extras(e.control.value if e.control else None)

    def update_department_people(e):
        apply_people_options(
            department_dropdown.value,
            responsible_dropdown,
            requester_dropdown,
            responsibles,
            requesters,
        )
        update_control(module.container)

    event_dropdown = ft.Dropdown(
        label="Servicio",
        label_style=ft.TextStyle(color="#0284c7"),
        value=event_value,
        options=[
            ft.DropdownOption(key=str(row["id"]), text=f"{row['nombre'].replace(' break', '').replace(' Break', '')} ----> {('{:.2f}'.format(row['precio_sin_iva'])).replace('.', ',')} € x pax")
            for row in event_types
        ],
        expand=True,
        border_radius=8,
        menu_height=260,
        on_select=update_extras,
    )
    department_dropdown.on_select = update_department_people

    comments_field = ft.TextField(
        label="Comentarios/Observaciones:",
        label_style=ft.TextStyle(color="#0284c7"),
        value=comments_value,
        multiline=True,
        min_lines=2,
        max_lines=2,
        expand=True,
        border_radius=8,
    )
    message_text = ft.Text("", size=12, color=AppSettings.COLOR_DANGER)
    refresh_extras(event_value)

    toggle_intolerances_button = ft.TextButton(
        content=ft.Text(
            "Ocultar intolerancias / alergenos"
            if selected_counts
            else "Anadir intolerancias / alergenos"
        ),
        icon=ft.Icons.EXPAND_LESS if selected_counts else ft.Icons.EXPAND_MORE,
    )
    intolerances_grid = create_intolerances_grid(
        module,
        intolerances,
        intolerance_fields,
        selected_counts=selected_counts,
        visible=bool(selected_counts),
    )

    def toggle_intolerances(e):
        intolerances_grid.visible = not intolerances_grid.visible
        toggle_intolerances_button.content.value = (
            "Ocultar intolerancias / alergenos"
            if intolerances_grid.visible
            else "Anadir intolerancias / alergenos"
        )
        toggle_intolerances_button.icon = (
            ft.Icons.EXPAND_LESS if intolerances_grid.visible else ft.Icons.EXPAND_MORE
        )
        module.container.page.update()

    toggle_intolerances_button.on_click = toggle_intolerances

    return {
        "space_dropdown": space_dropdown,
        "start_dropdown": start_dropdown,
        "end_dropdown": end_dropdown,
        "pax_field": pax_field,
        "department_dropdown": department_dropdown,
        "responsible_dropdown": responsible_dropdown,
        "requester_dropdown": requester_dropdown,
        "event_dropdown": event_dropdown,
        "comments_field": comments_field,
        "message_text": message_text,
        "extras_container": extras_container,
        "extra_fields": extra_fields,
        "intolerance_fields": intolerance_fields,
        "toggle_intolerances_button": toggle_intolerances_button,
        "intolerances_grid": intolerances_grid,
    }


