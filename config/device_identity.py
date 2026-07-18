"""Identidad inmutable de la variante compilada y fallback de desarrollo."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv


_DEFAULT_NAMES = {
    "admin_secretaria": "Administracion",
    "admin_cafeteria": "Cafeteria",
}


def _load_identity():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        identity_path = Path(sys._MEIPASS) / "device_identity.json"
        if not identity_path.is_file():
            raise RuntimeError("El ejecutable no contiene una identidad de equipo valida.")
        identity = json.loads(identity_path.read_text(encoding="utf-8"))
        role = identity.get("role")
        if role not in _DEFAULT_NAMES:
            raise RuntimeError(f"Rol de equipo no valido: {role!r}")
        return role, identity.get("display_name") or _DEFAULT_NAMES[role]

    load_dotenv()
    role = os.getenv("PC_ROLE", "admin_secretaria").strip()
    if role not in _DEFAULT_NAMES:
        role = "admin_secretaria"
    return role, os.getenv("PC_DISPLAY_NAME", _DEFAULT_NAMES[role]).strip()


PC_ROLE, PC_DISPLAY_NAME = _load_identity()


def get_pc_role():
    return PC_ROLE


def get_pc_display_name():
    return PC_DISPLAY_NAME
