import flet as ft
from datetime import datetime

from config.settings import AppSettings
from services import export_service
from views.components.ui_helpers import create_border


def money(value):
    return f"{float(value or 0):,.2f} EUR"


def option_all():
    return ft.DropdownOption(key="todos", text="Todos")


def format_date_es(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return value or ""


def calendar_date_iso(value):
    """Extrae YYYY-MM-DD de la selección del DatePicker convirtiéndola a zona horaria local."""
    if not value:
        return ""
    
    # 1. Si es un string, intentamos parsearlo a datetime
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.strip())
        except (ValueError, TypeError):
            raw_value = value.strip().split("T", 1)[0]
            return raw_value

    # 2. Si es datetime (tiene astimezone), lo convertimos a la zona horaria local
    if hasattr(value, "astimezone"):
        try:
            value = value.astimezone()
        except Exception:
            pass

    # 3. Extraemos año, mes y día
    if hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day"):
        return f"{value.year:04d}-{value.month:02d}-{value.day:02d}"

    return str(value)


class ExportModule:
    def __init__(self):
        self.options = export_service.get_filter_options()
        self.date_from, self.date_to = export_service.default_date_range()
        self.report = None
        self.message = ""
        self.message_color = AppSettings.COLOR_TEXT_MUTED
        self.container = ft.Container(
            width=1000,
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

    def date_value(self, value):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            return datetime.today().date()

    def show_date_picker(self, field_name):
        if not self.container.page:
            return

        def on_change(e):
            selected = e.control.value
            if not selected:
                return
            value = calendar_date_iso(selected)
            if field_name == "from":
                self.date_from = value
                self.date_from_field.value = format_date_es(value)
            else:
                self.date_to = value
                self.date_to_field.value = format_date_es(value)
            self.container.page.update()

        current_value = self.date_from if field_name == "from" else self.date_to
        picker = ft.DatePicker(
            value=self.date_value(current_value),
            first_date=datetime(2020, 1, 1).date(),
            last_date=datetime(2100, 12, 31).date(),
            help_text="Selecciona una fecha",
            cancel_text="Cancelar",
            confirm_text="Aceptar",
            locale=ft.Locale("es", "ES"),
            on_change=on_change,
        )
        self.container.page.show_dialog(picker)

    def date_field(self, label, value, field_name):
        field = ft.TextField(label=label, label_style=ft.TextStyle(color="#0284c7"), value=format_date_es(value), dense=True, width=130, read_only=True, border_radius=8)
        button = ft.IconButton(
            icon=ft.Icons.CALENDAR_MONTH,
            tooltip=f"Elegir fecha {label.lower()}",
            on_click=lambda e: self.show_date_picker(field_name),
        )
        return field, ft.Row(controls=[field, button], spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER)

    def raw_filters(self):
        return {
            "date_from": self.date_from,
            "date_to": self.date_to,
            "department_code": self.department_dropdown.value,
            "responsible_code": self.responsible_dropdown.value,
            "requester_id": self.requester_dropdown.value,
            "event_id": self.event_dropdown.value,
            "category": self.category_dropdown.value,
            "space_id": self.space_dropdown.value,
            "only_with_extras": False,
        }

    def refresh_report(self, e=None):
        result = export_service.build_report(self.raw_filters())
        if not result["ok"]:
            self.report = None
            self.message = result["message"]
            self.message_color = AppSettings.COLOR_DANGER
        else:
            self.report = result
            self.message = f"{len(result['rows'])} reservas encontradas."
            self.message_color = AppSettings.COLOR_TEXT_MUTED
        self.render()
        self.container.update()

    def clear_filters(self, e=None):
        self.date_from, self.date_to = export_service.default_date_range()
        self.report = None
        self.message = ""
        self.render()
        self.container.update()

    def export_file(self, file_type):
        result = export_service.export_report(self.raw_filters(), file_type)
        if not result["ok"]:
            self.message = result["message"]
            self.message_color = AppSettings.COLOR_DANGER
        else:
            self.report = result["report"]
            self.message = "Archivo exportado y abierto en el equipo."
            self.message_color = AppSettings.COLOR_TEXT_MUTED
        self.render()
        self.container.update()

    def build_filters(self):
        self.date_from_field, date_from_control = self.date_field("Desde", self.date_from, "from")
        self.date_to_field, date_to_control = self.date_field("Hasta", self.date_to, "to")
        self.department_dropdown = ft.Dropdown(
            label="Departamento",
            label_style=ft.TextStyle(color="#0284c7"),
            value="todos",
            options=[
                option_all(),
                *[
                    ft.DropdownOption(key=row["codigo"], text=f"{row['codigo']} - {row['nombre']}")
                    for row in self.options["departments"]
                ],
            ],
            dense=True,
            width=240,
            menu_height=260,
            border_radius=8,
        )
        self.responsible_dropdown = ft.Dropdown(
            label="Responsable",
            label_style=ft.TextStyle(color="#0284c7"),
            value="todos",
            options=[
                option_all(),
                *[
                    ft.DropdownOption(key=row["codigo"], text=f"{row['departamento_codigo']} - {row['nombre']}")
                    for row in self.options["responsibles"]
                ],
            ],
            dense=True,
            width=230,
            menu_height=260,
            border_radius=8,
        )
        self.requester_dropdown = ft.Dropdown(
            label="Solicitante",
            label_style=ft.TextStyle(color="#0284c7"),
            value="todos",
            options=[
                option_all(),
                *[ft.DropdownOption(key=str(row["id"]), text=row["nombre"]) for row in self.options["requesters"]],
            ],
            dense=True,
            width=210,
            menu_height=220,
            border_radius=8,
        )
        self.category_dropdown = ft.Dropdown(
            label="Categoria",
            label_style=ft.TextStyle(color="#0284c7"),
            value="todos",
            options=[
                option_all(),
                *[ft.DropdownOption(key=row["categoria"], text=row["categoria"]) for row in self.options["categories"]],
            ],
            dense=True,
            width=190,
            menu_height=220,
            border_radius=8,
        )
        self.event_dropdown = ft.Dropdown(
            label="Tipo evento",
            label_style=ft.TextStyle(color="#0284c7"),
            value="todos",
            options=[
                option_all(),
                *[
                    ft.DropdownOption(key=str(row["id"]), text=f"{row['categoria']} - {row['nombre']}")
                    for row in self.options["events"]
                ],
            ],
            dense=True,
            width=260,
            menu_height=260,
            border_radius=8,
        )
        self.space_dropdown = ft.Dropdown(
            label="Espacio",
            label_style=ft.TextStyle(color="#0284c7"),
            value="todos",
            options=[
                option_all(),
                *[ft.DropdownOption(key=str(row["id"]), text=row["nombre"]) for row in self.options["spaces"]],
            ],
            dense=True,
            width=190,
            menu_height=220,
            border_radius=8,
        )
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            date_from_control,
                            date_to_control,
                            self.department_dropdown,
                            self.responsible_dropdown,
                        ],
                        spacing=10,
                    ),
                    ft.Row(
                        controls=[
                            self.category_dropdown,
                            self.event_dropdown,
                            self.space_dropdown,
                            self.requester_dropdown,
                        ],
                        spacing=10,
                    ),
                    ft.Row(
                        controls=[
                            ft.ElevatedButton("Aplicar filtros", icon=ft.Icons.SEARCH, on_click=self.refresh_report),
                            ft.OutlinedButton("Limpiar", icon=ft.Icons.CLEAR, on_click=self.clear_filters),
                            ft.OutlinedButton("Excel / Sheets", icon=ft.Icons.TABLE_VIEW, on_click=lambda e: self.export_file("csv")),
                            ft.OutlinedButton("PDF", icon=ft.Icons.PICTURE_AS_PDF, on_click=lambda e: self.export_file("pdf")),
                            ft.Text(self.message, size=12, color=self.message_color, expand=True),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=8,
            ),
            padding=10,
            border_radius=8,
            bgcolor=AppSettings.COLOR_SURFACE_ALT,
            shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=12, offset=ft.Offset(0, 4)),
        )

    def report_total(self):
        summary = self.report["summary"] if self.report else {
            "total_facturar": 0,
        }
        return summary["total_facturar"]

    def build_total_footer(self):
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text("TOTAL A FACTURAR", size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN, expand=True),
                    ft.Text(money(self.report_total()), size=18, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding(12, 10, 12, 10),
            border=create_border(1, AppSettings.COLOR_BORDER),
            border_radius=8,
            bgcolor=AppSettings.COLOR_SURFACE_ALT,
            shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=8, offset=ft.Offset(0, 3)),
        )

    def build_table_header(self):
        headers = [
            ("Fecha", 82),
            ("Departamento", 175),
            ("Responsable", 140),
            ("Evento", 155),
            ("Pax", 45),
            ("Extras", 185),
            ("Total", 112),
        ]
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Container(width=width, content=ft.Text(label, size=10, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED))
                    for label, width in headers
                ],
                spacing=8,
            ),
            padding=ft.Padding(8, 6, 8, 6),
            bgcolor=AppSettings.COLOR_SURFACE_MUTED,
            border_radius=8,
        )

    def build_table_row(self, row):
        values = [
            (format_date_es(row["fecha"]), 82),
            (f"{row['departamento_codigo']} - {row['departamento_nombre']}", 175),
            (row["responsable_nombre"], 140),
            (row["evento_nombre"], 155),
            (str(row.get("pax") or 0), 45),
            (row["extras_detalle"] or "-", 185),
            (money(row["total_facturar"]), 112),
        ]
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Container(
                        width=width,
                        content=ft.Text(value, size=11, color=AppSettings.COLOR_TEXT_MAIN, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                    )
                    for value, width in values
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=8,
            border=create_border(1, AppSettings.COLOR_BORDER),
            border_radius=8,
            bgcolor=AppSettings.COLOR_CONTENT,
            shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=6, offset=ft.Offset(0, 2)),
        )

    def build_table(self):
        rows = self.report["rows"] if self.report else []
        pending_count = self.report.get("pending_approval_count", 0) if self.report else 0
        if not rows:
            body = [
                ft.Container(
                    content=ft.Text("Sin datos para los filtros seleccionados.", size=12, color=AppSettings.COLOR_TEXT_MUTED),
                    padding=12,
                )
            ]
        else:
            body = [self.build_table_row(row) for row in rows]
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text("DETALLE DE FACTURACION", size=12, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Icon(
                                    ft.Icons.WARNING_AMBER_ROUNDED,
                                    color=AppSettings.COLOR_TIMELINE_CLEANUP_BORDER,
                                    size=18,
                                ),
                                ft.Text(
                                    f"Hay {pending_count} modificacion(es) pendiente(s) de aprobacion en este periodo. "
                                    "La facturacion muestra exclusivamente los datos aprobados.",
                                    size=12,
                                    color=AppSettings.COLOR_TEXT_MAIN,
                                    weight=ft.FontWeight.W_600,
                                    expand=True,
                                ),
                            ],
                            spacing=8,
                        ),
                        padding=ft.Padding(10, 8, 10, 8),
                        bgcolor=AppSettings.COLOR_DAY_WARNING_BG,
                        border=create_border(1, AppSettings.COLOR_TIMELINE_CLEANUP_BORDER),
                        border_radius=8,
                        visible=pending_count > 0,
                    ),
                    self.build_table_header(),
                    self.build_total_footer(),
                    ft.Column(controls=body, spacing=6, height=280, scroll=ft.ScrollMode.AUTO),
                ],
                spacing=8,
            ),
            expand=True,
        )

    def render(self):
        self.container.content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text("FACTURACION", size=22, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                    ],
                ),
                self.build_filters(),
                self.build_table(),
            ],
            spacing=10,
        )


def create_export_page():
    module = ExportModule()
    return ft.Column(
        controls=[module.container],
        scroll=ft.ScrollMode.AUTO,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True,
    )
