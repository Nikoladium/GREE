import flet as ft
def main(page: ft.Page):
    dialog = ft.AlertDialog(title=ft.Text("Hola"))
    try:
        page.open(dialog)
        print("page.open(dialog) works")
    except Exception as e:
        print(f"page.open failed: {e}")
        try:
            page.dialog = dialog
            dialog.open = True
            page.update()
            print("page.dialog works")
        except Exception as e2:
            print(f"page.dialog failed: {e2}")
    
    # Auto close
    import time
    time.sleep(1)
    page.window.destroy()

ft.run(main)
