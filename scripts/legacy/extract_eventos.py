import json
import os

os.makedirs('data', exist_ok=True)

with open('models/database.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

start_idx = -1
end_idx = -1

for i, line in enumerate(lines):
    if "eventos_catalogo = [" in line:
        start_idx = i
    if start_idx != -1 and "def upsert_evento(evento):" in line:
        end_idx = i
        break

if start_idx != -1 and end_idx != -1:
    code_lines = lines[start_idx:end_idx]
    code = "".join(code_lines)
    # Dedent the code so it can be executed
    import textwrap
    code = textwrap.dedent(code)
    
    local_env = {}
    exec(code, {}, local_env)
    eventos_catalogo = local_env['eventos_catalogo']
    
    with open('data/eventos.json', 'w', encoding='utf-8') as f:
        json.dump(eventos_catalogo, f, ensure_ascii=False, indent=4)
    print("Eventos extraídos:", len(eventos_catalogo))
else:
    print("No se encontró eventos_catalogo")
