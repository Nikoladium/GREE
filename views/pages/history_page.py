import flet as ft
from datetime import datetime, timedelta

from config.settings import AppSettings
from config.device_identity import get_pc_display_name, get_pc_role
from config.theme_manager import get_current_theme
from models.pending_modifications_repository import (
    fetch_history,
    fetch_pending_for_other_role,
    approve_modification,
    reject_modification,
    postpone_modification,
    fetch_pending_count_for_other_role,
)
from models.reservation_repository import fetch_departments
from models.database import DEVICE_ID
from services import background_sync_service
from views.components.ui_helpers import create_border


PC_ROLE = get_pc_role()
ROLE_DISPLAY_NAMES = {
    "admin_secretaria": "Administracion",
    "admin_cafeteria": "Cafeteria",
}
ROLE_DISPLAY_NAMES[PC_ROLE] = get_pc_display_name()


def _default_date_range():
    today = datetime.today().date()
    return (today - timedelta(days=13)).isoformat(), today.isoformat()


def _role_display_name(role):
    return ROLE_DISPLAY_NAMES.get(role, role or "—")


def _format_date_es(value):
    """Convierte YYYY-MM-DD o ISO datetime a dd/mm/yyyy."""
    if not value:
        return ""
    try:
        return datetime.strptime(str(value).split("T")[0], "%Y-%m-%d").strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return str(value)


def _format_diff(value):
    """Formatea la diferencia de precio con signo."""
    try:
        v = float(value or 0)
        sign = "+" if v >= 0 else ""
        return f"{sign}{v:,.2f} €"
    except (TypeError, ValueError):
        return "0,00 €"


def _option_all():
    return ft.DropdownOption(key="todos", text="Todos")


def _estado_badge(estado):
    """Devuelve un Container con badge de color según estado."""
    estado_lower = (estado or "").lower()
    is_dark = get_current_theme() == "dark"
    if estado_lower == "aprobada":
        bg = "#12392B" if is_dark else "#DCFCE7"
        color = "#6EE7B7" if is_dark else "#16A34A"
        label = "Aprobada"
    elif estado_lower == "rechazada":
        bg = "#401F25" if is_dark else "#FEE2E2"
        color = "#FDA4AF" if is_dark else AppSettings.COLOR_DANGER
        label = "Rechazada"
    elif estado_lower == "pendiente":
        bg = "#443515" if is_dark else "#FEF3C7"
        color = "#FCD34D" if is_dark else "#D97706"
        label = "Pendiente"
    else:
        bg = AppSettings.COLOR_SURFACE_MUTED
        color = AppSettings.COLOR_TEXT_MUTED
        label = estado or "—"

    return ft.Container(
        content=ft.Text(label, size=10, weight=ft.FontWeight.W_700, color=color),
        bgcolor=bg,
        border_radius=10,
        padding=ft.Padding(8, 3, 8, 3),
    )


class HistoryModule:
    def __init__(self):
        self.date_from, self.date_to = _default_date_range()
        self.estado_filter = "todos"
        self.departamento_filter = "todos"
        self.rows = []
        self.message = ""
        self.message_color = AppSettings.COLOR_TEXT_MUTED
        self.show_pending_actions = False

        try:
            self.departments = fetch_departments()
        except Exception:
            self.departments = []

        try:
            self.pending_count = fetch_pending_count_for_other_role(PC_ROLE)
        except Exception:
            self.pending_count = 0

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
                offset=ft.Offset(0, 15),
            ),
        )
        self.render()

    # --- Utilidades de fecha ---

    def _date_value(self, value):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            return datetime.today().date()

    def _calendar_date_iso(self, value):
        if not value:
            return ""
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value.strip())
            except (ValueError, TypeError):
                return value.strip().split("T", 1)[0]
        if hasattr(value, "astimezone"):
            try:
                value = value.astimezone()
            except Exception:
                pass
        if hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day"):
            return f"{value.year:04d}-{value.month:02d}-{value.day:02d}"
        return str(value)

    # --- DatePicker ---

    def _show_date_picker(self, field_name):
        if not self.container.page:
            return

        def on_change(e):
            selected = e.control.value
            if not selected:
                return
            value = self._calendar_date_iso(selected)
            if field_name == "from":
                self.date_from = value
                self.date_from_field.value = _format_date_es(value)
            else:
                self.date_to = value
                self.date_to_field.value = _format_date_es(value)
            self.container.page.update()

        current_value = self.date_from if field_name == "from" else self.date_to
        picker = ft.DatePicker(
            value=self._date_value(current_value) if current_value else datetime.today().date(),
            first_date=datetime(2020, 1, 1).date(),
            last_date=datetime(2100, 12, 31).date(),
            help_text="Selecciona una fecha",
            cancel_text="Cancelar",
            confirm_text="Aceptar",
            locale=ft.Locale("es", "ES"),
            on_change=on_change,
        )
        self.container.page.show_dialog(picker)

    def _date_field(self, label, value, field_name):
        field = ft.TextField(
            label=label,
            label_style=ft.TextStyle(color="#0284c7"),
            value=_format_date_es(value) if value else "",
            dense=True,
            width=130,
            read_only=True,
            border_radius=8,
        )
        button = ft.IconButton(
            icon=ft.Icons.CALENDAR_MONTH,
            tooltip=f"Elegir fecha {label.lower()}",
            on_click=lambda e: self._show_date_picker(field_name),
        )
        return field, ft.Row(controls=[field, button], spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER)

    # --- Acciones ---

    def _apply_filters(self, e=None):
        if not self.date_from or not self.date_to:
            self.message = "Seleccione el rango de fechas"
            self.message_color = AppSettings.COLOR_DANGER
            self.render()
            self.container.update()
            return

        filters = {}
        if self.date_from:
            filters["date_from"] = self.date_from
        if self.date_to:
            filters["date_to"] = self.date_to
        if self.estado_filter and self.estado_filter != "todos":
            filters["estado"] = self.estado_filter
        if self.departamento_filter and self.departamento_filter != "todos":
            filters["departamento"] = self.departamento_filter

        self.show_pending_actions = False

        try:
            self.rows = fetch_history(**filters)
            self.message = ""
            self.message_color = AppSettings.COLOR_TEXT_MUTED
        except Exception as exc:
            self.rows = []
            self.message = f"Error al consultar: {exc}"
            self.message_color = AppSettings.COLOR_DANGER

        self.render()
        self.container.update()

    def _clear_filters(self, e=None):
        self.date_from, self.date_to = _default_date_range()
        self.estado_filter = "todos"
        self.departamento_filter = "todos"
        self.rows = []
        self.message = ""
        self.show_pending_actions = False
        self.render()
        self.container.update()

    def _show_pending(self, e=None):
        self.show_pending_actions = True
        try:
            self.rows = fetch_pending_for_other_role(PC_ROLE)
            self.pending_count = len(self.rows)
            self.message = ""
            self.message_color = "#D97706"
        except Exception as exc:
            self.rows = []
            self.message = f"Error al consultar pendientes: {exc}"
            self.message_color = AppSettings.COLOR_DANGER

        self.render()
        self.container.update()

    def _handle_approve(self, mod_id):
        return lambda e: self._show_resolution_confirmation(mod_id, "aprobar")

    def _handle_reject(self, mod_id):
        return lambda e: self._show_resolution_confirmation(mod_id, "rechazar")

    def _show_resolution_confirmation(self, mod_id, action):
        page = self.container.page
        if not page:
            return

        is_approve = action == "aprobar"
        action_label = "Aprobar" if is_approve else "Rechazar"
        description = (
            "La modificacion quedara aprobada definitivamente."
            if is_approve
            else "La modificacion se rechazara y se restaurara el estado anterior."
        )

        def close_dialog(e=None):
            page.pop_dialog()

        def confirm_action(e):
            close_dialog()
            try:
                if is_approve:
                    approve_modification(mod_id, DEVICE_ID, PC_ROLE)
                else:
                    reject_modification(mod_id, DEVICE_ID, PC_ROLE)
                background_sync_service.schedule_sync(
                    f"{action}_modificacion",
                    delay=0,
                )
                self._show_pending()
            except Exception as exc:
                self.message = f"Error al {action}: {exc}"
                self.message_color = AppSettings.COLOR_DANGER
                self.render()
                self.container.update()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                f"Confirmar {action_label.lower()}",
                weight=ft.FontWeight.BOLD,
                color=AppSettings.COLOR_TEXT_MAIN,
            ),
            content=ft.Text(description, color=AppSettings.COLOR_TEXT_MUTED),
            actions=[
                ft.OutlinedButton("Cancelar", on_click=close_dialog),
                ft.ElevatedButton(
                    action_label,
                    icon=ft.Icons.CHECK if is_approve else ft.Icons.CLOSE,
                    bgcolor=(
                        AppSettings.COLOR_ESIC_BLUE
                        if is_approve else AppSettings.COLOR_DANGER
                    ),
                    color="white",
                    on_click=confirm_action,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dialog)

    # --- Construcción de UI ---

    def _build_filters(self):
        self.date_from_field, date_from_control = self._date_field("Desde", self.date_from, "from")
        self.date_to_field, date_to_control = self._date_field("Hasta", self.date_to, "to")

        self.estado_dropdown = ft.Dropdown(
            label="Estado",
            label_style=ft.TextStyle(color="#0284c7"),
            value=self.estado_filter,
            options=[
                _option_all(),
                ft.DropdownOption(key="pendiente", text="Pendiente"),
                ft.DropdownOption(key="aprobada", text="Aprobada"),
                ft.DropdownOption(key="rechazada", text="Rechazada"),
            ],
            dense=True,
            width=150,
            border_radius=8,
            on_select=lambda e: setattr(self, "estado_filter", e.control.value),
        )

        dept_options = [_option_all()]
        for dept in self.departments:
            dept_options.append(
                ft.DropdownOption(key=dept["codigo"], text=f"{dept['codigo']} - {dept['nombre']}")
            )
        self.departamento_dropdown = ft.Dropdown(
            label="Departamento",
            label_style=ft.TextStyle(color="#0284c7"),
            value=self.departamento_filter,
            options=dept_options,
            dense=True,
            width=240,
            menu_height=260,
            border_radius=8,
            on_select=lambda e: setattr(self, "departamento_filter", e.control.value),
        )

        pending_label = f"⏳ Pendientes de Aprobación ({self.pending_count})"

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            date_from_control,
                            date_to_control,
                            self.estado_dropdown,
                            self.departamento_dropdown,
                        ],
                        spacing=10,
                    ),
                    ft.Row(
                        controls=[
                            ft.ElevatedButton(
                                "Aplicar filtros",
                                icon=ft.Icons.SEARCH,
                                on_click=self._apply_filters,
                            ),
                            ft.OutlinedButton(
                                "Limpiar",
                                icon=ft.Icons.CLEAR,
                                on_click=self._clear_filters,
                            ),
                            ft.ElevatedButton(
                                pending_label,
                                icon=ft.Icons.HOURGLASS_BOTTOM,
                                bgcolor="#4A3514" if self.pending_count > 0 and get_current_theme() == "dark" else "#FEF3C7" if self.pending_count > 0 else AppSettings.COLOR_SURFACE_MUTED,
                                color="#92400E" if self.pending_count > 0 else AppSettings.COLOR_TEXT_MUTED,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=8),
                                    padding=ft.Padding(14, 8, 14, 8),
                                ),
                                on_click=self._show_pending,
                            ),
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

    def _build_table_header(self):
        headers = [
            ("Fecha Reserva", 75),
            ("Departamento", 90),
            ("Evento", 120),
            ("Cambio", 155),
            ("Diferencia", 70),
            ("Estado", 75),
            ("Modificado por", 85),
            ("Fecha Mod.", 85),
        ]
        if self.show_pending_actions:
            headers.insert(0, ("Acciones", 100))
        else:
            headers.append(("Aprobado por", 85))

        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Container(
                        width=width,
                        content=ft.Text(label, size=10, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MUTED),
                    )
                    for label, width in headers
                ],
                spacing=6,
            ),
            padding=ft.Padding(8, 6, 8, 6),
            bgcolor=AppSettings.COLOR_SURFACE_MUTED,
            border_radius=8,
        )

    def _build_table_row(self, row):
        values = [
            (_format_date_es(row["fecha_reserva"]), 75),
            (row["departamento_nombre"] or "—", 90),
            (row["evento_nombre_modificacion"] or "—", 120),
            (row["descripcion"] or "—", 155),
            (_format_diff(row["diferencia_precio"]), 70),
        ]

        controls = [
            ft.Container(
                width=width,
                content=ft.Text(
                    value,
                    size=11,
                    color=AppSettings.COLOR_TEXT_MAIN,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            )
            for value, width in values
        ]

        # Estado badge
        estado = row["estado"] if "estado" in row.keys() else (row["tipo_cambio"] if "tipo_cambio" in row.keys() else "—")
        controls.append(ft.Container(width=75, content=_estado_badge(estado)))

        # Modificado por
        controls.append(
            ft.Container(
                width=85,
                content=ft.Text(
                    _role_display_name(row["rol_origen"]),
                    size=11,
                    color=AppSettings.COLOR_TEXT_MAIN,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            )
        )

        # Fecha modificación
        controls.append(
            ft.Container(
                width=85,
                content=ft.Text(
                    _format_date_es(row["fecha_modificacion"]),
                    size=11,
                    color=AppSettings.COLOR_TEXT_MAIN,
                ),
            )
        )

        if not self.show_pending_actions:
            resuelto = "—"
            try:
                resuelto = _role_display_name(row["rol_resolucion"])
            except (IndexError, KeyError):
                pass
            controls.append(
                ft.Container(
                    width=85,
                    content=ft.Text(
                        resuelto,
                        size=11,
                        color=AppSettings.COLOR_TEXT_MAIN,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                )
            )

        # Acciones (solo en modo pendientes). Se muestran primero para que
        # siempre sean visibles aunque la tabla exceda el ancho disponible.
        if self.show_pending_actions:
            estado_lower = (estado or "").lower()
            if estado_lower == "pendiente":
                mod_id = row["id"]
                action_controls = ft.Row(
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.CHECK_CIRCLE,
                            icon_color=AppSettings.COLOR_ESIC_BLUE,
                            icon_size=20,
                            tooltip="Confirmar",
                            on_click=self._handle_approve(mod_id),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.CANCEL,
                            icon_color=AppSettings.COLOR_DANGER,
                            icon_size=20,
                            tooltip="Rechazar",
                            on_click=self._handle_reject(mod_id),
                        ),
                    ],
                    spacing=0,
                )
            else:
                action_controls = ft.Text("—", size=11, color="#94A3B8")
            controls.insert(0, ft.Container(width=100, content=action_controls))

        return ft.Container(
            content=ft.Row(
                controls=controls,
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=8,
            border=create_border(1, AppSettings.COLOR_BORDER),
            border_radius=8,
            bgcolor=AppSettings.COLOR_CONTENT,
            shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=6, offset=ft.Offset(0, 2)),
        )

    def _build_table(self):
        if not self.rows:
            body = [
                ft.Container(
                    content=ft.Text(
                        "Sin datos para los filtros seleccionados.",
                        size=12,
                        color=AppSettings.COLOR_TEXT_MUTED,
                    ),
                    padding=12,
                )
            ]
        else:
            body = [self._build_table_row(row) for row in self.rows]

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "DETALLE DE MODIFICACIONES",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=AppSettings.COLOR_TEXT_MUTED,
                    ),
                    self._build_table_header(),
                    ft.Column(controls=body, spacing=6, height=280, scroll=ft.ScrollMode.AUTO),
                ],
                spacing=8,
            ),
            expand=True,
        )

    # --- Render ---

    def render(self):
        self.container.content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text(
                                    "HISTORIAL DE MODIFICACIONES",
                                    size=22,
                                    weight=ft.FontWeight.BOLD,
                                    color=AppSettings.COLOR_TEXT_MAIN,
                                ),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                    ],
                ),
                self._build_filters(),
                self._build_table(),
            ],
            spacing=10,
        )


def create_history_page():
    """Crea la página de historial de modificaciones."""
    module = HistoryModule()
    return ft.Column(
        controls=[module.container],
        scroll=ft.ScrollMode.AUTO,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True,
    )
