import flet as ft
from config.settings import AppSettings
from services import reservation_rules
from utils.row_utils import as_dict
from views.pages.calendar.extras_controls import create_extras_container, populate_extras_container
from views.pages.calendar.ui_helpers import create_border, format_minutes, time_options, create_icon_button
from views.pages.calendar.reservation_controls import create_reservation_controls

def render_reservation_editor_dialog(module, day_date, reservation, reservation_intolerances, reservation_extras):
    spaces = module.get_spaces()
    departments = module.get_departments()
    responsibles = module.get_responsibles()
    requesters = module.get_requesters()
    event_types = module.get_event_types()
    intolerances = module.get_intolerances()
    selected_counts = {
        row["intolerancia_id"]: row["pax"]
        for row in reservation_intolerances
    }
    selected_extra_ids = {row["extra_id"] for row in reservation_extras}
    confirm_state = {"armed": False}

    fuera_de_ventana = reservation_rules.is_outside_time_window(day_date)

    controls = create_reservation_controls(
        module,
        departments,
        responsibles,
        requesters,
        event_types,
        intolerances,
        start_value=reservation["hora_inicio"],
        end_value=reservation["hora_fin"],
        pax_value=str(reservation["pax"]),
        department_value=reservation["departamento_codigo"],
        responsible_value=reservation["responsable_codigo"],
        requester_value=reservation["solicitante_id"],
        event_value=str(reservation["evento_id"]),
        comments_value=reservation["comentarios_excepcion"] or "",
        selected_counts=selected_counts,
        selected_extra_ids=selected_extra_ids,
        spaces=spaces,
        space_value=reservation["espacio_id"],
    )

    # Ajustar campos para que no queden estirados ni ocupen el 100% de la pantalla
    controls["space_dropdown"].expand = False
    controls["space_dropdown"].width = 350
    
    controls["start_dropdown"].expand = False
    controls["start_dropdown"].width = 169  # 169 + 169 + 12 = 350px
    
    controls["end_dropdown"].expand = False
    controls["end_dropdown"].width = 169
    
    controls["pax_field"].expand = False
    controls["pax_field"].width = 85
    
    controls["event_dropdown"].expand = False
    controls["event_dropdown"].width = 253  # 85 + 253 + 12 = 350px
    
    controls["department_dropdown"].expand = False
    controls["department_dropdown"].width = 350
    
    controls["responsible_dropdown"].expand = False
    controls["responsible_dropdown"].width = 350
    
    controls["requester_dropdown"].expand = False
    controls["requester_dropdown"].width = 350

    controls["comments_field"].expand = False
    controls["comments_field"].width = 350
    controls["comments_field"].multiline = True
    controls["comments_field"].min_lines = 3
    controls["comments_field"].max_lines = 3
    
    controls["intolerances_grid"].width = 350
    controls["extras_container"].width = 350

    price_fields_notice = ft.Container(visible=False)
    if fuera_de_ventana:
        controls["pax_field"].disabled = True
        controls["event_dropdown"].disabled = True
        for _, checkbox in controls["extra_fields"]:
            checkbox.disabled = True

        price_fields_notice = ft.Container(
            content=ft.Text(
                "Los campos de precio no se pueden modificar para reservas anteriores a la semana pasada",
                size=11,
                color=AppSettings.COLOR_TEXT_MUTED,
                italic=True,
                text_align=ft.TextAlign.CENTER,
            ),
            width=350,
            padding=ft.Padding(8, 2, 8, 2),
            alignment=ft.Alignment(0, 0),
        )

    edit_title = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(
                    "Editar Reserva",
                    size=24,
                    weight=ft.FontWeight.W_800,
                    color=AppSettings.COLOR_ESIC_BLUE,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Row(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.CALENDAR_TODAY_OUTLINED, size=16, color="#64748B"),
                                ft.Text(f"Fecha: {day_date.strftime('%d/%m/%Y')}", size=14, color="#64748B", weight=ft.FontWeight.W_500),
                            ],
                            spacing=4,
                        ),
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.NUMBERS_OUTLINED, size=16, color="#64748B"),
                                ft.Text(f"ID: #{reservation['id']}", size=14, color="#64748B", weight=ft.FontWeight.W_500),
                            ],
                            spacing=4,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=60,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
        alignment=ft.Alignment(0, 0),
    )

    body_row = ft.Row(
        controls=[
            # Columna Izquierda (Horario y Ubicación + Organiza)
            ft.Column(
                controls=[
                    # Cuadrante 1: Horario y Ubicación
                    ft.Row(
                        controls=[
                            ft.Text(
                                "HORARIO Y UBICACIÓN", 
                                size=14, 
                                weight=ft.FontWeight.W_700, 
                                color="#64748B", 
                                style=ft.TextStyle(letter_spacing=1.8)
                            )
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=8),
                    controls["space_dropdown"],
                    ft.Container(height=4),
                    ft.Row(
                        controls=[controls["start_dropdown"], controls["end_dropdown"]], 
                        spacing=12,
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=10),
                    ft.Divider(height=1, color=AppSettings.COLOR_BORDER),
                    ft.Container(height=10),
                    # Cuadrante 3: Organiza
                    ft.Row(
                        controls=[
                            ft.Text(
                                "ORGANIZA", 
                                size=14, 
                                weight=ft.FontWeight.W_700, 
                                color="#64748B", 
                                style=ft.TextStyle(letter_spacing=1.8)
                            )
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=8),
                    controls["department_dropdown"],
                    controls["responsible_dropdown"],
                    controls["requester_dropdown"],
                    ft.Container(height=10),
                    ft.Divider(height=1, color=AppSettings.COLOR_BORDER),
                ],
                width=350,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            
            # Divisor Vertical
            ft.VerticalDivider(width=1, color=AppSettings.COLOR_BORDER),
            
            # Columna Derecha (Servicio + Intolerancias + Comentarios)
            ft.Column(
                controls=[
                    # Cuadrante 2: Servicio
                    ft.Row(
                        controls=[
                            ft.Text(
                                "SERVICIO", 
                                size=14, 
                                weight=ft.FontWeight.W_700, 
                                color="#64748B", 
                                style=ft.TextStyle(letter_spacing=1.8)
                            )
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=8),
                    ft.Row(
                        controls=[controls["pax_field"], controls["event_dropdown"]], 
                        spacing=12,
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    price_fields_notice,
                    ft.Container(height=10),
                    ft.Divider(height=1, color=AppSettings.COLOR_BORDER),
                    ft.Container(height=10),
                    # Cuadrante 4: Extras, Intolerancias y Comentarios
                    ft.Row(
                        controls=[
                            ft.Text(
                                "EXTRAS E INTOLERANCIAS", 
                                size=14, 
                                weight=ft.FontWeight.W_700, 
                                color="#64748B", 
                                style=ft.TextStyle(letter_spacing=1.8)
                            )
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=8),
                    controls["extras_container"],
                    controls["toggle_intolerances_button"],
                    controls["intolerances_grid"],
                    controls["comments_field"],
                    ft.Container(height=10),
                    ft.Divider(height=1, color=AppSettings.COLOR_BORDER),
                ],
                width=350,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                scroll=ft.ScrollMode.AUTO,
                height=350,
            )
        ],
        spacing=8,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )

    content = ft.Container(
        width=740,
        content=ft.Column(
            controls=[
                body_row,
                ft.Container(height=8),
                ft.Container(content=controls["message_text"], height=34, alignment=ft.Alignment(-1, 0)),
            ],
            spacing=6,
            tight=True,
        )
    )

    dialog = ft.AlertDialog(
        modal=True,
        title=edit_title,
        content=content,
        shape=ft.RoundedRectangleBorder(radius=16),
        actions_padding=16,
        open=True,
    )

    def on_volver_to_edit(e):
        dialog.title = edit_title
        dialog.content = content
        dialog.actions = original_actions
        dialog.update()

    def show_edit_confirmation(e):
        pax_val = controls["pax_field"].value
        if not pax_val or not pax_val.strip():
            controls["message_text"].value = "Por favor, introduce el número de pax."
            controls["message_text"].update()
            return
            
        event_val = controls["event_dropdown"].value
        event_name = "Sin servicio"
        if event_val:
            for opt in controls["event_dropdown"].options:
                if opt.key == str(event_val):
                    event_name = opt.text.split(" ---->")[0]
                    break
        
        space_name = "Espacio"
        space_val = controls["space_dropdown"].value
        if space_val:
            for opt in controls["space_dropdown"].options:
                if opt.key == str(space_val):
                    space_name = opt.text
                    break
        
        start_val = controls["start_dropdown"].value
        end_val = controls["end_dropdown"].value
        
        dialog.title = ft.Container(
            content=ft.Text("Confirmar Edición", size=18, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN, text_align=ft.TextAlign.CENTER),
            alignment=ft.Alignment(0, 0)
        )
        dialog.content = ft.Container(
            padding=10,
            content=ft.Column([
                ft.Text(f"{space_name}", weight=ft.FontWeight.W_600, size=15, text_align=ft.TextAlign.CENTER),
                ft.Text(f"{event_name}", size=14, text_align=ft.TextAlign.CENTER),
                ft.Text(f"{pax_val} pax", size=14, text_align=ft.TextAlign.CENTER),
                ft.Text(f"{start_val} a {end_val} hs", size=14, text_align=ft.TextAlign.CENTER),
            ], spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        )
        dialog.actions = [
            ft.Row([
                ft.ElevatedButton(
                    content=ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=20), ft.Text("Guardar cambios")]),
                    bgcolor=AppSettings.COLOR_ESIC_BLUE,
                    color="white",
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=16),
                    on_click=lambda e: module.update_reservation(
                        day_date, reservation["id"], controls["space_dropdown"], controls["start_dropdown"],
                        controls["end_dropdown"], controls["pax_field"], controls["department_dropdown"],
                        controls["responsible_dropdown"], controls["requester_dropdown"], controls["event_dropdown"],
                        controls["intolerance_fields"], controls["extra_fields"], controls["comments_field"],
                        controls["message_text"]
                    )
                ),
                ft.OutlinedButton(
                    content=ft.Text("Volver"),
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=16, side=ft.BorderSide(1, "#CBD5E1")),
                    on_click=on_volver_to_edit
                ),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        ]
        dialog.update()

    def show_cancel_confirmation(e):
        dialog.title = ft.Container(
            content=ft.Text("Eliminar Reserva", size=18, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN, text_align=ft.TextAlign.CENTER),
            alignment=ft.Alignment(0, 0)
        )
        dialog.content = ft.Container(
            padding=20,
            content=ft.Text("Estás a punto de cancelar esta reserva.\nEsta acción liberará el espacio y no se puede deshacer.\n¿Estás seguro?", text_align=ft.TextAlign.CENTER, size=14)
        )
        dialog.actions = [
            ft.Row([
                ft.ElevatedButton(
                    content=ft.Row([ft.Icon(ft.Icons.DELETE_FOREVER, size=20), ft.Text("Sí, eliminar")]),
                    bgcolor=AppSettings.COLOR_DANGER,
                    color="white",
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=16),
                    on_click=lambda e: module.cancel_reservation(
                        day_date, reservation["id"], controls["message_text"], {"armed": True}
                    )
                ),
                ft.OutlinedButton(
                    content=ft.Text("Volver"),
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=16, side=ft.BorderSide(1, "#CBD5E1")),
                    on_click=on_volver_to_edit
                ),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        ]
        dialog.update()

    original_actions = [
        ft.Row(
            controls=[
                ft.OutlinedButton(
                    content=ft.Text("Cerrar"),
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=14, side=ft.BorderSide(1, "#CBD5E1")),
                    on_click=lambda e: module.close_dialog(),
                ),
                ft.Row([
                    ft.ElevatedButton(
                        content=ft.Row([ft.Icon(ft.Icons.DELETE_OUTLINE, size=20), ft.Text("Cancelar reserva")]),
                        bgcolor=AppSettings.COLOR_DANGER,
                        color="white",
                        disabled=fuera_de_ventana,
                        tooltip=(
                            "No se puede cancelar una reserva fuera de plazo"
                            if fuera_de_ventana else None
                        ),
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=14),
                        on_click=show_cancel_confirmation,
                    ),
                    ft.ElevatedButton(
                        content=ft.Row([ft.Icon(ft.Icons.CLOUD_DONE_OUTLINED, size=20), ft.Text("Editar reserva")]),
                        bgcolor=AppSettings.COLOR_ESIC_BLUE,
                        color="white",
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=14),
                        on_click=show_edit_confirmation,
                    ),
                ], spacing=10)
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
        )
    ]
    
    dialog.actions = original_actions
    return dialog
