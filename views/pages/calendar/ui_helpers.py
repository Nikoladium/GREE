import flet as ft

from config.settings import AppSettings
from views.components.ui_helpers import create_border


def create_icon_button(icon_name, tooltip, on_click):
    return ft.IconButton(
        icon=icon_name,
        icon_color=AppSettings.COLOR_TEXT_MUTED,
        icon_size=24,
        tooltip=tooltip,
        width=40,
        height=40,
        bgcolor=AppSettings.COLOR_SURFACE_ALT,
        hover_color=AppSettings.COLOR_SURFACE_MUTED,
        padding=0,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
        on_click=on_click,
    )


def format_minutes(minutes):
    hour = minutes // 60
    minute = minutes % 60
    return f"{hour:02d}:{minute:02d}"


def time_options(start_minutes, end_minutes):
    return [
        ft.DropdownOption(key=format_minutes(minutes), text=format_minutes(minutes))
        for minutes in range(start_minutes, end_minutes + 1, 30)
    ]
