import os
import sys
import shutil
import time
from datetime import datetime, timedelta

# Asegurarnos de que estamos en el root
os.chdir('c:\\GREE')
sys.path.insert(0, 'c:\\GREE')

from dotenv import load_dotenv
load_dotenv(override=True)

from models.database import init_db
from services.reservation_service import create_reservation, update_reservation, get_reservation_detail
from services.sync_service import push_local_snapshot_to_turso, pull_turso_to_local, sync_bidirectional
from services import department_service
from services import event_service
from services import reservation_service
from services import background_sync_service

# Deshabilitar background sync para evitar locks en SQLite local mock
background_sync_service.schedule_sync = lambda *args: None

from models.database import get_connection

def setup_fresh_db():
    if os.path.exists('reservas_local.db'):
        os.remove('reservas_local.db')
    init_db(verbose=False)

def get_base_data():
    conn = get_connection()
    space = conn.execute("SELECT id FROM espacios LIMIT 1").fetchone()
    conn.close()
    
    depts = department_service.list_departments()
    dept_code = depts[0]['codigo']
    dept_detail = department_service.get_department_detail(dept_code)
    resp_code = dept_detail['responsibles'][0]['codigo'] if dept_detail['responsibles'] else None
    req_id = dept_detail['requesters'][0]['persona_id'] if dept_detail['requesters'] else None
    
    events = event_service.list_events()
    event_id = events[0]['id']
    
    return space['id'], dept_code, resp_code, req_id, event_id

# ============================================================
# PROTECCIÓN: Este script BORRA la base local y ESCRIBE en
# Turso producción. Pedir confirmación antes de continuar.
# ============================================================
if __name__ != "__main__":
    raise RuntimeError("Este script no debe ser importado. Ejecútalo directamente.")

print("=" * 60)
print("  ADVERTENCIA: Este script realiza operaciones destructivas")
print("  - BORRA reservas_local.db")
print("  - ESCRIBE datos de prueba en Turso PRODUCCIÓN")
print(f"  - Turso URL: {os.getenv('TURSO_URL', '(no configurada)')}")
print("=" * 60)
respuesta = input("¿Continuar? (escribe SI para confirmar): ").strip()
if respuesta != "SI":
    print("Cancelado.")
    sys.exit(0)

print("--- INICIANDO SIMULACIÓN MULTI-PC ---")
print("Paso 1: Configurando PC1...")
os.environ['DEVICE_ID'] = 'pc1'
setup_fresh_db()
space_id, dept_code, resp_code, req_id, event_id = get_base_data()

print("Paso 2: Creando 15 reservas (Lunes a Viernes)...")
base_date = datetime(2026, 5, 25).date() # Un lunes
for day in range(5):
    current_date = base_date + timedelta(days=day)
    for hour in [10, 14, 18]:
        res = reservation_service.create_reservation(
            day_date=current_date,
            space_id=space_id,
            start_time=f"{hour:02d}:00",
            end_time=f"{hour+1:02d}:00",
            pax_value="5",
            department_code=dept_code,
            responsible_code=resp_code,
            requester_id=req_id,
            event_id=event_id,
            comments="Simulación L-V",
            intolerance_fields=[],
            extra_fields=[]
        )
        if not res["ok"]:
            print(f"Error L-V: {res['message']}")
            exit(1)

print("Paso 3: Creando 1 reserva (Sábado)...")
saturday = base_date + timedelta(days=5)
res_sat = reservation_service.create_reservation(
    day_date=saturday,
    space_id=space_id,
    start_time="12:00",
    end_time="14:00",
    pax_value="8",
    department_code=dept_code,
    responsible_code=resp_code,
    requester_id=req_id,
    event_id=event_id,
    comments="Reserva original sábado",
    intolerance_fields=[],
    extra_fields=[]
)
if not res_sat["ok"]:
    print(f"Error Sábado: {res_sat['message']}")
    exit(1)
reservation_id_to_edit = res_sat['reservation_id']
print(f"Reserva de Sábado creada con ID Local: {reservation_id_to_edit}")

print("Paso 4: Sincronizando PC1 a Turso (Push Inicial)...")
push_local_snapshot_to_turso(include_catalogs=True)
sync_bidirectional() # Asegura IDs remotos en PC1
print("PC1 sincronizado.")

print("Paso 5: Simulando PC2 (Nuevo entorno)...")
shutil.copy('reservas_local.db', 'reservas_pc1.db')
os.remove('reservas_local.db')

os.environ['DEVICE_ID'] = 'pc2'
init_db(verbose=False)
print("Paso 6: Sincronizando PC2 desde Turso (Pull Inicial)...")
pull_turso_to_local()
print("PC2 descargado. Validando datos...")

# Verificar si PC2 tiene la reserva
pc2_detail = reservation_service.get_reservation_detail(reservation_id_to_edit)
if not pc2_detail['ok']:
    print("ERROR: PC2 no pudo descargar la reserva de Turso!")
    exit(1)
print(f"PC2 tiene la reserva con Pax = {pc2_detail['reservation']['pax']}")

print("Paso 7: Editando reserva en PC2...")
reservation_service.update_reservation(
    reservation_id=reservation_id_to_edit,
    day_date=saturday,
    space_id=space_id,
    start_time="12:00",
    end_time="14:00",
    pax_value="4", # CAMBIO DE PAX
    department_code=dept_code,
    responsible_code=resp_code,
    requester_id=req_id,
    event_id=event_id,
    comments="Editado por PC2",
    intolerance_fields=[],
    extra_fields=[]
)
print("Paso 8: Sincronizando PC2 a Turso (Push Edición)...")
sync_bidirectional()
print("Edición subida a la nube.")

print("Paso 9: Volviendo a PC1...")
shutil.copy('reservas_local.db', 'reservas_pc2.db')
os.remove('reservas_local.db')
shutil.copy('reservas_pc1.db', 'reservas_local.db')
os.environ['DEVICE_ID'] = 'pc1'

print("Paso 10: PC1 Sincroniza desde Turso...")
sync_bidirectional()

pc1_detail = reservation_service.get_reservation_detail(reservation_id_to_edit)
final_pax = pc1_detail['reservation']['pax']
print(f"Resultado final en PC1: Pax = {final_pax}")

if int(final_pax) == 4:
    print("¡ÉXITO! La sincronización multi-PC funciona perfectamente.")
else:
    print("ERROR: Los datos no se sincronizaron correctamente en PC1.")

print("--- SIMULACIÓN FINALIZADA ---")
