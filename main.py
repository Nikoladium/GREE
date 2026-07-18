import flet as ft
from config.device_identity import get_pc_display_name
from config.settings import AppSettings
from config.theme_manager import get_current_theme, initialize_theme

initialize_theme()

from views.main_layout import MainLayout
from models.database import init_db
import os
import sys
import ctypes

# Configuración del AppUserModelID en Windows para asegurar que se muestre el icono personalizado
if sys.platform == "win32":
    try:
        myappid = "gree.reservas.app.v1.0"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass



def main(page: ft.Page):
    def handle_exception(e):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(str(getattr(e, "data", e))),
            bgcolor=AppSettings.COLOR_DANGER,
        )
        page.snack_bar.open = True
        page.update()

    page.on_error = handle_exception

    # 1. Configuración de la ventana
    page.title = f"{AppSettings.APP_TITLE} - {get_pc_display_name()}"
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        _icon_base = sys._MEIPASS
    else:
        _icon_base = os.path.dirname(os.path.abspath(__file__))
    page.window.icon = os.path.join(_icon_base, "assets", "icono_escritorio_GREE_v3_transparente.ico")
    page.window.width = AppSettings.WINDOW_WIDTH
    page.window.height = AppSettings.WINDOW_HEIGHT
    page.window.min_width = AppSettings.WINDOW_MIN_WIDTH
    page.window.min_height = AppSettings.WINDOW_MIN_HEIGHT
    page.window.maximized = True
    
    # 2. Estilos globales de la página
    page.bgcolor = AppSettings.COLOR_BG
    page.padding = 0  # El padding lo maneja nuestro MainLayout
    page.theme = ft.Theme(color_scheme_seed="#004B93")
    page.dark_theme = ft.Theme(color_scheme_seed="#18A77B")
    page.theme_mode = (
        ft.ThemeMode.DARK if get_current_theme() == "dark" else ft.ThemeMode.LIGHT
    )
    
    # 3. Inicializar la vista principal
    app_layout = MainLayout(page)
    
    # 4. Renderizar vista inicial
    page.add(app_layout.view)
    page.update()

    # 5. Sincronización automática
    if os.getenv("TURSO_URL") and os.getenv("TURSO_AUTH_TOKEN"):
        app_layout.handle_sync(manual=False)

if __name__ == "__main__":
    init_db()
    ft.run(main)
