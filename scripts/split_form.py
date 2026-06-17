import os

file_path = r"c:\GREE\views\pages\calendar\reservation_form.py"
dir_path = os.path.dirname(file_path)

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# The file has these top-level definitions:
# import ...
# def update_control...
# def apply_people_options...
# def create_intolerances_grid...
# def create_reservation_controls...
# def render_reservation_form...
# def render_reservation_editor_dialog...

idx_render = content.find("def render_reservation_form(")
idx_dialog = content.find("def render_reservation_editor_dialog(")

controls_content = content[:idx_render]
render_content = content[idx_render:idx_dialog]
dialog_content = content[idx_dialog:]

imports = """import flet as ft
from config.settings import AppSettings
from services import reservation_rules
from utils.row_utils import as_dict
from views.pages.calendar.extras_controls import create_extras_container, populate_extras_container
from views.pages.calendar.ui_helpers import create_border, format_minutes, time_options, create_icon_button
"""

controls_code = controls_content

create_code = imports + "from views.pages.calendar.reservation_controls import create_reservation_controls\n\n" + render_content
edit_code = imports + "from views.pages.calendar.reservation_controls import create_reservation_controls\n\n" + dialog_content

with open(os.path.join(dir_path, "reservation_controls.py"), "w", encoding="utf-8") as f:
    f.write(controls_code)

with open(os.path.join(dir_path, "reservation_create.py"), "w", encoding="utf-8") as f:
    f.write(create_code)

with open(os.path.join(dir_path, "reservation_edit.py"), "w", encoding="utf-8") as f:
    f.write(edit_code)

print("Split completed successfully.")
