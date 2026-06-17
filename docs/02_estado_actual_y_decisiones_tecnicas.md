# Estado Actual y Decisiones Tecnicas del Proyecto

**Fecha:** Mayo 2026  
**Proyecto:** Gestion de Reservas ESIC & Sodexo  
**Objetivo del documento:** dejar constancia de lo construido hasta ahora, por que se ha organizado asi y que reglas de negocio ya protege la aplicacion.

## 1. Resumen del estado actual

La aplicacion ya cuenta con una base funcional para gestionar reservas desde un calendario mensual. El usuario puede abrir un dia, ver los espacios disponibles, seleccionar una franja horaria, crear una reserva y guardar informacion asociada como departamento, responsable, servicio, pax, comentarios e intolerancias o necesidades dieteticas.

**En palabras simples: la app ya no es solo una pantalla bonita. Ya empieza a comportarse como una herramienta real de trabajo para registrar y controlar reservas.**

## 2. Arquitectura general

El proyecto esta dividido en capas:

- `views/`: interfaz grafica construida con Flet.
- `services/`: reglas de negocio y coordinacion de operaciones.
- `models/`: base de datos, esquema SQLite y consultas.
- `config/`: configuracion global de colores, ventana y constantes visuales.
- `docs/`: documentacion tecnica y funcional del proyecto.

**Dicho de forma sencilla: cada carpeta tiene un trabajo concreto. La pantalla no decide reglas importantes, la base de datos no pinta botones, y las validaciones viven en un sitio reutilizable.**

## 3. Modularizacion del calendario

La pagina de calendario empezo como un unico archivo grande. Se modularizo en una carpeta especifica:

- `views/pages/calendar/calendar_module.py`: coordinador principal del calendario.
- `views/pages/calendar/month_view.py`: vista mensual.
- `views/pages/calendar/day_view.py`: vista diaria por espacios.
- `views/pages/calendar/reservation_form.py`: formulario de nueva reserva.
- `views/pages/calendar/ui_helpers.py`: helpers visuales y formateo horario.
- `views/pages/calendar_page.py`: wrapper de compatibilidad para mantener el import original.

**En palabras simples: antes todo estaba en una sola habitacion. Ahora cada cosa tiene su cuarto: el mes, el dia, el formulario y las ayudas visuales. Esto hace que sea mas facil cambiar algo sin romper lo demas.**

## 4. Base de datos

La base de datos SQLite local contiene las siguientes tablas principales:

- `espacios`: define los espacios reservables y sus aforos.
- `tipos_eventos`: define los tipos de servicio/evento y su modalidad de aforo.
- `departamentos`: catalogo de departamentos.
- `responsables`: responsables asociados a departamentos.
- `reservas`: tabla principal de reservas.
- `facturacion`: estructura preparada para reportes financieros.
- `intolerancias`: catalogo de alergenos, intolerancias y necesidades dieteticas.
- `reserva_intolerancias`: relacion entre una reserva y las intolerancias/necesidades dieteticas indicadas.

**En palabras simples: la base de datos guarda las listas maestras y las reservas. Si manana hay que sacar informes, exportar Excel o calcular facturacion, los datos ya estan bastante bien separados.**

## 5. Espacios y aforos

La tabla `espacios` guarda dos limites de capacidad:

- `max_pax_menu`: aforo para servicio sentado.
- `max_pax_coctel`: aforo para servicio de pie.

Ejemplo: un mismo espacio puede admitir menos personas para una comida sentada que para un coffee o cocktail de pie.

**Dicho de forma sencilla: no es lo mismo sentar a 30 personas a comer que recibirlas de pie para un coffee. Por eso cada espacio tiene dos limites diferentes.**

## 6. Tipos de servicio y modalidad de aforo

La tabla `tipos_eventos` incorpora el campo `tipo_aforo`:

- `menu`: usa el aforo sentado del espacio.
- `coctel`: usa el aforo de pie del espacio.

Los eventos de categoria `Menu` quedan marcados como `menu`. Los demas quedan marcados como `coctel`.

**En palabras simples: cuando eliges un menu, la app sabe que debe mirar la capacidad para gente sentada. Cuando eliges coffee, aperitivo o cocktail, mira la capacidad de pie.**

## 7. Reglas de negocio de reservas

Las reglas principales viven en `services/reservation_rules.py`. Actualmente validan:

- Hora de inicio y fin.
- Que la reserva este entre `08:00` y `22:00`.
- Que la hora de fin sea posterior a la de inicio.
- Que el pax sea un numero positivo.
- Que departamento, responsable y servicio sean obligatorios.
- Que el pax no supere el aforo del espacio segun el tipo de servicio.
- Que no haya solapamientos con otra reserva del mismo espacio.
- Que se bloqueen 2 horas posteriores por reacondicionamiento.
- Que las cantidades de intolerancias no sean negativas ni superen individualmente el pax total.

**En palabras simples: aqui esta el "sentido comun" del negocio. La app impide reservar donde no cabe la gente, evita pisar reservas y respeta las dos horas de limpieza/preparacion posteriores.**

## 8. Servicio de reservas

Se creo `services/reservation_service.py` para coordinar el flujo completo de alta de reserva:

1. Busca el espacio.
2. Busca el tipo de evento.
3. Consulta reservas existentes del dia.
4. Ejecuta las reglas de validacion.
5. Si todo es correcto, inserta la reserva.
6. Inserta las intolerancias/necesidades dieteticas asociadas.

**En palabras simples: el servicio es el encargado de decir "puedo crear esta reserva o no". La pantalla solo le pide hacerlo y muestra el resultado.**

## 9. Repositorio de reservas

Se creo `models/reservation_repository.py` como capa de acceso a datos. Este archivo contiene las consultas a SQLite para:

- obtener resumen diario de reservas;
- obtener espacios;
- obtener reservas de un dia;
- obtener departamentos;
- obtener responsables;
- obtener tipos de evento;
- obtener intolerancias;
- insertar reservas e intolerancias asociadas.

**En palabras simples: si manana cambiamos SQLite por Turso o ajustamos consultas, el cambio queda concentrado en un sitio en vez de repartido por toda la interfaz.**

## 10. Vista mensual del calendario

La vista mensual muestra el mes actual al abrir la aplicacion. Tambien permite navegar entre meses con flechas.

El dia actual se destaca visualmente con:

- borde rojo;
- fondo suave;
- etiqueta `HOY`.

Los dias con reservas se colorean segun el resumen diario:

- 1 reserva: verde;
- 2 reservas: amarillo;
- 3 o mas reservas, o mas de 80 pax: rojo.

**En palabras simples: al abrir el calendario se ve donde estas parado hoy y se entiende rapido que dias estan libres, con actividad moderada o cargados.**

## 11. Vista diaria por espacios

Al pulsar un dia, se abre una vista diaria con los 6 espacios:

- Comedor 1.
- Comedor 2.
- Sala Multiusos.
- Cafeteria.
- Comedor de Linea.
- Otros.

Cada fila muestra una linea horaria desde las `08:00` hasta las `22:00`.

**En palabras simples: eliges un dia y ves, espacio por espacio, que huecos estan libres y cuales estan ocupados.**

## 12. Franjas de 30 minutos

La vista diaria representa cada hora dividida en dos mitades:

- mitad izquierda: `HH:00-HH:30`;
- mitad derecha: `HH:30-HH+1:00`.

Si una reserva empieza a la hora exacta, la celda de esa hora se pinta completa. Si empieza a la media hora, solo se pinta la mitad derecha de esa hora.

**En palabras simples: puedes reservar a las 9:00 o a las 9:30, y el calendario lo muestra de una forma visual facil de entender.**

## 13. Reacondicionamiento de espacios

Despues de cada evento se bloquean 2 horas adicionales en el mismo espacio. Estas dos horas tambien se pintan como ocupadas en la vista diaria.

**En palabras simples: si un evento acaba a las 11:00, la app no deja volver a usar ese espacio hasta las 13:00.**

## 14. Formulario de reserva

El formulario permite indicar:

- fecha;
- espacio;
- hora de inicio;
- hora de fin;
- pax;
- departamento;
- responsable;
- tipo de servicio;
- comentarios;
- intolerancias o necesidades dieteticas.

Los botones de guardar/cancelar y el mensaje de error quedan fijos debajo del formulario. La parte de campos puede hacer scroll si se despliegan secciones largas.

**En palabras simples: aunque se abra la parte de intolerancias, el boton de guardar y los errores siguen visibles y no se pierden fuera de la caja.**

## 15. Intolerancias, alergenos y necesidades dieteticas

Se creo un catalogo con los 14 alergenos/intolerancias de declaracion obligatoria en la Union Europea, mas dos necesidades dieteticas internas:

- Vegetariano.
- Musulman / halal.

La seccion aparece oculta por defecto y se despliega solo si el usuario pulsa el boton de intolerancias/alergenos.

Se destacan visualmente las opciones mas frecuentes:

- Cereales con gluten.
- Leche / lactosa.
- Vegetariano.
- Musulman / halal.

**En palabras simples: como normalmente no hay intolerancias, no ocupan espacio todo el tiempo. Pero cuando las hay, estan a mano y son faciles de marcar.**

## 16. Personas con varias intolerancias

El modelo actual registra cantidades por tipo de intolerancia/necesidad. Si una persona tiene dos intolerancias, puede aparecer en dos campos distintos.

Ejemplo:

- Gluten: 1.
- Leche/lactosa: 1.
- Comentario: "Misma persona: sin gluten y sin lactosa".

No se creo aun una tabla de comensales individuales porque, para el volumen previsto de uso, seria mas complejo de lo necesario en esta fase.

**En palabras simples: si pasa una situacion rara, se puede resolver con comentarios. Si en el futuro ocurre mucho, entonces se puede crear una gestion mas detallada por persona.**

## 17. Controles de navegacion

Las pantallas internas del calendario tienen:

- flecha de volver;
- boton `X` arriba a la derecha del panel.

Ambos ejecutan la accion de volver correspondiente.

**En palabras simples: puedes volver como en una app normal, con flecha o con X, segun tu costumbre.**

## 18. Estado de calidad actual

Se han ejecutado comprobaciones de sintaxis con `py_compile` en los modulos principales. Tambien se hicieron pruebas controladas insertando reservas ficticias y borrandolas despues para validar:

- guardado de reservas;
- rechazo por exceso de aforo;
- guardado de intolerancias;
- reservas en medias horas;
- limpieza de datos de prueba.

**En palabras simples: no solo se escribio codigo; se comprobo que las piezas importantes hacen lo que dicen hacer y que no quedaron datos falsos en la base.**

## 19. Recomendaciones para los siguientes pasos

Antes de aÃ±adir muchas pantallas nuevas, conviene abordar:

1. Detalle de reserva existente.
2. Edicion de reserva.
3. Cancelacion o borrado de reserva.
4. Gestion de responsables.
5. Exportacion basica a Excel.
6. Primeras pruebas automatizadas simples para reglas de negocio.

**En palabras simples: lo siguiente natural es poder ver, cambiar o cancelar lo que ya se reservo. Despues vendran informes y exportaciones.**

## 20. Criterio arquitectonico aplicado

No se ha buscado una arquitectura excesivamente compleja. Para una aplicacion con un volumen estimado bajo o medio de reservas, la organizacion actual busca equilibrio:

- suficiente separacion para mantener el codigo sano;
- sin sobredisenar con capas innecesarias;
- preparada para crecer hacia informes, edicion, facturacion y sincronizacion.

**En palabras simples: no estamos construyendo una plataforma gigante, pero tampoco una chapuza. La estructura actual es razonable para crecer sin que cada cambio rompa tres cosas distintas.**

## 21. Edicion y cancelacion de reservas existentes

Las celdas ocupadas de la vista diaria abren un editor de reserva. Desde ese editor se puede:

- consultar los datos principales de la reserva;
- modificar hora de inicio y fin;
- cambiar pax;
- cambiar espacio;
- cambiar departamento, responsable y servicio;
- modificar comentarios;
- modificar intolerancias o necesidades dieteticas;
- cancelar la reserva con confirmacion de segundo clic.

La edicion reutiliza la misma logica de negocio que el alta de reservas. Antes de guardar, se vuelve a validar aforo, horario, solapamientos, limpieza posterior e intolerancias. Al validar una reserva existente, la app ignora esa misma reserva para no detectarla como conflicto contra si misma.

**En palabras simples: si cambias una reserva, la app no la guarda a ciegas. Vuelve a comprobar que el nuevo cambio sigue siendo posible y no rompe las reglas.**

## 22. Color de ocupacion en la linea horaria

La ocupacion de espacios en la vista diaria usa `COLOR_OCCUPIED`, centralizado en `config/settings.py`. Actualmente apunta a `COLOR_ESIC_BLUE`, un azul institucional aproximado. La fuente publica de ESIC confirma que la identidad recupera el azul corporativo, pero no aporta un codigo HEX exacto en la noticia consultada.

**En palabras simples: usamos azul para las horas ocupadas y lo dejamos preparado para que, si manana conseguimos el manual de marca con el color exacto, solo haya que cambiar una linea.**

## 23. Preparacion para Turso

El modelo actual usa SQLite y evita construcciones especificas de otro motor de base de datos. Esto ayuda a una futura migracion a Turso, porque Turso es compatible con SQLite. La capa `models/reservation_repository.py` concentra las consultas, de modo que el cambio futuro deberia afectar principalmente a la conexion y al repositorio, no a las pantallas.

Puntos a vigilar antes de llevarlo a Turso:

- revisar estrategia de migraciones versionadas;
- decidir si las reservas borradas deben eliminarse fisicamente o marcarse como canceladas;
- agregar campos de auditoria como `created_at`, `updated_at` y, si hay usuarios, `created_by`;
- revisar el flujo de facturacion antes de usarlo en produccion;
- mover `DB_PATH` y credenciales a configuracion de entorno.

**En palabras simples: la base esta bien encaminada para crecer, pero antes de subirla a la nube conviene ordenar como se actualiza el esquema y como se guarda el historial de cambios.**

## 24. Catalogo de eventos gastronomicos

Se empezo la base de la seccion Eventos. La tabla `tipos_eventos` queda como tabla principal de ofertas gastronomicas, porque las reservas ya se relacionan con ella mediante `reservas.evento_id`.

Se agregaron campos para codigo, IVA, duracion, camarero extra, estado activo, orden visual y notas internas. Tambien se creo `evento_componentes` para guardar el detalle de comida, bebida, postres, servicios y notas de cada oferta.

**En palabras simples: no se duplico la informacion creando una tabla para cada categoria. Se dejo una estructura mas flexible: una oferta principal y una lista de cosas que incluye.**

Se agregaron tambien `evento_extras` y `reserva_evento_extras` para extras seleccionables, como los extras de `Coffee Break 4` y el camarero extra de aperitivos y cocktails.

**En palabras simples: los extras contratados aparte quedan guardados como datos, no como texto, y se pueden asociar a una reserva concreta.**

Se agregaron tambien `models/event_repository.py` y `services/event_service.py` para que la futura pantalla de eventos consulte estos datos sin mezclar SQL dentro de la interfaz.

**En palabras simples: la pantalla de eventos todavia no esta construida, pero ya tiene una base limpia de donde leer los datos cuando la hagamos.**

## 25. Departamentos, responsables y solicitantes

Se agrego una base mas completa para la seccion Departamentos. La app mantiene la tabla `responsables`, porque las reservas ya la usan, y agrega `personas` y `departamento_personas` para representar solicitantes autorizados sin mezclarlo con el futuro login.

**En palabras simples: quien usa la app no es lo mismo que quien pide un servicio. La secretaria usara la app, pero el solicitante queda guardado como dato de la reserva.**

La nueva pantalla `views/pages/departments_page.py` permite consultar departamentos, ver responsables, ver solicitantes autorizados, editar datos basicos del departamento y agregar o quitar solicitantes.

**En palabras simples: ya no hace falta tocar la base a mano para agregar un solicitante habitual de un departamento.**

El formulario de reservas ahora incluye el campo `Solicitante`. Al elegir departamento, la app filtra los responsables y solicitantes que pertenecen a ese departamento. La validacion de `services/reservation_rules.py` rechaza reservas cuyo responsable o solicitante no correspondan al departamento elegido.

**En palabras simples: evita errores como cargar una reserva de Marketing con un solicitante de otro departamento.**

