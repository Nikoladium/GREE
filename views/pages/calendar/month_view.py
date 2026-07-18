import calendar as cal_module
from datetime import date

import flet as ft

from config.settings import AppSettings
from models.pending_modifications_repository import fetch_history
from views.pages.calendar.ui_helpers import create_border


def render_month(module):
    cal = cal_module.monthcalendar(module.year, module.month)
    month_name = f"{module.MONTHS[module.month - 1]} {module.year}".upper()
    day_height = 66 if len(cal) == 6 else 78
    today = date.today()
    summaries = module.get_month_reservation_summaries(module.year, module.month)
    month_start = date(module.year, module.month, 1)
    month_end = date(module.year, module.month, cal_module.monthrange(module.year, module.month)[1])
    try:
        pending_rows = fetch_history(
            date_from=month_start.isoformat(),
            date_to=month_end.isoformat(),
            estado="pendiente",
        )
        pending_dates = {row["fecha_reserva"] for row in pending_rows}
    except Exception:
        pending_dates = set()

    header = ft.Row(
        controls=[
            module.create_nav_button(ft.Icons.CHEVRON_LEFT, "Mes anterior", -1),
            ft.Text(month_name, size=24, weight=ft.FontWeight.W_800, color=AppSettings.COLOR_TEXT_MAIN, text_align=ft.TextAlign.CENTER, expand=True),
            module.create_nav_button(ft.Icons.CHEVRON_RIGHT, "Mes siguiente", 1),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    weekday_header = ft.Row(
        controls=[
            ft.Container(
                content=ft.Text(
                    day.upper(),
                    weight=ft.FontWeight.BOLD,
                    color="#94A3B8",
                    size=11,
                    style=ft.TextStyle(letter_spacing=1.5)
                ),
                alignment=ft.Alignment(0, 0),
                expand=True,
            )
            for day in module.WEEKDAYS
        ],
        spacing=6,
    )

    calendar_rows = []
    for week in cal:
        row = ft.Row(spacing=6)
        for day in week:
            if day == 0:
                row.controls.append(ft.Container(expand=True, height=day_height))
                continue

            day_date = date(module.year, module.month, day)
            reservations_count, pax_total = summaries.get(day_date.isoformat(), (0, 0))
            background, text_color, border = module.get_day_style(reservations_count, pax_total)
            is_today = day_date == today
            has_pending_modification = day_date.isoformat() in pending_dates

            if is_today:
                day_number_control = ft.Container(
                    content=ft.Text(str(day), size=12, weight=ft.FontWeight.BOLD, color="white"),
                    alignment=ft.Alignment(0, 0),
                    width=26,
                    height=26,
                    bgcolor=AppSettings.COLOR_ESIC_BLUE,
                    border_radius=13,
                )
            else:
                day_number_control = ft.Text(str(day), size=16, weight=ft.FontWeight.BOLD, color=text_color)

            day_card = ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                day_number_control,
                                ft.Container(
                                    width=8,
                                    height=8,
                                    bgcolor=ft.Colors.ORANGE,
                                    border_radius=4,
                                    tooltip="Modificación pendiente de aprobación",
                                    visible=has_pending_modification,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.START,
                        ),
                    ],
                    spacing=2,
                ),
                bgcolor=background,
                border=border,
                border_radius=8,
                padding=8,
                alignment=ft.Alignment(-1, -1),
                expand=True,
                height=day_height,
                shadow=ft.BoxShadow(color="#33415522", blur_radius=10, offset=ft.Offset(0, 3)) if is_today else None,
                on_click=lambda e, selected_date=day_date: module.open_day(selected_date),
                ink=True,
            )
            row.controls.append(day_card)
        calendar_rows.append(row)

    def create_legend_item(color_hex, label_text):
        return ft.Row(
            controls=[
                ft.Container(width=12, height=12, border_radius=6, bgcolor=color_hex),
                ft.Text(label_text, size=13, color=AppSettings.COLOR_TEXT_MUTED, weight=ft.FontWeight.W_500)
            ],
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER
        )

    legend = ft.Row(
        controls=[
            create_legend_item(AppSettings.COLOR_SUCCESS, "Una reserva"),
            create_legend_item(AppSettings.COLOR_WARNING, "Dos reservas"),
            create_legend_item(AppSettings.COLOR_DANGER, "Tres o más reservas"),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=30
    )

    return ft.Column(
        controls=[
            header,
            ft.Container(height=4),
            weekday_header,
            *calendar_rows,
            ft.Container(height=4),
            legend,
        ],
        spacing=6,
    )
