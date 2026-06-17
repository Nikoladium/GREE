from functools import wraps
import logging
from models.database import DatabaseError

def catch_db_errors(default_return=None):
    """
    Atrapa DatabaseError y previene crashes en la UI.
    Si default_return no es None (ej. []), devuelve eso.
    Si default_return es None, asume que se espera un dict y devuelve un status de error.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except DatabaseError as e:
                logging.error(f"Flet UI protegido del error SQL en {func.__name__}: {e}")
                if default_return is not None:
                    return default_return
                return {"ok": False, "message": "Error de conexión temporal con la base de datos."}
        return wrapper
    return decorator
