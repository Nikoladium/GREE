class AppSettings:
    # --- VENTANA ---
    APP_TITLE = "Gestión de Reservas de eventos Esic"
    WINDOW_WIDTH = 1280
    WINDOW_HEIGHT = 720
    WINDOW_MIN_WIDTH = 1024
    WINDOW_MIN_HEIGHT = 600

    # --- PALETA DE COLORES (Estilo SaaS + Corporativo) ---
    COLOR_BG = "#F4F7F6"          # Fondo general (Gris muy claro)
    COLOR_CONTENT = "#FFFFFF"     # Fondo del área principal de contenido
    COLOR_SURFACE_ALT = "#F8FAFC"
    COLOR_SURFACE_MUTED = "#F1F5F9"
    COLOR_BORDER = "#E2E8F0"
    COLOR_TEXT_SUBTLE = "#94A3B8"
    COLOR_SHADOW = "#1E293B22"
    COLOR_SIDEBAR = "#0A192F"     # Menú lateral (Azul muy oscuro)
    
    # Colores de Marca
    COLOR_PRIMARY = "#C8102E"     # Rojo ESIC (Botones principales de acción)
    COLOR_SECONDARY = "#00529B"   # Azul Sodexo (Elementos secundarios)
    COLOR_ESIC_BLUE = "#004B93"   # Azul institucional ESIC aproximado
    COLOR_TODAY = "#334155"       # Resaltado neutro para el dia actual
    
    # Textos
    COLOR_TEXT_MAIN = "#1E293B"   # Texto principal oscuro
    COLOR_TEXT_MUTED = "#64748B"  # Texto secundario (Gris)
    COLOR_TEXT_SIDEBAR = "#CBD5E1" # Texto del menú (Gris claro)
    
    # Estados (Semántica de reservas)
    COLOR_DANGER = "#EF4444"      # Rojo (Alertas)
    COLOR_WARNING = "#F59E0B"     # Naranja (2h de Limpieza obligatoria)
    COLOR_SUCCESS = "#10B981"     # Verde (Libre)
    COLOR_OCCUPIED = COLOR_ESIC_BLUE # Azul (Ocupado / Reacondicionamiento)

    # Vista Diaria (Grilla y Reservas)
    COLOR_GRID_LINE = "#E2E8F0"
    COLOR_HOVER_CELL = "#F3F4F6"
    COLOR_TIMELINE_EVENT_BG = "#FEF2F2"
    COLOR_TIMELINE_EVENT_BORDER = "#EF4444"
    COLOR_TIMELINE_CLEANUP_BG = "#FEFCE8"
    COLOR_TIMELINE_CLEANUP_BORDER = "#F59E0B"
    COLOR_TIMELINE_HOVER_BG = "#EFF6FF"
    COLOR_DAY_EMPTY = "#FFFFFF"
    COLOR_DAY_SUCCESS_BG = "#F0FDF4"
    COLOR_DAY_WARNING_BG = "#FEFCE8"
    COLOR_DAY_DANGER_BG = "#FEF2F2"

