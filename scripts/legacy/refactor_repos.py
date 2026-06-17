import re
import os

files_to_refactor = [
    'models/department_repository.py',
    'models/event_repository.py',
    'models/reservation_repository.py'
]

def refactor_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Cambiar importación
    content = re.sub(
        r'from models\.database import get_connection',
        'from models.database import with_db_session',
        content
    )

    # Añadir decorador y parámetro conn a las definiciones de funciones
    # Asume que todas las funciones principales exportadas necesitan conexión
    # Patrón: def func_name(args): -> @with_db_session\ndef func_name(conn, args):
    
    # Primero encontramos todas las definiciones
    def replace_def(match):
        func_name = match.group(1)
        args = match.group(2)
        if args.strip() == '':
            new_args = 'conn'
        else:
            new_args = f'conn, {args}'
        return f'@with_db_session\ndef {func_name}({new_args}):'
        
    content = re.sub(r'^def ([a-zA-Z0-9_]+)\((.*?)\):', replace_def, content, flags=re.MULTILINE)
    
    # Eliminar instanciación local
    content = re.sub(r'^[ \t]*conn = get_connection\(\)\n', '', content, flags=re.MULTILINE)
    
    # Eliminar commits y closes
    content = re.sub(r'^[ \t]*conn\.commit\(\)\n', '', content, flags=re.MULTILINE)
    content = re.sub(r'^[ \t]*conn\.close\(\)\n', '', content, flags=re.MULTILINE)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Refactorizado {filepath}")

for fp in files_to_refactor:
    if os.path.exists(fp):
        refactor_file(fp)
