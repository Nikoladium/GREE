from datetime import datetime

import flet as ft

from config.settings import AppSettings
from services import calendar_service, reservation_rules, reservation_service
from utils.row_utils import as_dict
from views.pages.calendar import day_view, month_view
from views.pages.calendar.reservation_create import render_reservation_form
from views.pages.calendar.reservation_edit import render_reservation_editor_dialog
from views.pages.calendar.ui_helpers import create_border, create_icon_button


class CalendarModule:
    MONTHS = [
        "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ]
    WEEKDAYS = ["Lun", "Mar", "Mie", "Jue", "Vie", "Sab", "Dom"]

    def __init__(self):
        now = datetime.now()
        self.year = now.year
        self.month = now.month
        self.container = ft.Container(
            width=900,
            height=600,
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

    def change_month(self, delta):
        self.month += delta
        if self.month > 12:
            self.month = 1
            self.year += 1
        elif self.month < 1:
            self.month = 12
            self.year -= 1
        self.render()
        self.container.update()

    def create_nav_button(self, icon_name, tooltip, delta):
        return create_icon_button(icon_name, tooltip, lambda e: self.change_month(delta))

    def create_back_button(self):
        return create_icon_button(ft.Icons.CHEVRON_LEFT, "Volver al calendario", lambda e: self.open_calendar())

    def create_close_button(self, on_click, tooltip="Cerrar"):
        return create_icon_button(ft.Icons.CLOSE, tooltip, on_click)

    def get_day_reservation_summary(self, day_date):
        return calendar_service.fetch_day_reservation_summary(day_date)

    def get_month_reservation_summaries(self, year, month):
        return calendar_service.fetch_month_reservation_summaries(year, month)

    def get_day_style(self, reservations_count, pax_total):
        background = AppSettings.COLOR_DAY_EMPTY
        text_color = AppSettings.COLOR_TEXT_MAIN
        border = create_border(1, AppSettings.COLOR_BORDER)

        if reservations_count >= 3 or pax_total > 80:
            background = AppSettings.COLOR_DAY_DANGER_BG
            text_color = AppSettings.COLOR_DANGER
            border = create_border(2, AppSettings.COLOR_DANGER)
        elif reservations_count == 2:
            background = AppSettings.COLOR_DAY_WARNING_BG
            text_color = AppSettings.COLOR_WARNING
            border = create_border(2, AppSettings.COLOR_WARNING)
        elif reservations_count == 1:
            background = AppSettings.COLOR_DAY_SUCCESS_BG
            text_color = AppSettings.COLOR_SUCCESS
            border = create_border(2, AppSettings.COLOR_SUCCESS)

        return background, text_color, border

    def get_spaces(self):
        return calendar_service.fetch_spaces()

    def get_day_reservations(self, day_date):
        return calendar_service.fetch_day_reservations(day_date)

    def get_departments(self):
        return calendar_service.fetch_departments()

    def get_responsibles(self):
        return calendar_service.fetch_responsibles()

    def get_requesters(self):
        return calendar_service.fetch_requesters()

    def get_event_types(self):
        return calendar_service.fetch_event_types()

    def get_event_extras(self, event_id):
        return calendar_service.fetch_event_extras(event_id)

    def get_intolerances(self):
        return calendar_service.fetch_intolerances()

    def is_slot_busy(self, reservations, space_id, slot_start, slot_end):
        return reservation_rules.is_slot_busy(reservations, space_id, slot_start, slot_end)

    def get_slot_reservation_context(self, reservations, space_id, slot_start, slot_end):
        return reservation_rules.find_slot_reservation(reservations, space_id, slot_start, slot_end)

    def _build_extra_dtos(self, extra_fields):
        return [
            {
                "extra": as_dict(item[0]),
                "value": item[1].value if item[1] is not None else None,
            }
            for item in (extra_fields or [])
        ]

    def _show_save_error(self, message_text, message, use_page=False):
        message_text.value = message
        message_text.color = AppSettings.COLOR_DANGER
        if use_page and self.container.page:
            self.container.page.update()
        else:
            self.container.update()

    def save_reservation(
        self,
        day_date,
        space_id,
        start_dropdown,
        end_dropdown,
        pax_field,
        department_dropdown,
        responsible_dropdown,
        requester_dropdown,
        event_dropdown,
        intolerance_fields,
        extra_fields,
        comments_field,
        message_text,
    ):
        intolerance_dtos = [
            {"id": item[0], "value": (item[1].value if item[1] is not None else None)}
            for item in (intolerance_fields or [])
        ]
        try:
            result = reservation_service.create_reservation(
                day_date=day_date,
                space_id=space_id,
                start_time=start_dropdown.value,
                end_time=end_dropdown.value,
                pax_value=pax_field.value,
                department_code=department_dropdown.value,
                responsible_code=responsible_dropdown.value,
                requester_id=requester_dropdown.value,
                event_id=event_dropdown.value,
                comments=comments_field.value,
                intolerance_fields=intolerance_dtos,
                extra_fields=self._build_extra_dtos(extra_fields),
            )
        except Exception as exc:
            self._show_save_error(message_text, f"Error al guardar la reserva: {exc}")
            return

        if not result["ok"]:
            self._show_save_error(message_text, result["message"])
            return

        self.render_day(day_date)
        self.container.update()

    def open_calendar(self):
        self.render()
        self.container.update()

    def open_day(self, day_date):
        self.render_day(day_date)
        self.container.update()

    def open_reservation_form(self, day_date, space, start_minutes):
        self.render_reservation_form(day_date, space, start_minutes)
        self.container.update()

    def open_reservation_editor(self, day_date, reservation_id):
        detail = reservation_service.get_reservation_detail(reservation_id)
        if not detail["ok"]:
            self.render_day(day_date)
            self.container.update()
            return

        dialog = render_reservation_editor_dialog(
            self,
            day_date,
            detail["reservation"],
            detail["intolerances"],
            detail["extras"],
        )
        self.container.page.show_dialog(dialog)

    def close_dialog(self):
        if self.container.page:
            self.container.page.pop_dialog()

    def update_reservation(
        self,
        day_date,
        reservation_id,
        space_dropdown,
        start_dropdown,
        end_dropdown,
        pax_field,
        department_dropdown,
        responsible_dropdown,
        requester_dropdown,
        event_dropdown,
        intolerance_fields,
        extra_fields,
        comments_field,
        message_text,
    ):
        intolerance_dtos = [
            {"id": item[0], "value": (item[1].value if item[1] is not None else None)}
            for item in (intolerance_fields or [])
        ]
        try:
            result = reservation_service.update_reservation(
                reservation_id=reservation_id,
                day_date=day_date,
                space_id=int(space_dropdown.value),
                start_time=start_dropdown.value,
                end_time=end_dropdown.value,
                pax_value=pax_field.value,
                department_code=department_dropdown.value,
                responsible_code=responsible_dropdown.value,
                requester_id=requester_dropdown.value,
                event_id=event_dropdown.value,
                comments=comments_field.value,
                intolerance_fields=intolerance_dtos,
                extra_fields=self._build_extra_dtos(extra_fields),
            )
        except Exception as exc:
            self._show_save_error(message_text, f"Error al guardar la reserva: {exc}", use_page=True)
            return

        if not result["ok"]:
            self._show_save_error(message_text, result["message"], use_page=True)
            return

        self.close_dialog()
        self.render_day(day_date)
        self.container.update()

    def cancel_reservation(self, day_date, reservation_id, message_text, confirm_state):
        if not confirm_state["armed"]:
            confirm_state["armed"] = True
            message_text.value = "Pulsa otra vez Cancelar reserva para confirmar el borrado."
            message_text.color = AppSettings.COLOR_DANGER
            self.container.page.update()
            return

        result = reservation_service.cancel_reservation(reservation_id)
        if not result["ok"]:
            message_text.value = result["message"]
            message_text.color = AppSettings.COLOR_DANGER
            self.container.page.update()
            return

        self.close_dialog()
        self.render_day(day_date)
        self.container.update()

    def render(self):
        self.container.width = 900
        self.container.content = month_view.render_month(self)

    def render_day(self, day_date):
        self.container.width = 900
        self.container.content = day_view.render_day(self, day_date)

    def render_reservation_form(self, day_date, space, start_minutes):
        self.container.width = 760
        self.container.content = render_reservation_form(self, day_date, space, start_minutes)


def create_calendar_page():
    return CalendarModule().container
