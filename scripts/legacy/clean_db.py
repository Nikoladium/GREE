import os

with open('models/database.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if "# --- CARGA DE DATOS INICIALES (SEED) ---" in line:
        break
    new_lines.append(line)

new_lines.append("    conn.commit()\n")
new_lines.append("    conn.close()\n")
new_lines.append("    print('Base de datos inicializada con éxito y esquema creado.')\n")
new_lines.append("\n")

with open('models/database.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)
print("database.py limpiado")
