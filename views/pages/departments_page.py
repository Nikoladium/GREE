import flet as ft

from config.settings import AppSettings
from services import department_service
from views.components.ui_helpers import create_border


def row_value(row, key, default=""):
    try:
        return row[key]
    except (KeyError, IndexError):
        return default


class DepartmentsModule:
    def __init__(self):
        self.departments = department_service.list_departments()
        self.selected_code = self.departments[0]["codigo"] if self.departments else None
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
        self.render()

    def refresh_departments(self):
        self.departments = department_service.list_departments()
        if self.selected_code is None and self.departments:
            self.selected_code = self.departments[0]["codigo"]

    def select_department(self, department_code):
        self.selected_code = department_code
        self.render()
        self.container.update()

    def department_button(self, department):
        is_selected = department["codigo"] == self.selected_code
        border_color = AppSettings.COLOR_ESIC_BLUE if is_selected else AppSettings.COLOR_BORDER
        return ft.Container(
            content=ft.TextButton(
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(department["codigo"], size=13, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                                ft.Text(department["nombre"], size=12, color=AppSettings.COLOR_TEXT_MAIN, expand=True),
                            ],
                            spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Text(
                            f"{department['responsables_count']} resp. - {department['solicitantes_count']} solicit.",
                            size=10,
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
                on_click=lambda e, code=department["codigo"]: self.select_department(code),
            ),
            border=create_border(2 if is_selected else 1, border_color),
            border_radius=8,
            bgcolor=AppSettings.COLOR_SURFACE_ALT if is_selected else AppSettings.COLOR_CONTENT,
            padding=2,
        )

    def build_departments_panel(self):
        return ft.Container(
            width=310,
            content=ft.Column(
                controls=[
                    ft.Text("DEPARTAMENTOS", size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                    ft.Column(
                        controls=[self.department_button(department) for department in self.departments],
                        spacing=8,
                        height=525,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                ],
                spacing=8,
            ),
        )

    def build_people_block(self, title, rows, empty_text, removable=False):
        if not rows:
            people_controls = [
                ft.Text(empty_text, size=12, color=AppSettings.COLOR_TEXT_MUTED),
            ]
        else:
            people_controls = []
            for row in rows:
                action = []
                if removable:
                    action.append(
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            tooltip="Quitar solicitante",
                            icon_color=AppSettings.COLOR_DANGER,
                            on_click=lambda e, relation_id=row["relacion_id"]: self.remove_requester(e, relation_id),
                        )
                    )
                people_controls.append(
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Column(
                                    controls=[
                                        ft.Text(row["nombre"], size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                                        ft.Text(
                                            row_value(row, "email") or row_value(row, "codigo") or "",
                                            size=10,
                                            color=AppSettings.COLOR_TEXT_MUTED,
                                        ),
                                    ],
                                    spacing=1,
                                    expand=True,
                                ),
                                *action,
                            ],
                            spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=8,
                        border=create_border(1, AppSettings.COLOR_BORDER),
                        border_radius=8,
                        bgcolor=AppSettings.COLOR_CONTENT,
                        shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=8, offset=ft.Offset(0, 3)),
                    )
                )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                    *people_controls,
                ],
                spacing=6,
            ),
            padding=10,
            border_radius=8,
            bgcolor=AppSettings.COLOR_SURFACE_ALT,
            shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=12, offset=ft.Offset(0, 4)),
            expand=True,
        )

    def remove_requester(self, e, relation_id):
        e.control.disabled = True
        self.container.update()
        department_service.remove_requester(relation_id)
        self.refresh_departments()
        self.render()
        self.container.update()

    def build_detail_panel(self):
        if not self.selected_code:
            return ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Text("Sin departamentos disponibles", color=AppSettings.COLOR_TEXT_MUTED),
            )

        detail = department_service.get_department_detail(self.selected_code)
        if not detail["ok"]:
            return ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(detail["message"], color=AppSettings.COLOR_DANGER),
            )

        department = detail["department"]
        name_field = ft.TextField(label="Nombre", label_style=ft.TextStyle(color="#0284c7"), value=department["nombre"] or "", dense=True, width=250, border_radius=8)
        description_field = ft.TextField(label="Descripcion", label_style=ft.TextStyle(color="#0284c7"), value=department["descripcion"] or "", dense=True, width=310, border_radius=8)
        comments_field = ft.TextField(
            label="Comentarios internos",
            label_style=ft.TextStyle(color="#0284c7"),
            value=department["comentarios"] or "",
            multiline=True,
            min_lines=2,
            max_lines=2,
            dense=True,
            width=570,
            border_radius=8,
        )
        requester_name_field = ft.TextField(label="Nuevo solicitante", label_style=ft.TextStyle(color="#0284c7"), dense=True, expand=True, border_radius=8)
        requester_email_field = ft.TextField(label="Email", label_style=ft.TextStyle(color="#0284c7"), dense=True, expand=True, border_radius=8)
        requester_phone_field = ft.TextField(label="Telefono", label_style=ft.TextStyle(color="#0284c7"), dense=True, width=170, border_radius=8)
        message_text = ft.Text("", size=12, color=AppSettings.COLOR_DANGER)

        def save_department(e):
            e.control.disabled = True
            message_text.value = "Guardando..."
            message_text.color = AppSettings.COLOR_TEXT_MUTED
            self.container.update()
            
            result = department_service.save_department(
                department["codigo"],
                name_field.value,
                description_field.value,
                comments_field.value,
            )
            
            e.control.disabled = False
            if not result["ok"]:
                message_text.value = result["message"]
                message_text.color = AppSettings.COLOR_DANGER
                self.container.update()
                return
            self.refresh_departments()
            self.render()
            self.container.update()

        def add_requester(e):
            e.control.disabled = True
            message_text.value = "Agregando..."
            message_text.color = AppSettings.COLOR_TEXT_MUTED
            self.container.update()
            
            result = department_service.add_requester(
                department["codigo"],
                requester_name_field.value,
                requester_email_field.value,
                requester_phone_field.value,
            )
            
            e.control.disabled = False
            if not result["ok"]:
                message_text.value = result["message"]
                message_text.color = AppSettings.COLOR_DANGER
                self.container.update()
                return
            self.refresh_departments()
            self.render()
            self.container.update()

        return ft.Container(
            expand=True,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Column(
                                controls=[
                                    ft.Text(department["codigo"], size=13, color=AppSettings.COLOR_TEXT_MUTED),
                                    ft.Text(department["nombre"], size=24, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                                ],
                                spacing=1,
                                expand=True,
                            ),
                            ft.ElevatedButton(
                                content=ft.Text("Guardar cambios"),
                                icon=ft.Icons.SAVE,
                                on_click=save_department,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Row(controls=[name_field, description_field], spacing=10),
                    comments_field,
                    ft.Container(content=message_text, height=24, alignment=ft.Alignment(-1, 0)),
                    ft.Row(
                        controls=[
                            self.build_people_block(
                                "RESPONSABLES",
                                detail["responsibles"],
                                "No hay responsables configurados.",
                            ),
                            self.build_people_block(
                                "SOLICITANTES AUTORIZADOS",
                                detail["requesters"],
                                "No hay solicitantes configurados.",
                                removable=True,
                            ),
                        ],
                        spacing=10,
                        expand=True,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("AGREGAR SOLICITANTE", size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                                ft.Row(
                                    controls=[requester_name_field, requester_phone_field],
                                    spacing=10,
                                ),
                                ft.Row(
                                    controls=[requester_email_field],
                                    spacing=10,
                                ),
                                ft.ElevatedButton(
                                    content=ft.Text("Agregar solicitante"),
                                    icon=ft.Icons.PERSON_ADD,
                                    on_click=add_requester,
                                ),
                            ],
                            spacing=8,
                        ),
                        padding=10,
                        border_radius=8,
                        bgcolor=AppSettings.COLOR_SURFACE_ALT,
                    ),
                ],
                spacing=8,
                height=540,
                scroll=ft.ScrollMode.AUTO,
            ),
        )

    def render(self):
        self.container.content = ft.Column(
            controls=[
                ft.Text("DEPARTAMENTOS", size=22, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                ft.Container(height=6),
                ft.Row(
                    controls=[
                        self.build_departments_panel(),
                        ft.Container(width=1, bgcolor=AppSettings.COLOR_BORDER, height=535),
                        self.build_detail_panel(),
                    ],
                    spacing=14,
                    expand=True,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
            ],
            spacing=8,
        )


def create_departments_page():
    return DepartmentsModule().container
