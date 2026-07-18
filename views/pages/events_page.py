import flet as ft

from config.settings import AppSettings
from services import event_service
from views.components.ui_helpers import create_border, format_extra, format_price


GROUP_LABELS = {
    "entrante": "Entrantes",
    "principal": "Principales",
    "comida": "Comida",
    "bebida": "Bebidas",
    "postre": "Postres",
    "servicio": "Servicios y extras",
    "nota": "Notas",
}


class EventsModule:
    def __init__(self):
        self.categories = event_service.list_categories()
        self.selected_category = self.categories[0]["categoria"] if self.categories else None
        self.events = []
        self.selected_event_id = None
        self.container = ft.Container(
            width=920,
            height=620,
            bgcolor=AppSettings.COLOR_CONTENT,
            padding=18,
            border_radius=20,
            border=create_border(1, AppSettings.COLOR_BORDER),
            shadow=ft.BoxShadow(
                color=ft.Colors.BLACK_26,
                blur_radius=50,
                spread_radius=8,
                offset=ft.Offset(0, 15)
            ),
        )
        self.refresh_events()
        self.render()

    def refresh_events(self):
        self.events = event_service.list_events(self.selected_category)
        if self.events:
            self.selected_event_id = self.events[0]["id"]
        else:
            self.selected_event_id = None

    def select_category(self, category):
        self.selected_category = category
        self.refresh_events()
        self.render()
        self.container.update()

    def select_event(self, event_id):
        self.selected_event_id = event_id
        self.render()
        self.container.update()

    def category_button(self, category_row):
        category = category_row["categoria"]
        is_selected = category == self.selected_category
        return ft.TextButton(
            content=ft.Row(
                controls=[
                    ft.Text(category, size=13, weight=ft.FontWeight.BOLD, expand=True),
                    ft.Text(str(category_row["total"]), size=12),
                ],
                spacing=8,
            ),
            width=170,
            height=42,
            style=ft.ButtonStyle(
                color="white" if is_selected else AppSettings.COLOR_TEXT_MAIN,
                bgcolor=AppSettings.COLOR_ESIC_BLUE if is_selected else AppSettings.COLOR_SURFACE_ALT,
                alignment=ft.Alignment(-1, 0),
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
            on_click=lambda e, selected_category=category: self.select_category(selected_category),
        )

    def event_button(self, event):
        is_selected = event["id"] == self.selected_event_id
        border_color = AppSettings.COLOR_ESIC_BLUE if is_selected else AppSettings.COLOR_BORDER
        return ft.Container(
            content=ft.TextButton(
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(event["nombre"], size=13, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN, expand=True),
                            ],
                            spacing=0,
                        ),
                        ft.Text(
                            format_price(event["precio_sin_iva"], event["iva_incluido"]),
                            size=11,
                            color=AppSettings.COLOR_TEXT_MUTED,
                        ),
                    ],
                    spacing=2,
                ),
                style=ft.ButtonStyle(
                    alignment=ft.Alignment(-1, 0),
                    shape=ft.RoundedRectangleBorder(radius=8),
                    color=AppSettings.COLOR_TEXT_MAIN,
                ),
                on_click=lambda e, selected_event_id=event["id"]: self.select_event(selected_event_id),
            ),
            border=create_border(2 if is_selected else 1, border_color),
            border_radius=8,
            bgcolor=AppSettings.COLOR_SURFACE_ALT if is_selected else AppSettings.COLOR_CONTENT,
            padding=2,
            shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=8, offset=ft.Offset(0, 3)),
        )

    def build_categories_panel(self):
        return ft.Container(
            width=180,
            content=ft.Column(
                controls=[
                    ft.Text("CATEGORIAS", size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                    *[self.category_button(row) for row in self.categories],
                ],
                spacing=8,
            ),
        )

    def build_events_panel(self):
        return ft.Container(
            width=265,
            content=ft.Column(
                controls=[
                    ft.Text("OPCIONES", size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                    ft.Column(
                        controls=[self.event_button(event) for event in self.events],
                        spacing=8,
                        height=500,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                ],
                spacing=8,
            ),
        )

    def build_detail_group(self, title, components):
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title.upper(), size=11, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                    *[
                        ft.Row(
                            controls=[
                                ft.Container(
                                    width=5,
                                    height=5,
                                    bgcolor=AppSettings.COLOR_ESIC_BLUE,
                                    border_radius=3,
                                ),
                                ft.Text(component["descripcion"], size=12, color=AppSettings.COLOR_TEXT_MAIN, expand=True),
                            ],
                            spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        )
                        for component in components
                    ],
                ],
                spacing=4,
            ),
            padding=8,
            border_radius=8,
            bgcolor=AppSettings.COLOR_SURFACE_ALT,
            shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=12, offset=ft.Offset(0, 4)),
        )

    def build_detail_panel(self):
        if not self.selected_event_id:
            return ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Text("Sin ofertas disponibles", color=AppSettings.COLOR_TEXT_MUTED),
            )

        detail = event_service.get_event_detail(self.selected_event_id)
        if not detail["ok"]:
            return ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(detail["message"], color=AppSettings.COLOR_DANGER),
            )

        event = detail["event"]
        public_groups = []
        extras_components = []
        for group_name, components in detail["components_by_group"].items():
            public_components = [item for item in components if not item["es_nota_interna"]]
            note_components = [item for item in components if item["es_nota_interna"]]
            if group_name in {"servicio", "nota"}:
                extras_components.extend(public_components)
                extras_components.extend(note_components)
                continue
            if public_components:
                public_groups.append((GROUP_LABELS.get(group_name, group_name), public_components))
            extras_components.extend(note_components)

        for extra in detail["extras"]:
            extras_components.append(
                {
                    "descripcion": format_extra(extra),
                    "es_nota_interna": 0,
                }
            )

        if extras_components:
            public_groups.append(("Servicios y extras", extras_components))

        meta_items = [
            "Aforo sentado" if event["tipo_aforo"] == "menu" else "Aforo de pie",
        ]

        return ft.Container(
            expand=True,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Column(
                                controls=[
                                    ft.Text(event["nombre"], size=24, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                                    ft.Text(" - ".join(meta_items), size=12, color=AppSettings.COLOR_TEXT_MUTED),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            ft.Container(
                                content=ft.Text(
                                    format_price(event["precio_sin_iva"], event["iva_incluido"]),
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color="white",
                                ),
                                bgcolor=AppSettings.COLOR_ESIC_BLUE,
                                padding=ft.Padding(12, 8, 12, 8),
                                border_radius=8,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Container(height=6),
                    ft.Column(
                        controls=[self.build_detail_group(title, components) for title, components in public_groups],
                        spacing=8,
                        height=455,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                ],
                spacing=8,
            ),
        )

    def render(self):
        self.container.content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text("SERVICIOS", size=22, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                            ],
                            spacing=0,
                            tight=True,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=6),
                ft.Row(
                    controls=[
                        self.build_categories_panel(),
                        self.build_events_panel(),
                        ft.Container(width=1, bgcolor=AppSettings.COLOR_BORDER, height=510),
                        self.build_detail_panel(),
                    ],
                    spacing=14,
                    expand=True,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
            ],
            spacing=8,
        )


def create_events_page():
    return EventsModule().container
