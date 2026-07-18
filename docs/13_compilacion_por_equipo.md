# Compilacion por equipo

Desde la raiz del proyecto, ejecutar:

```powershell
.\venv\Scripts\python.exe scripts\build_variants.py
```

El proceso genera:

- `dist\GREE_Administracion.exe`: rol interno `admin_secretaria`.
- `dist\GREE_Cafeteria.exe`: rol interno `admin_cafeteria`.

La identidad queda incorporada dentro de cada ejecutable. En los equipos de
destino no hay que seleccionar rol ni modificar archivos de configuracion.
