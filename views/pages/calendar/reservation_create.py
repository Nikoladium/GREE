import flet as ft
from config.settings import AppSettings
from services import reservation_rules
from utils.row_utils import as_dict
from views.pages.calendar.extras_controls import create_extras_container, populate_extras_container
from views.pages.calendar.ui_helpers import create_border, format_minutes, time_options, create_icon_button
from views.pages.calendar.reservation_controls import create_reservation_controls

def render_reservation_form(module, day_date, space, start_minutes):
    fuera_de_ventana = reservation_rules.is_outside_time_window(day_date)
    departments = module.get_departments()
    responsibles = module.get_responsibles()
    requesters = module.get_requesters()
    event_types = module.get_event_types()
    intolerances = module.get_intolerances()
    end_default_minutes = min(start_minutes + 30, reservation_rules.CLOSING_MINUTES)
    initial_department = departments[0]["codigo"] if departments else None
    initial_event = str(event_types[0]["id"]) if event_types else None

    controls = create_reservation_controls(
        module,
        departments,
        responsibles,
        requesters,
        event_types,
        intolerances,
        start_value=format_minutes(start_minutes),
        end_value=format_minutes(end_default_minutes),
        pax_value="",
        department_value=initial_department,
        event_value=initial_event,
        comments_value="",
    )

    header = ft.Row(
        controls=[
            ft.Container(width=40),  # Spacer to balance the close button on the right
            ft.Column(
                controls=[
                    ft.Text(
                        "Nueva Reserva",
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
                                    ft.Icon(ft.Icons.PLACE_OUTLINED, size=16, color="#64748B"),
                                    ft.Text(f"Ubicación: {space['nombre']}", size=14, color="#64748B", weight=ft.FontWeight.W_500),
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
                expand=True,
                spacing=10,
            ),
            module.create_close_button(lambda e: module.open_day(day_date), "Cerrar y volver al dia"),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # Ajustar campos para que no queden estirados ni ocupen el 100% de la pantalla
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

    message_area = ft.Container(
        content=controls["message_text"],
        height=34,
        alignment=ft.Alignment(-1, 0),
    )

    def show_save_confirmation(e):
        # Validación básica de pax
        pax_val = controls["pax_field"].value
        if not pax_val or not pax_val.strip():
            controls["message_text"].value = "Por favor, introduce el número de pax."
            controls["message_text"].update()
            return
            
        # Extraer nombre del evento limpio
        event_val = controls["event_dropdown"].value
        event_name = "Sin servicio"
        if event_val:
            for opt in controls["event_dropdown"].options:
                if opt.key == str(event_val):
                    event_name = opt.text.split(" ---->")[0]
                    break
                    
        start_val = controls["start_dropdown"].value
        end_val = controls["end_dropdown"].value
        
        def on_confirm(e):
            module.close_dialog()
            module.save_reservation(
                day_date,
                space["id"],
                controls["start_dropdown"],
                controls["end_dropdown"],
                controls["pax_field"],
                controls["department_dropdown"],
                controls["responsible_dropdown"],
                controls["requester_dropdown"],
                controls["event_dropdown"],
                controls["intolerance_fields"],
                controls["extra_fields"],
                controls["comments_field"],
                controls["message_text"],
            )
            
        def on_cancel(e):
            module.close_dialog()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Container(
                content=ft.Text("Confirmar Reserva", size=18, weight=ft.FontWeight.BOLD, color=AppSettings.COLOR_TEXT_MAIN, text_align=ft.TextAlign.CENTER),
                alignment=ft.Alignment(0, 0)
            ),
            shape=ft.RoundedRectangleBorder(radius=16),
            content=ft.Container(
                padding=10,
                content=ft.Column([
                    ft.Text(f"{space['nombre']}", weight=ft.FontWeight.W_600, size=15, text_align=ft.TextAlign.CENTER),
                    ft.Text(f"{event_name}", size=14, text_align=ft.TextAlign.CENTER),
                    ft.Text(f"{pax_val} pax", size=14, text_align=ft.TextAlign.CENTER),
                    ft.Text(f"{start_val} a {end_val} hs", size=14, text_align=ft.TextAlign.CENTER),
                ], spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
            ),
            actions=[
                ft.Row(
                    controls=[
                        ft.ElevatedButton(
                            content=ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=20), ft.Text("Confirmar")]),
                            bgcolor=AppSettings.COLOR_ESIC_BLUE,
                            color="white",
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=8),
                                padding=16,
                            ),
                            on_click=on_confirm,
                        ),
                        ft.OutlinedButton(
                            content=ft.Text("Volver"),
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=8),
                                padding=16,
                                side=ft.BorderSide(1, "#CBD5E1"),
                            ),
                            on_click=on_cancel,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            ],
            actions_padding=16,
        )
        module.container.page.show_dialog(dialog)

    actions = ft.Row(
        controls=[
            ft.OutlinedButton(
                content=ft.Text("Cancelar"),
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=8),
                    padding=16,
                    side=ft.BorderSide(1, "#CBD5E1"),
                ),
                on_click=lambda e: module.open_day(day_date),
            ),
            ft.ElevatedButton(
                content=ft.Row([ft.Icon(ft.Icons.CLOUD_DONE_OUTLINED, size=20), ft.Text("Guardar")]),
                bgcolor=AppSettings.COLOR_ESIC_BLUE,
                color="white",
                disabled=fuera_de_ventana,
                tooltip=(
                    "No se puede crear una reserva fuera de plazo"
                    if fuera_de_ventana else None
                ),
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=8),
                    padding=16,
                ),
                on_click=show_save_confirmation,
            ),
        ],
        spacing=12,
        alignment=ft.MainAxisAlignment.END,
    )

    body_row = ft.Row(
        controls=[
            # Columna Izquierda (Horario + Organiza)
            ft.Column(
                controls=[
                    # Cuadrante 1: Horario
                    ft.Row(
                        controls=[
                            ft.Text(
                                "HORARIO", 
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

    return ft.Column(
        controls=[
            header,
            ft.Container(height=12),
            body_row,
            ft.Container(height=8),
            message_area,
            actions,
        ],
        spacing=6,
    )
