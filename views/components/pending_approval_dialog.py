import flet as ft
from datetime import datetime

from config.settings import AppSettings


def _format_date_es(value):
    """Convierte YYYY-MM-DD a dd/mm/yyyy."""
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


def _build_item_card(page, item, on_action_callback):
    """Construye una tarjeta para un item de modificación pendiente."""
    mod_id = item["id"]

    # --- Estado visual ---
    status_ref = {"current": None}

    # --- Contenedor de acciones (se reemplaza tras actuar) ---
    action_container = ft.Ref[ft.Container]()

    def _handle_action(action, label, bgcolor):
        def handler(e):
            if status_ref["current"] is not None:
                return  # Ya se actuó

            status_ref["current"] = action

            # Determinar colores según acción
            if action == "aprobada":
                card_bg = AppSettings.COLOR_DAY_SUCCESS_BG
                status_color = AppSettings.COLOR_SUCCESS
                status_text = "✅ APROBADA"
            elif action == "rechazada":
                card_bg = AppSettings.COLOR_DAY_DANGER_BG
                status_color = AppSettings.COLOR_DANGER
                status_text = "❌ RECHAZADA"
            else:  # pendiente (posponer)
                card_bg = AppSettings.COLOR_SURFACE_ALT
                status_color = AppSettings.COLOR_TEXT_MUTED
                status_text = "⏳ POSPUESTA"

            # Actualizar fondo de la tarjeta
            card_container.bgcolor = card_bg
            # Reemplazar botones por texto de estado
            action_container.current.content = ft.Text(
                status_text,
                size=13,
                weight=ft.FontWeight.W_700,
                color=status_color,
                text_align=ft.TextAlign.CENTER,
            )
            card_container.update()

            # Callback al llamador
            if on_action_callback:
                on_action_callback(mod_id, action)

        return handler

    # --- Cabecera: Fecha + Espacio ---
    header_row = ft.Row(
        controls=[
            ft.Icon(ft.Icons.CALENDAR_TODAY_OUTLINED, size=14, color="#64748B"),
            ft.Text(
                _format_date_es(item["fecha_reserva"]),
                size=13,
                weight=ft.FontWeight.W_600,
                color=AppSettings.COLOR_TEXT_MAIN,
            ),
            ft.Container(width=8),
            ft.Icon(ft.Icons.MEETING_ROOM_OUTLINED, size=14, color="#64748B"),
            ft.Text(
                item["espacio_nombre"] or "—",
                size=13,
                weight=ft.FontWeight.W_600,
                color=AppSettings.COLOR_ESIC_BLUE,
            ),
        ],
        spacing=4,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # --- Horario ---
    hora_inicio = item["hora_inicio"] or ""
    hora_fin = item["hora_fin"] or ""
    horario_text = f"{hora_inicio} - {hora_fin}" if hora_inicio and hora_fin else ""

    # --- Departamento + Responsable ---
    info_row = ft.Row(
        controls=[
            ft.Text(
                f"Depto: {item['departamento_nombre'] or '—'}",
                size=11,
                color=AppSettings.COLOR_TEXT_MUTED,
            ),
            ft.Text("•", size=11, color="#CBD5E1"),
            ft.Text(
                f"Resp: {item['responsable_nombre'] or '—'}",
                size=11,
                color=AppSettings.COLOR_TEXT_MUTED,
            ),
            ft.Text("•", size=11, color="#CBD5E1") if horario_text else ft.Container(),
            ft.Text(
                horario_text,
                size=11,
                color=AppSettings.COLOR_TEXT_MUTED,
            ) if horario_text else ft.Container(),
        ],
        spacing=4,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    event_row = ft.Row(
        controls=[
            ft.Icon(ft.Icons.RESTAURANT_OUTLINED, size=13, color=AppSettings.COLOR_ESIC_BLUE),
            ft.Text(
                item["evento_nombre_modificacion"] or "Evento sin nombre",
                size=11,
                weight=ft.FontWeight.W_600,
                color=AppSettings.COLOR_TEXT_MAIN,
            ),
            ft.Text("•", size=11, color="#CBD5E1"),
            ft.Icon(ft.Icons.PEOPLE_OUTLINE, size=13, color="#64748B"),
            ft.Text(
                f"{item['reserva_pax']} pax",
                size=11,
                weight=ft.FontWeight.W_600,
                color=AppSettings.COLOR_TEXT_MAIN,
            ),
        ],
        spacing=4,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # --- Descripción del cambio ---
    descripcion_row = ft.Container(
        content=ft.Text(
            item["descripcion"] or "Sin descripción",
            size=12,
            color=AppSettings.COLOR_TEXT_MAIN,
            max_lines=3,
            overflow=ft.TextOverflow.ELLIPSIS,
        ),
        padding=ft.Padding(0, 4, 0, 4),
    )

    # --- Precios ---
    diferencia = float(item["diferencia_precio"] or 0)
    diff_color = AppSettings.COLOR_DANGER if diferencia > 0 else AppSettings.COLOR_SUCCESS if diferencia < 0 else AppSettings.COLOR_TEXT_MUTED

    price_row = ft.Row(
        controls=[
            ft.Text("Diferencia:", size=11, color="#64748B", weight=ft.FontWeight.W_600),
            ft.Container(
                content=ft.Text(
                    _format_diff(diferencia),
                    size=11,
                    weight=ft.FontWeight.W_700,
                    color=diff_color,
                ),
                bgcolor=AppSettings.COLOR_SURFACE_ALT,
                border_radius=4,
                padding=ft.Padding(6, 2, 6, 2),
            ),
        ],
        spacing=4,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # --- Modificado por ---
    mod_by_row = ft.Row(
        controls=[
            ft.Icon(ft.Icons.PERSON_OUTLINE, size=12, color="#94A3B8"),
            ft.Text(
                f"Modificado por: {item['rol_origen'] or '—'}",
                size=10,
                color="#94A3B8",
                italic=True,
            ),
            ft.Text("•", size=10, color="#CBD5E1"),
            ft.Text(
                _format_date_es(item["fecha_modificacion"]),
                size=10,
                color="#94A3B8",
                italic=True,
            ),
        ],
        spacing=4,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # --- Botones de acción ---
    actions_row = ft.Container(
        ref=action_container,
        content=ft.Row(
            controls=[
                ft.OutlinedButton(
                    content=ft.Text("Posponer", size=11),
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(12, 6, 12, 6),
                        side=ft.BorderSide(1, "#CBD5E1"),
                    ),
                    on_click=_handle_action("pendiente", "Posponer", AppSettings.COLOR_SURFACE_ALT),
                ),
                ft.ElevatedButton(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CLOSE, size=16),
                        ft.Text("Rechazar", size=11),
                    ], spacing=4),
                    bgcolor=AppSettings.COLOR_DANGER,
                    color="white",
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(12, 6, 12, 6),
                    ),
                    on_click=_handle_action("rechazada", "Rechazar", AppSettings.COLOR_DANGER),
                ),
                ft.ElevatedButton(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK, size=16),
                        ft.Text("Confirmar", size=11),
                    ], spacing=4),
                    bgcolor=AppSettings.COLOR_ESIC_BLUE,
                    color="white",
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(12, 6, 12, 6),
                    ),
                    on_click=_handle_action("aprobada", "Confirmar", AppSettings.COLOR_ESIC_BLUE),
                ),
            ],
            spacing=8,
            alignment=ft.MainAxisAlignment.END,
        ),
    )

    # --- Tarjeta completa ---
    card_container = ft.Container(
        content=ft.Column(
            controls=[
                header_row,
                info_row,
                event_row,
                ft.Divider(height=1, color=AppSettings.COLOR_BORDER),
                descripcion_row,
                price_row,
                mod_by_row,
                ft.Container(height=4),
                actions_row,
            ],
            spacing=4,
            tight=True,
        ),
        padding=ft.Padding(14, 10, 14, 10),
        border_radius=12,
        bgcolor=AppSettings.COLOR_CONTENT,
        border=ft.Border(
            top=ft.BorderSide(1, AppSettings.COLOR_BORDER),
            right=ft.BorderSide(1, AppSettings.COLOR_BORDER),
            bottom=ft.BorderSide(1, AppSettings.COLOR_BORDER),
            left=ft.BorderSide(1, AppSettings.COLOR_BORDER),
        ),
        shadow=ft.BoxShadow(color=ft.Colors.BLACK_12, blur_radius=6, offset=ft.Offset(0, 2)),
    )

    return card_container


def show_pending_approvals_dialog(page, pending_items, on_action_callback, on_close_callback=None):
    """Muestra un diálogo con las modificaciones pendientes de aprobación.

    Args:
        page: La página Flet actual.
        pending_items: Lista de sqlite3.Row con las modificaciones pendientes.
        on_action_callback: Función callback(modification_id, action) donde
            action es 'aprobada', 'pendiente' o 'rechazada'.
    """
    if not pending_items:
        return

    # Construir tarjetas
    cards = [
        _build_item_card(page, item, on_action_callback)
        for item in pending_items
    ]

    # Lista scrollable
    items_list = ft.Column(
        controls=cards,
        spacing=10,
        scroll=ft.ScrollMode.AUTO,
        height=400,
    )

    # Título
    title = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(
                    "⚠️ MODIFICACIONES PENDIENTES DE APROBACIÓN",
                    size=18,
                    weight=ft.FontWeight.W_800,
                    color=AppSettings.COLOR_ESIC_BLUE,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text(
                    f"{len(pending_items)} modificación(es) requieren tu revisión",
                    size=12,
                    color=AppSettings.COLOR_TEXT_MUTED,
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        alignment=ft.Alignment(0, 0),
    )

    # Contenido
    content = ft.Container(
        width=620,
        content=items_list,
    )

    panel_width = 660
    panel_height = 570
    page_width = page.width or 1280
    page_height = page.height or 720
    overlay = ft.Stack(expand=True, clip_behavior=ft.ClipBehavior.NONE)
    panel = ft.Container(
        width=panel_width,
        height=panel_height,
        left=max(20, (page_width - panel_width) / 2),
        top=max(20, (page_height - panel_height) / 2),
        bgcolor=AppSettings.COLOR_CONTENT,
        border=ft.Border.all(1, AppSettings.COLOR_BORDER),
        border_radius=18,
        padding=18,
        shadow=ft.BoxShadow(
            color=AppSettings.COLOR_SHADOW,
            blur_radius=40,
            spread_radius=5,
            offset=ft.Offset(0, 14),
        ),
    )

    def on_drag(e):
        delta = e.local_delta
        if not delta:
            return
        max_left = max(0, (page.width or page_width) - panel_width)
        max_top = max(0, (page.height or page_height) - panel_height)
        panel.left = min(max(0, (panel.left or 0) + delta.x), max_left)
        panel.top = min(max(0, (panel.top or 0) + delta.y), max_top)
        panel.update()

    draggable_title = ft.GestureDetector(
        content=ft.Container(content=title, padding=ft.Padding(8, 4, 8, 8)),
        mouse_cursor=ft.MouseCursor.MOVE,
        drag_interval=10,
        on_pan_update=on_drag,
    )
    panel.content = ft.Column(
        controls=[
            draggable_title,
            content,
            ft.Row(
                controls=[
                    ft.OutlinedButton(
                        "Cerrar",
                        icon=ft.Icons.CLOSE,
                        on_click=lambda e: _close_dialog(page, overlay, on_close_callback),
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
        ],
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    overlay.controls = [ft.Container(expand=True, bgcolor="#99000000"), panel]
    page.overlay.append(overlay)
    page.update()


def _close_dialog(page, overlay, on_close_callback=None):
    """Cierra el panel arrastrable de modificaciones pendientes."""
    if overlay in page.overlay:
        page.overlay.remove(overlay)
    if on_close_callback:
        on_close_callback()
    page.update()
