import flet as ft

from config.settings import AppSettings
from services import reservation_service
from services.reservation_rules import parse_time_to_minutes
from utils.row_utils import as_dict
from views.pages.calendar.ui_helpers import create_border, format_minutes


def create_busy_tooltip(context):
    if context is None:
        return None
    reservation = context["reservation"]
    if context["phase"] == "cleanup":
        return f"Reacondicionamiento de reserva #{reservation['id']}"
    return f"Reserva #{reservation['id']}"


def get_day_segments(module, reservations, space_id, day_date):
    start_time = 8 * 60  # 480 minutos (8:00 AM)
    end_time = 22 * 60   # 1320 minutos (10:00 PM)
    step = 30            # Bloques de 30 minutos
    
    segments = []
    current_type = None  # 'free', 'event', 'cleanup'
    current_res_id = None
    current_start = start_time
    
    for current_time in range(start_time, end_time, step):
        slot_start = current_time
        slot_end = current_time + step
        
        context = module.get_slot_reservation_context(reservations, space_id, slot_start, slot_end)
        
        if context is None:
            block_type = "free"
            res_id = None
        else:
            block_type = context["phase"]
            res_id = context["reservation"]["id"]
            
        if current_type is None:
            current_type = block_type
            current_res_id = res_id
            current_start = slot_start
            continue
            
        if block_type != current_type or (res_id != current_res_id and res_id is not None):
            segments.append({
                "type": current_type,
                "res_id": current_res_id,
                "start": current_start,
                "end": slot_start,
                "duration": slot_start - current_start,
                "context": module.get_slot_reservation_context(reservations, space_id, current_start, slot_start) if current_type != "free" else None
            })
            current_type = block_type
            current_res_id = res_id
            current_start = slot_start
            
    segments.append({
        "type": current_type,
        "res_id": current_res_id,
        "start": current_start,
        "end": end_time,
        "duration": end_time - current_start,
        "context": module.get_slot_reservation_context(reservations, space_id, current_start, end_time) if current_type != "free" else None
    })
    
    return segments


def render_day(module, day_date):
    spaces = module.get_spaces()
    reservations = module.get_day_reservations(day_date)
    hours = list(range(8, 22))

    formatted_date = day_date.strftime("%d/%m/%Y")

    # Bottom horizontal inspector bar for reservation details
    popover_content = ft.Column(spacing=4, expand=True)
    
    popover_card = ft.Container(
        content=popover_content,
        width=None,
        bgcolor="#F8FAFC",
        border=create_border(1, "#E2E8F0"),
        border_radius=12,
        padding=ft.Padding(16, 12, 16, 12),
        height=84,
    )
    
    current_loaded_res_id = [None]

    def restore_placeholder():
        popover_content.controls = [
            ft.Row(
                controls=[
                    ft.Icon(ft.Icons.INFO_OUTLINE, color="#94A3B8", size=16),
                    ft.Text(
                        "Pasa el cursor sobre cualquier reserva para ver sus detalles en tiempo real aquí.",
                        size=11,
                        color="#94A3B8",
                        weight=ft.FontWeight.W_500,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            )
        ]

    restore_placeholder()

    def update_popover(res_id):
        if current_loaded_res_id[0] == res_id:
            return
        current_loaded_res_id[0] = res_id
        
        res_data = reservation_service.get_reservation_detail(res_id)
        if not res_data.get("ok", False):
            return
        
        reservation = as_dict(res_data["reservation"])
        extras = [as_dict(e) for e in res_data.get("extras", [])]
        
        # Column 1: Event & Space
        col1 = ft.Column(
            controls=[
                ft.Text(
                    reservation['evento_nombre'],
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=AppSettings.COLOR_TEXT_MAIN,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.ROOM, color=AppSettings.COLOR_PRIMARY, size=14),
                        ft.Text(reservation['espacio_nombre'], size=11, color=AppSettings.COLOR_TEXT_MUTED),
                    ],
                    spacing=4,
                ),
            ],
            spacing=4,
            expand=4,
        )
        
        # Column 2: Schedule & PAX
        col2 = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.ACCESS_TIME, color=AppSettings.COLOR_TEXT_MUTED, size=14),
                        ft.Text(
                            f"{reservation['hora_inicio']} - {reservation['hora_fin']}",
                            size=11,
                            weight=ft.FontWeight.W_600,
                            color=AppSettings.COLOR_TEXT_MAIN,
                        ),
                    ],
                    spacing=4,
                ),
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.PEOPLE, color=AppSettings.COLOR_TEXT_MUTED, size=14),
                        ft.Text(f"{reservation['pax']} pax", size=11, color=AppSettings.COLOR_TEXT_MAIN),
                    ],
                    spacing=4,
                ),
            ],
            spacing=4,
            expand=3,
        )
        
        # Column 3: Department, Responsible, and Requester
        dept_name = reservation.get("departamento_nombre") or reservation["departamento_codigo"]
        resp_name = reservation.get("responsable_nombre") or reservation["responsable_codigo"]
        sol_name = reservation.get("solicitante_nombre") or "No indicado"
        
        col3 = ft.Column(
            controls=[
                ft.Text(f"Depto: {dept_name}", size=11, color=AppSettings.COLOR_TEXT_MUTED, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(f"Responsable: {resp_name}", size=11, color=AppSettings.COLOR_TEXT_MUTED, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(f"Solicitante: {sol_name}", size=11, color=AppSettings.COLOR_TEXT_MUTED, overflow=ft.TextOverflow.ELLIPSIS),
            ],
            spacing=2,
            expand=5,
        )
        
        # Column 4: Comments and Extras (optional)
        comments_str = reservation.get("comentarios_excepcion") or ""
        extras_list = [e['nombre'] for e in extras]
        extras_str = ", ".join(extras_list) if extras_list else ""
        
        col4_controls = []
        if comments_str:
            col4_controls.append(
                ft.Text(
                    f"Notas: {comments_str}",
                    size=10,
                    color=AppSettings.COLOR_TEXT_MUTED,
                    italic=True,
                    overflow=ft.TextOverflow.ELLIPSIS,
                )
            )
        if extras_str:
            col4_controls.append(
                ft.Text(
                    f"Extras: {extras_str}",
                    size=10,
                    color=AppSettings.COLOR_PRIMARY,
                    weight=ft.FontWeight.BOLD,
                    overflow=ft.TextOverflow.ELLIPSIS,
                )
            )
            
        col4 = ft.Column(
            controls=col4_controls,
            spacing=2,
            expand=4,
        )
        
        popover_content.controls = [
            ft.Row(
                controls=[col1, col2, col3, col4] if col4_controls else [col1, col2, col3],
                spacing=16,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            )
        ]

    def make_busy_hover(selected_res_id):
        def on_hover(e):
            if e.data == "true" or e.data is True:
                update_popover(selected_res_id)
            else:
                restore_placeholder()
                current_loaded_res_id[0] = None
            popover_card.update()
        return on_hover

    header = ft.Row(
        controls=[
            module.create_back_button(),
            ft.Text(
                formatted_date, 
                size=24, 
                weight=ft.FontWeight.W_800, 
                color=AppSettings.COLOR_TEXT_MAIN, 
                text_align=ft.TextAlign.CENTER, 
                expand=True
            ),
            module.create_close_button(lambda e: module.open_calendar(), "Cerrar y volver al calendario"),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    hour_header = ft.Row(
        controls=[
            ft.Container(width=170),
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Container(
                            content=ft.Text(
                                f"{hour:02d}:00",
                                size=11,
                                color="#64748B",
                                weight=ft.FontWeight.W_500,
                            ),
                            alignment=ft.Alignment(0, 0),
                            expand=True,
                        )
                        for hour in hours
                    ],
                    spacing=0,
                    expand=True,
                ),
                expand=True,
                padding=ft.Padding(1, 0, 1, 0),
            ),
        ],
        spacing=8,
    )

    space_rows = []
    for space in spaces:
        timeline_cells = []
        segments = get_day_segments(module, reservations, space["id"], day_date)
        
        for idx, segment in enumerate(segments):
            if segment["type"] == "free":
                current = segment["start"]
                while current < segment["end"]:
                    next_hour_boundary = ((current // 60) + 1) * 60
                    cell_end = min(next_hour_boundary, segment["end"])
                    cell_duration = cell_end - current
                    
                    cell_start_time = current
                    
                    # Plus icon for hover
                    plus_icon = ft.Icon(ft.Icons.ADD, color="#059669", size=18, visible=False)
                    
                    def make_on_hover(p_icon):
                        def on_hover(e):
                            is_hovered = (e.data == "true" or e.data is True)
                            e.control.bgcolor = AppSettings.COLOR_TIMELINE_HOVER_BG if is_hovered else ft.Colors.TRANSPARENT
                            p_icon.visible = is_hovered
                            e.control.update()
                        return on_hover

                    timeline_cells.append(
                        ft.Container(
                            content=plus_icon,
                            alignment=ft.Alignment(0, 0),
                            bgcolor=ft.Colors.TRANSPARENT,
                            border=ft.Border(right=ft.BorderSide(1, AppSettings.COLOR_GRID_LINE)) if (cell_end % 60 == 0 and cell_end < 22 * 60) else None,
                            expand=cell_duration,
                            height=44,
                            tooltip=f"{format_minutes(cell_start_time)}-{format_minutes(cell_end)}",
                            on_click=lambda e, selected_start=cell_start_time, selected_space=space: module.open_reservation_form(day_date, selected_space, selected_start),
                            on_hover=make_on_hover(plus_icon),
                            ink=True,
                        )
                    )
                    current = cell_end
            else:
                context = segment["context"]
                res_id = segment["res_id"]
                
                # Check neighbors to determine corners and margins for cohesion
                has_prev_same = (idx > 0 and segments[idx - 1]["res_id"] == res_id)
                has_next_same = (idx < len(segments) - 1 and segments[idx + 1]["res_id"] == res_id)
                
                is_event = (segment["type"] == "event")
                is_cleanup = (segment["type"] == "cleanup")
                
                # Default style (isolated segment)
                border_radius = ft.BorderRadius.all(6)
                margin = ft.Margin(2, 4, 2, 4)
                
                if is_event:
                    bgcolor = "#FEE2E2" # Soft pastel red
                    left_border_color = "#EF4444"
                    border_radius = ft.BorderRadius.only(top_left=6, bottom_left=6) if has_next_same else ft.BorderRadius.all(6)
                    margin = ft.Margin(2, 4, 0, 4) if has_next_same else ft.Margin(2, 4, 2, 4)
                    
                    border = ft.Border(
                        left=ft.BorderSide(4, left_border_color),
                        top=ft.BorderSide(1, left_border_color + "33"),
                        right=ft.BorderSide(0 if has_next_same else 1, left_border_color + "33"),
                        bottom=ft.BorderSide(1, left_border_color + "33"),
                    )
                else:
                    bgcolor = "#FEF3C7" # Soft pastel orange
                    left_border_color = "#F59E0B"
                    border_radius = ft.BorderRadius.only(top_right=6, bottom_right=6) if has_prev_same else ft.BorderRadius.all(6)
                    margin = ft.Margin(0, 4, 2, 4) if has_prev_same else ft.Margin(2, 4, 2, 4)
                    
                    border = ft.Border(
                        left=ft.BorderSide(0 if has_prev_same else 4, left_border_color),
                        top=ft.BorderSide(1, left_border_color + "33"),
                        right=ft.BorderSide(1, left_border_color + "33"),
                        bottom=ft.BorderSide(1, left_border_color + "33"),
                    )
                
                on_click = lambda e, selected_res_id=res_id: module.open_reservation_editor(day_date, selected_res_id)
                
                timeline_cells.append(
                    ft.Container(
                        bgcolor=bgcolor,
                        border=border,
                        border_radius=border_radius,
                        expand=segment["duration"],
                        height=36,
                        margin=margin,
                        alignment=ft.Alignment(0, 0),
                        tooltip=create_busy_tooltip(context),
                        on_click=on_click,
                        on_hover=make_busy_hover(res_id),
                        ink=True,
                    )
                )

        space_rows.append(
            ft.Row(
                controls=[
                    ft.TextButton(
                        content=ft.Text(space["nombre"], size=13, weight=ft.FontWeight.W_600),
                        width=170,
                        height=44,
                        style=ft.ButtonStyle(
                            color=AppSettings.COLOR_TEXT_MAIN,
                            bgcolor={
                                ft.ControlState.HOVERED: "#F1F5F9",
                                ft.ControlState.DEFAULT: ft.Colors.TRANSPARENT,
                            },
                            alignment=ft.Alignment(-1, 0),
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                        on_click=lambda e, selected_space=space: module.open_reservation_form(day_date, selected_space, 8 * 60),
                    ),
                    ft.Container(
                        content=ft.Row(controls=timeline_cells, spacing=0, expand=True),
                        bgcolor="#F8FAFC",
                        border=create_border(1, AppSettings.COLOR_GRID_LINE),
                        border_radius=8,
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        expand=True,
                        height=44,
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )

    main_column = ft.Column(
        controls=[
            header,
            ft.Container(height=8),
            hour_header,
            *space_rows,
            ft.Container(height=12),
            popover_card,
        ],
        spacing=8,
    )

    return main_column

