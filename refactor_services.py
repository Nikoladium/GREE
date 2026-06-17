import re
import os

services = [
    'services/event_service.py',
    'services/department_service.py',
    'services/reservation_service.py'
]

def refactor_service(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Añadir importación si no existe
    if 'catch_db_errors' not in content:
        # Añadir justo después de los imports
        content = re.sub(
            r'^(import .*|from .* import .*)$',
            r'\1\nfrom services import catch_db_errors',
            content,
            count=1,
            flags=re.MULTILINE
        )

    # Decorar funciones públicas
    def replace_def(match):
        func_name = match.group(1)
        args = match.group(2)
        
        # Ignorar privadas
        if func_name.startswith('_'):
            return f'def {func_name}({args}):'
            
        # Determinar si devuelve lista o dict por el nombre
        if func_name.startswith('list_'):
            decorator = '@catch_db_errors(default_return=[])'
        else:
            decorator = '@catch_db_errors()'
            
        return f'{decorator}\ndef {func_name}({args}):'

    # Evitar decorar dos veces si ya se corrió
    if '@catch_db_errors' not in content:
        content = re.sub(r'^def ([a-zA-Z0-9_]+)\((.*?)\):', replace_def, content, flags=re.MULTILINE)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Refactorizado {filepath}")

for fp in services:
    if os.path.exists(fp):
        refactor_service(fp)
