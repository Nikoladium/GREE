"""Paletas visuales y persistencia de la preferencia por dispositivo."""

from __future__ import annotations

import json
import os
from pathlib import Path

from config.settings import AppSettings


THEMES = {
    "light": {
        "COLOR_BG": "#F4F7F6", "COLOR_CONTENT": "#FFFFFF",
        "COLOR_SURFACE_ALT": "#F8FAFC", "COLOR_SURFACE_MUTED": "#F1F5F9",
        "COLOR_BORDER": "#E2E8F0", "COLOR_TEXT_MAIN": "#1E293B",
        "COLOR_TEXT_MUTED": "#64748B", "COLOR_TEXT_SUBTLE": "#94A3B8",
        "COLOR_PRIMARY": "#C8102E", "COLOR_SECONDARY": "#00529B",
        "COLOR_ESIC_BLUE": "#004B93", "COLOR_TODAY": "#334155",
        "COLOR_GRID_LINE": "#E2E8F0", "COLOR_HOVER_CELL": "#F3F4F6",
        "COLOR_TIMELINE_HOVER_BG": "#EFF6FF", "COLOR_SHADOW": "#1E293B22",
        "COLOR_TIMELINE_EVENT_BG": "#FEF2F2", "COLOR_TIMELINE_EVENT_BORDER": "#EF4444",
        "COLOR_TIMELINE_CLEANUP_BG": "#FEFCE8", "COLOR_TIMELINE_CLEANUP_BORDER": "#F59E0B",
        "COLOR_DAY_EMPTY": "#FFFFFF", "COLOR_DAY_SUCCESS_BG": "#F0FDF4",
        "COLOR_DAY_WARNING_BG": "#FEFCE8", "COLOR_DAY_DANGER_BG": "#FEF2F2",
    },
    "dark": {
        "COLOR_BG": "#06100F", "COLOR_CONTENT": "#0D1B1A",
        "COLOR_SURFACE_ALT": "#122624", "COLOR_SURFACE_MUTED": "#17302D",
        "COLOR_BORDER": "#294A45", "COLOR_TEXT_MAIN": "#E7F5F1",
        "COLOR_TEXT_MUTED": "#9ABCB4", "COLOR_TEXT_SUBTLE": "#6F968D",
        "COLOR_PRIMARY": "#2DD4A3", "COLOR_SECONDARY": "#38BDF8",
        "COLOR_ESIC_BLUE": "#18A77B", "COLOR_TODAY": "#19A974",
        "COLOR_GRID_LINE": "#294A45", "COLOR_HOVER_CELL": "#19332F",
        "COLOR_TIMELINE_HOVER_BG": "#173A34", "COLOR_SHADOW": "#00000066",
        "COLOR_TIMELINE_EVENT_BG": "#351E23", "COLOR_TIMELINE_EVENT_BORDER": "#FB7185",
        "COLOR_TIMELINE_CLEANUP_BG": "#332A16", "COLOR_TIMELINE_CLEANUP_BORDER": "#FBBF24",
        "COLOR_DAY_EMPTY": "#0D1B1A", "COLOR_DAY_SUCCESS_BG": "#103127",
        "COLOR_DAY_WARNING_BG": "#332A16", "COLOR_DAY_DANGER_BG": "#351E23",
    },
}

_current_theme = "light"


def _preferences_path():
    app_data = os.getenv("APPDATA")
    base = Path(app_data) / "GREE" if app_data else Path.home() / ".gree"
    base.mkdir(parents=True, exist_ok=True)
    return base / "preferences.json"


def load_theme():
    try:
        data = json.loads(_preferences_path().read_text(encoding="utf-8"))
        return data.get("theme") if data.get("theme") in THEMES else "light"
    except (OSError, ValueError):
        return "light"


def apply_theme(theme_name):
    global _current_theme
    theme_name = theme_name if theme_name in THEMES else "light"
    for setting, value in THEMES[theme_name].items():
        setattr(AppSettings, setting, value)
    _current_theme = theme_name
    return theme_name


def save_theme(theme_name):
    theme_name = apply_theme(theme_name)
    _preferences_path().write_text(
        json.dumps({"theme": theme_name}, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )


def initialize_theme():
    return apply_theme(load_theme())


def get_current_theme():
    return _current_theme
