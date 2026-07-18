
import flet as ft
import socket
import libsql_client
import os
import urllib.parse
from services.sync_service import SyncError

from config.settings import AppSettings
from config.device_identity import get_pc_role
from config.theme_manager import get_current_theme, save_theme
from models.database import DEVICE_ID
from models.pending_modifications_repository import (
    approve_modification,
    fetch_pending_for_other_role,
    postpone_modification,
    reject_modification,
)
from services import background_sync_service, sync_service
from views.components.pending_approval_dialog import show_pending_approvals_dialog
from views.components.sidebar import create_sidebar
from views.pages.calendar_page import create_calendar_page
from views.pages.departments_page import create_departments_page
from views.pages.events_page import create_events_page
from views.pages.export_page import create_export_page
from views.pages.history_page import create_history_page


def safe_print(*args, **kwargs):
    try:
        import sys
        if sys.stdout is not None:
            msg = " ".join(str(arg) for arg in args)
            sys.stdout.write(msg + "\n")
            sys.stdout.flush()
    except Exception:
        pass
    try:
        import sys
        from pathlib import Path
        import time
        IS_FROZEN = getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')
        if IS_FROZEN:
            app_data_dir = os.getenv("APPDATA")
            if app_data_dir:
                log_path = Path(app_data_dir) / "GREE" / "sync_log.txt"
            else:
                log_path = Path(sys.executable).parent / "sync_log.txt"
        else:
            log_path = Path(__file__).resolve().parents[1] / "sync_log.txt"
            
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        msg = " ".join(str(arg) for arg in args)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"[{timestamp}] {msg}\n")
    except Exception:
        pass


class MainLayout:
    def __init__(self, page: ft.Page):
        super().__init__()
        self.page = page
        self.active_route = "calendario"
        self.pc_role = get_pc_role()
        self._is_syncing = False

        self.sync_status_icon = ft.ProgressRing(
            width=12,
            height=12,
            color="#CBD5E1",
            stroke_width=2,
        )
        self.sync_status_text = ft.Text(
            "Sincronizando...",
            color="#CBD5E1",
            size=11,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
            text_align=ft.TextAlign.CENTER,
        )
        # Contenedor interno estilizado (cuadro de estado con bordes y fondo)
        self.sync_indicator_inner = ft.Container(
            content=ft.Row(
                controls=[self.sync_status_icon, self.sync_status_text],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=220,
            padding=ft.Padding(10, 6, 10, 6),
            border_radius=6,
            bgcolor="#0F172A",
            border=ft.Border.all(1, "#334155"),
        )
        # Contenedor externo de alineación para la barra lateral (ancho 260px, centrado)
        self.sync_indicator = ft.Container(
            content=self.sync_indicator_inner,
            alignment=ft.Alignment(0, 0),
            width=260,
            visible=False,
        )

        sync_btn_content = ft.Row(
            controls=[
                ft.Icon(ft.Icons.SYNC, size=20),
                ft.Text("Sincronizar nube", size=15, weight=ft.FontWeight.W_600),
            ],
            spacing=10,
            alignment=ft.MainAxisAlignment.CENTER,
        )
        self.sync_button = ft.TextButton(
            content=sync_btn_content,
            width=220,
            height=45,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
                bgcolor={
                    ft.ControlState.HOVERED: "#1AFFFFFF",
                    ft.ControlState.DEFAULT: "#0DFFFFFF",
                },
                color={
                    ft.ControlState.HOVERED: "#FFFFFF",
                    ft.ControlState.DEFAULT: "#CBD5E1",
                }
            ),
            on_click=lambda e: self.handle_sync(manual=True)
        )

        self.sidebar = self._build_sidebar()
        self.content_area = ft.Container(
            content=create_calendar_page(),
            expand=True,
            padding=20,
            bgcolor=AppSettings.COLOR_BG,
            alignment=ft.Alignment(0, 0),
        )
        self.main_row = ft.Row(
            controls=[self.sidebar, self.content_area],
            spacing=0,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.view = self.main_row

    def _build_sidebar(self):
        return create_sidebar(
            on_nav_change=self.handle_nav_change,
            on_sync_click=lambda: self.handle_sync(manual=True),
            on_theme_toggle=self.handle_theme_toggle,
            theme_name=get_current_theme(),
            active_route=self.active_route,
            sync_status_control=self.sync_indicator,
            sync_button=self.sync_button,
        )

    def handle_theme_toggle(self):
        """Alterna y persiste el tema, reconstruyendo la vista activa."""
        new_theme = "dark" if get_current_theme() == "light" else "light"
        save_theme(new_theme)
        self.page.theme_mode = (
            ft.ThemeMode.DARK if new_theme == "dark" else ft.ThemeMode.LIGHT
        )
        self.page.bgcolor = AppSettings.COLOR_BG
        self.content_area.bgcolor = AppSettings.COLOR_BG
        self.sidebar = self._build_sidebar()
        self.main_row.controls[0] = self.sidebar
        self.handle_nav_change(self.active_route)

    def _refresh_page(self):
        try:
            self.page.update()
        except Exception:
            pass

    def _set_sync_indicator(
        self,
        message,
        *,
        visible=True,
        syncing=True,
        color="#CBD5E1",
        bgcolor="#0F172A",
    ):
        self.sync_status_icon.visible = syncing
        self.sync_status_icon.color = color
        self.sync_status_text.value = message
        self.sync_status_text.color = color
        self.sync_indicator_inner.bgcolor = bgcolor
        self.sync_indicator.visible = visible
        self._refresh_page()

    def _hide_sync_indicator(self):
        self.sync_indicator.visible = False
        self._refresh_page()

    def handle_nav_change(self, route: str):
        """Carga la vista correspondiente al menu lateral."""
        self.active_route = route
        if hasattr(self.sidebar, "set_active_route"):
            self.sidebar.set_active_route(route)
        else:
            self.sidebar = self._build_sidebar()
            self.main_row.controls[0] = self.sidebar
        self.content_area.content = ft.ProgressRing()
        self._refresh_page()

        if route == "calendario":
            self.change_view(create_calendar_page())
        elif route == "eventos":
            self.change_view(create_events_page())
        elif route == "departamentos":
            self.change_view(create_departments_page())
        elif route == "exportar":
            self.change_view(create_export_page())
        elif route == "/historial":
            self.change_view(create_history_page())
        else:
            self.change_view(
                ft.Text(
                    f"Estas en la seccion: {route.upper()}",
                    color=AppSettings.COLOR_TEXT_MAIN,
                    size=30,
                    weight=ft.FontWeight.BOLD,
                )
            )

    def change_view(self, new_view_control: ft.Control):
        """Cambia el contenido de la zona central."""
        self.content_area.content = new_view_control
        self._refresh_page()

    def _handle_pending_action(self, modification_id, action):
        """Persiste la accion elegida en el dialogo de aprobaciones."""
        if action == "aprobada":
            approve_modification(modification_id, DEVICE_ID, self.pc_role)
            background_sync_service.schedule_sync(
                "aprobar_modificacion",
                delay=0,
            )
        elif action == "rechazada":
            reject_modification(modification_id, DEVICE_ID, self.pc_role)
            background_sync_service.schedule_sync(
                "rechazar_modificacion",
                delay=0,
            )
        elif action == "pendiente":
            postpone_modification(modification_id, self.pc_role)

        if action in ("aprobada", "rechazada") and self.active_route == "calendario":
            self.change_view(create_calendar_page())

    def _show_pending_approvals(self):
        """Muestra las modificaciones pendientes creadas por el otro rol."""
        pending_items = fetch_pending_for_other_role(self.pc_role)
        if pending_items:
            show_pending_approvals_dialog(
                self.page,
                pending_items,
                self._handle_pending_action,
                on_close_callback=self._refresh_after_pending_dialog,
            )

    def _refresh_after_pending_dialog(self):
        if self.active_route == "calendario":
            self.change_view(create_calendar_page())

    def handle_sync(self, manual=False):
        """Descarga de la nube y sube cambios locales en segundo plano."""
        if self._is_syncing:
            return

        self._is_syncing = True
        if hasattr(self, "sync_button") and self.sync_button:
            self.sync_button.disabled = True
            try:
                self.sync_button.update()
            except Exception:
                pass

        self._set_sync_indicator("Sincronizando...", visible=True, syncing=True)

        def run_sync():
            safe_print("[SYNC] Inicio de la sincronización en segundo plano...")
            # 1. Comprobación rápida de conectividad a internet para evitar esperas y bloqueos de aiohttp (5 minutos por defecto)
            has_internet = False
            turso_url = os.getenv("TURSO_URL", "")
            try:
                if turso_url.startswith("libsql://"):
                    turso_url = "https://" + turso_url.removeprefix("libsql://")
                parsed = urllib.parse.urlparse(turso_url)
                host = parsed.hostname or "google.com"
            except Exception:
                host = "google.com"

            safe_print(f"[SYNC] Comprobando conexión socket con {host} y google.com...")
            # Intentar conectar con un timeout muy ajustado (2.0 segundos)
            for test_host in (host, "google.com"):
                try:
                    socket.create_connection((test_host, 443), timeout=2.0)
                    has_internet = True
                    safe_print(f"[SYNC] Conexión exitosa a {test_host}")
                    break
                except Exception as socket_err:
                    safe_print(f"[SYNC] Conexión fallida a {test_host}: {socket_err}")
                    continue

            if not has_internet:
                safe_print("[SYNC] Sin internet detectable. Mostrando advertencia de error...")
                import time
                time.sleep(1.5)
                
                # Mostrar el error directamente en el indicador del sidebar
                self._set_sync_indicator(
                    "IMPOSIBLE CONECTAR CON LA RED",
                    visible=True,
                    syncing=False,
                    color="#FCA5A5",
                    bgcolor="#450A0A",
                )
                self.page.snack_bar = ft.SnackBar(
                    content=ft.Text("IMPOSIBLE CONECTAR CON LA RED"),
                    bgcolor=AppSettings.COLOR_DANGER,
                )
                self.page.snack_bar.open = True
                self._refresh_page()
                safe_print("[SYNC] Advertencia roja mostrada en la barra lateral.")

                # Liberar estado y habilitar botón al final
                self._is_syncing = False
                if hasattr(self, "sync_button") and self.sync_button:
                    self.sync_button.disabled = False
                    try:
                        self.sync_button.update()
                    except Exception:
                        pass
                return

            # 2. Con conexión a internet, proceder con la sincronización bidireccional
            try:
                result = sync_service.sync_bidirectional()
                pull_stats = result.get("first_pull_stats", {})
                had_changes = any(
                    tbl.get("inserted", 0) + tbl.get("updated", 0) > 0
                    for tbl in pull_stats.values()
                )

                if had_changes:
                    self.change_view(create_calendar_page())

                if manual:
                    self._set_sync_indicator(
                        "Sincronizado",
                        visible=True,
                        syncing=False,
                        color="#86EFAC",
                        bgcolor="#052E1A",
                    )
                    import time
                    time.sleep(1.5)
                    self._hide_sync_indicator()
                else:
                    self._hide_sync_indicator()

                self._show_pending_approvals()

                # Liberar estado y habilitar botón al final
                self._is_syncing = False
                if hasattr(self, "sync_button") and self.sync_button:
                    self.sync_button.disabled = False
                    try:
                        self.sync_button.update()
                    except Exception:
                        pass
            except Exception as e:
                import traceback
                safe_print(f"[SYNC ERROR] Sincronización fallida: {e}")
                safe_print(traceback.format_exc())

                # Mostrar el error directamente en el indicador del sidebar
                self._set_sync_indicator(
                    "ERROR AL SINCRONIZAR",
                    visible=True,
                    syncing=False,
                    color="#FCA5A5",
                    bgcolor="#450A0A",
                )
                self.page.snack_bar = ft.SnackBar(
                    content=ft.Text("ERROR AL SINCRONIZAR"),
                    bgcolor=AppSettings.COLOR_DANGER,
                )
                self.page.snack_bar.open = True
                self._refresh_page()
                safe_print("[SYNC ERROR] Advertencia roja mostrada por excepción.")

                # Liberar estado y habilitar botón al final
                self._is_syncing = False
                if hasattr(self, "sync_button") and self.sync_button:
                    self.sync_button.disabled = False
                    try:
                        self.sync_button.update()
                    except Exception:
                        pass

        self.page.run_thread(run_sync)
