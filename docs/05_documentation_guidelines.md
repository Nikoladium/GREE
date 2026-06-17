# Pautas de DocumentaciÃ³n

PropÃ³sito: definir la estructura y reglas para mantener la documentaciÃ³n consistente y legible.

1. Estructura por archivo
   - Cada tema importante debe tener dos secciones claramente diferenciadas dentro del mismo archivo:
     - **SecciÃ³n tÃ©cnica**: explicaciones para desarrolladores (APIs internas, rutas de archivo, referencias de funciones, ejemplos de cÃ³digo). Esta secciÃ³n aparece primero.
     - **SecciÃ³n no tÃ©cnica**: explicaciÃ³n en lenguaje sencillo para cualquier persona (quÃ© hace, cuÃ¡ndo tocarlo, precauciones). Esta secciÃ³n aparece despuÃ©s.

2. Reglas de estilo
   - TÃ­tulos y subtÃ­tulos claros y cortos.
   - Referencias a archivos del repositorio usando rutas relativas (por ejemplo: `views/pages/calendar/reservation_form.py`).
   - Evitar repetir informaciÃ³n; enlazar a otros archivos cuando proceda.
   - Cambios tÃ©cnicos grandes deben acompaÃ±arse de un breve resumen en la parte no tÃ©cnica.

3. Mantenimiento
   - Cada vez que se haga un cambio de cÃ³digo relevante, incluir una lÃ­nea en el documento tÃ©cnico con fecha y autor del cambio.
   - Mantener la tabla de contenidos (`docs/README.md`) actualizada cuando se aÃ±adan documentos.

4. RevisiÃ³n
   - Antes de mergear cambios importantes, revisar la documentaciÃ³n afectada y actualizarla si es necesario.


---

Centro de referencia rÃ¡pida:
- GuÃ­a tÃ©cnica principal: `docs/10_technical_reference.md`
- Manual de usuario (no tÃ©cnico): `docs/11_user_manual.md`
- GuÃ­a general de mantenimiento: `docs/00_guia_general_de_mantenimiento.md`

