# Manual de Usuario (no tÃ©cnico)

PropÃ³sito: explicar quÃ© hace la aplicaciÃ³n y cÃ³mo usarla, en lenguaje sencillo.

SecciÃ³n breve tÃ©cnica (solo para orientaciÃ³n)
- El programa gestiona reservas y usa una base de datos local (`reservas_local.db`).
- Las pantallas piden datos a controladores; los controladores piden datos a la base de datos.

ExplicaciÃ³n para cualquiera
- Â¿QuÃ© hace? Permite ver un calendario y crear, editar o cancelar reservas de espacios y servicios.
- Â¿CÃ³mo creo una reserva?
  1. Abre el calendario y selecciona el dÃ­a deseado.
  2. Elige espacio, hora de inicio y fin, nÃºmero de personas (pax) y servicio.
  3. Selecciona extras e intolerancias si aplica.
  4. Pulsa "Guardar reserva".
- Â¿CÃ³mo edito o cancelas?
  - Haz click en la reserva y selecciona "Editar" o "Cancelar reserva".
- Â¿QuÃ© pasa si hay un error? Si una regla de negocio falla (por ejemplo: solape de horarios o aforo insuficiente), el formulario mostrarÃ¡ un mensaje explicando la razÃ³n.

Preguntas frecuentes
- Â¿Puedo cambiar el catÃ¡logo de servicios? SÃ­, en `models/database.py` dentro de `eventos_catalogo`.
- Â¿CÃ³mo aÃ±ado un solicitante autorizado? En la pantalla Departamentos (AdministraciÃ³n), aÃ±ade un solicitante.

Contacto de soporte
- Dejar nombre y responsable del proyecto aquÃ­ (aÃ±adir cuando corresponda).

