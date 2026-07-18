import flet as ft
from config.device_identity import get_pc_display_name
from config.settings import AppSettings
import os
import sys

def get_asset_path(filename):
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, "assets", filename)
    return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", filename)


class Sidebar(ft.Container):
    def __init__(self, on_nav_change, on_sync_click=None, on_theme_toggle=None, theme_name="light", active_route="calendario", sync_status_control=None, sync_button=None):
        self.on_nav_change = on_nav_change
        self.on_sync_click = on_sync_click
        self.on_theme_toggle = on_theme_toggle
        self.theme_name = theme_name
        self.active_route = active_route
        self.sync_status_control = sync_status_control
        self.sync_button = sync_button
        
        # Almacenar referencias a los contenedores de los botones para poder actualizarlos dinámicamente
        self.nav_buttons = {}
        
        super().__init__(
            width=260,
            gradient=ft.LinearGradient(
                begin=ft.Alignment(1, -1), # Superior derecha
                end=ft.Alignment(-1, 1),   # Inferior izquierda
                colors=["#050B14", "#334155"] # Transición: Casi negro -> Slate azulado
            ),
            border=ft.Border(right=ft.BorderSide(1, "#15FFFFFF"))
        )
        self.build_sidebar()

    def build_sidebar(self):
        sync_indicator = self.sync_status_control if self.sync_status_control is not None else ft.Container(height=0)
        sync_btn_content = ft.Row(
            controls=[
                ft.Icon(ft.Icons.SYNC, size=20),
                ft.Text("Sincronizar nube", size=15, weight=ft.FontWeight.W_600),
            ],
            spacing=10,
            alignment=ft.MainAxisAlignment.CENTER,
        )
        sync_btn = self.sync_button if self.sync_button is not None else ft.TextButton(
            content=sync_btn_content,
            width=220,
            height=45,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
                bgcolor={
                    ft.ControlState.HOVERED: "#3300529B", # Destello azul translúcido sutil (Sodexo Blue @ 20% alpha)
                    ft.ControlState.DEFAULT: "#0DFFFFFF", # Blanco muy translúcido (5% alpha)
                },
                color={
                    ft.ControlState.HOVERED: "#FFFFFF",
                    ft.ControlState.DEFAULT: "#CBD5E1",
                },
                side={
                    ft.ControlState.HOVERED: ft.BorderSide(1.2, "#99FFFFFF"), # Borde blanco brillante (60% alpha)
                    ft.ControlState.DEFAULT: ft.BorderSide(1.0, "#33FFFFFF"), # Borde blanco translúcido tenue (20% alpha)
                }
            ),
            on_click=lambda e: self.on_sync_click() if self.on_sync_click else None
        )

        # Crear botones de navegación persistentes
        self.nav_buttons["calendario"] = self.create_nav_button(ft.Icons.CALENDAR_MONTH_ROUNDED, "CALENDARIO", "calendario")
        self.nav_buttons["eventos"] = self.create_nav_button(ft.Icons.RESTAURANT_ROUNDED, "SERVICIOS", "eventos")
        self.nav_buttons["departamentos"] = self.create_nav_button(ft.Icons.BUSINESS_ROUNDED, "DEPARTAMENTOS", "departamentos")
        self.nav_buttons["exportar"] = self.create_nav_button(ft.Icons.RECEIPT_LONG_ROUNDED, "FACTURACIÓN", "exportar")
        self.nav_buttons["/historial"] = self.create_nav_button(ft.Icons.HISTORY, "HISTORIAL", "/historial")

        self.content = ft.Column(
            controls=[
                # Espaciador flexible arriba del logo para centrarlo verticalmente
                ft.Container(expand=True),
                ft.Container(
                    content=ft.Image(
                        src=get_asset_path("icono_barra.png"),
                        height=95,
                        fit="contain",
                        opacity=0.85
                    ),
                    alignment=ft.Alignment(0, 0),
                    width=260,
                    padding=ft.Padding(20, 0, 20, 0)
                ),
                # Espaciador flexible arriba para centrar los botones verticalmente
                ft.Container(expand=True),
                self.nav_buttons["calendario"],
                self.nav_buttons["eventos"],
                self.nav_buttons["departamentos"],
                self.nav_buttons["exportar"],
                self.nav_buttons["/historial"],
                # Espaciador flexible abajo
                ft.Container(expand=True),
                ft.Container(
                    content=ft.TextButton(
                        content=ft.Row(
                            controls=[
                                ft.Icon(
                                    ft.Icons.DARK_MODE_OUTLINED if self.theme_name == "light" else ft.Icons.LIGHT_MODE_OUTLINED,
                                    size=18,
                                ),
                                ft.Text(
                                    "Modo oscuro" if self.theme_name == "light" else "Modo claro",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                ),
                            ],
                            spacing=8,
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                        width=220,
                        height=40,
                        style=ft.ButtonStyle(color="#A7F3D0"),
                        on_click=lambda e: self.on_theme_toggle() if self.on_theme_toggle else None,
                    ),
                    alignment=ft.Alignment(0, 0),
                    width=260,
                ),
                ft.Container(
                    content=ft.Text(
                        f"EQUIPO: {get_pc_display_name().upper()}",
                        size=11,
                        color="#94A3B8",
                        weight=ft.FontWeight.W_600,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    alignment=ft.Alignment(0, 0),
                    width=260,
                    padding=ft.Padding(10, 4, 10, 8),
                ),
                ft.Container(
                    content=sync_btn,
                    alignment=ft.Alignment(0, 0),
                    width=260,
                ),
                sync_indicator,
                ft.Container(height=10),
            ],
            spacing=3,
            expand=True,
        )

    def create_nav_button(self, icon_name, title, route):
        is_active = (route == self.active_route)
        
        # Indicador vertical sutil (borde redondeado izquierdo en lugar del borde completo rígido de la caja)
        indicator = ft.Container(
            width=3,
            height=20,
            bgcolor="#F59E0B" if is_active else ft.Colors.TRANSPARENT,
            border_radius=2,
        )
        
        btn_content = ft.Row(
            controls=[
                ft.Container(width=10), # Margen izquierdo interno del botón
                indicator,             # Indicador rojo sutil
                ft.Container(width=5),  # Espacio tras el indicador
                ft.Icon(icon_name, color="#E2E8F0" if is_active else "#94A3B8", size=22),
                ft.Text(title, color="#E2E8F0" if is_active else "#94A3B8", size=15, weight=ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL),
            ],
            spacing=10,
        )
        
        btn = ft.TextButton(
            content=btn_content,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=8),
                bgcolor={
                    ft.ControlState.HOVERED: "#020617",
                    ft.ControlState.DEFAULT: ft.Colors.TRANSPARENT,
                },
            ),
            on_click=lambda e: self.on_nav_change(route),
            width=240,
            height=50,
        )
        
        # Almacenamos el TextButton dentro de un contenedor decorado (estilo "Píldora Flotante" con 10px de margen a los lados)
        container = ft.Container(
            content=btn,
            bgcolor="#020617" if is_active else ft.Colors.TRANSPARENT,
            border_radius=8,
            width=240,
            height=50,
            margin=ft.Margin(10, 0, 10, 0),
        )
        return container

    def set_active_route(self, route):
        """Actualiza los estilos visuales de los botones sin recrear el sidebar ni reparentar controles."""
        self.active_route = route
        for r, container in self.nav_buttons.items():
            is_active = (r == route)
            # Actualizar decoración del contenedor
            container.bgcolor = "#020617" if is_active else ft.Colors.TRANSPARENT
            
            # Actualizar colores de los elementos internos (Icono, Texto e Indicador)
            try:
                btn = container.content
                row = btn.content
                indicator = row.controls[1]
                icon = row.controls[3]
                text = row.controls[4]
                
                indicator.bgcolor = "#F59E0B" if is_active else ft.Colors.TRANSPARENT
                icon.color = "#E2E8F0" if is_active else "#94A3B8"
                text.color = "#E2E8F0" if is_active else "#94A3B8"
                text.weight = ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL
            except Exception:
                pass
        try:
            self.update()
        except Exception:
            pass

def create_sidebar(on_nav_change, on_sync_click=None, on_theme_toggle=None, theme_name="light", active_route="calendario", sync_status_control=None, sync_button=None):
    """Función de compatibilidad que retorna una instancia de la clase Sidebar."""
    return Sidebar(
        on_nav_change=on_nav_change,
        on_sync_click=on_sync_click,
        on_theme_toggle=on_theme_toggle,
        theme_name=theme_name,
        active_route=active_route,
        sync_status_control=sync_status_control,
        sync_button=sync_button
    )
