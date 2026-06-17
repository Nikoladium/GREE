# Guia General de Mantenimiento

**Proyecto:** Gestion de Reservas ESIC  
**Fecha:** Mayo 2026  
**Objetivo:** explicar como funciona la aplicacion, donde vive cada parte importante y que archivo tocar cuando haya que modificar datos, reglas o pantallas.

> Las referencias de linea son orientativas y corresponden al estado actual del proyecto. Si el codigo cambia, pueden moverse algunas lineas, pero los nombres de archivo y funcion seguiran siendo la referencia principal.

## 1. Vision General

La aplicacion esta construida con Flet y usa una base de datos SQLite local llamada `reservas_local.db`. Al abrir la app, se inicializa la base de datos, se carga la ventana principal y se muestra el calendario.

**En palabras simples: la app arranca, revisa que la base de datos tenga sus tablas y datos base, y despues muestra la interfaz para trabajar con reservas.**

Flujo principal:

- Entrada de la app: `main.py`, funcion `main`, linea 6.
- Inicializacion de base de datos al arrancar: `main.py`, linea 29.
- Ventana maximizada: `main.py`, linea 13.
- Layout general: `views/main_layout.py`, clase `MainLayout`, linea 7.
- Menu lateral: `views/components/sidebar.py`, funcion `create_sidebar`, linea 4.

## 2. Arquitectura Por Capas

El proyecto esta separado en capas:

- `views/`: pantallas, botones, textos y controles visuales.
- `services/`: reglas de negocio y coordinacion de acciones.
- `services/calendar_service.py`: lectura de datos de calendario para la UI, evitando que la vista importe repositorios SQL directamente.
- `models/`: base de datos y consultas SQL.
- `views/components/`: utilidades de UI compartidas para varios modulos (`create_border`, `format_price`, `format_extra`).
- `config/`: colores, tamanos y configuracion visual global.
- `docs/`: documentacion para mantener el proyecto.

**En palabras simples: la pantalla muestra cosas, el controlador decide si una accion se puede hacer, y el modelo guarda o lee datos.**

## 12. ConvenciÃ³n de documentaciÃ³n

- Todos los documentos nuevos siguen la regla "tÃ©cnico primero, no tÃ©cnico despuÃ©s". Ver `05_documentation_guidelines.md` para detalles.
- GuÃ­as creadas recientemente:
	- `10_technical_reference.md` â€” referencia tÃ©cnica central.
	- `11_user_manual.md` â€” manual de usuario no tÃ©cnico.

MantÃ©n estas dos secciones actualizadas al hacer cambios en cÃ³digo.

## 13. Desacoplamiento de Reglas y UI (DTOs)

- Las reglas de validaciÃ³n ahora aceptan DTOs simples (listas de dicts) en lugar de controles Flet.
- La vista construye estos DTOs en `calendar_module.save_reservation()` y `calendar_module.update_reservation()` antes de llamar al servicio.
- Esto permite testear reglas sin mocking de UI.
- Detalles completos: ver secciÃ³n 4 de `10_technical_reference.md`.
| Enlazar una nueva pantalla | `views/main_layout.py` | `handle_nav_change`, linea 32 |
| Cambiar vista mensual | `views/pages/calendar/month_view.py` | `render_month`, linea 10 |
| Cambiar vista diaria | `views/pages/calendar/day_view.py` | `render_day`, linea 70 |
| Cambiar formulario de reserva | `views/pages/calendar/reservation_form.py` | `render_reservation_form`, linea 123 |
| Cambiar editor de reserva | `views/pages/calendar/reservation_form.py` | `render_reservation_editor_dialog`, linea 315 |
| Cambiar pantalla Servicios | `views/pages/events_page.py` | `EventsModule`, linea 29 |
| Cambiar pantalla Departamentos | `views/pages/departments_page.py` | `DepartmentsModule` |
| Cambiar catalogo de servicios | `models/database.py` | `eventos_catalogo`, linea 290 |
| Cambiar datos base de departamentos | `models/database.py` | `departamentos_catalogo` |
| Cambiar reglas de reserva | `services/reservation_rules.py` | `validate_reservation`, linea 107 |
| Cambiar guardado de reservas | `services/reservation_service.py` | `create_reservation`, linea 5 |
| Cambiar consultas de reservas | `models/reservation_repository.py` | varias funciones desde linea 1 |
| Cambiar consultas de servicios | `models/event_repository.py` | varias funciones desde linea 1 |
| Cambiar consultas de departamentos | `models/department_repository.py` | varias funciones desde linea 1 |

**En palabras simples: antes de tocar codigo, busca en esta tabla que parte quieres cambiar y ve al archivo correspondiente.**

## 4. Base De Datos

La base de datos se define en `models/database.py`, funcion `init_db`, linea 15. Esta funcion crea tablas y carga datos base.

Tablas principales:

- `espacios`: espacios reservables y aforos. Se crea en `models/database.py`, linea 22.
- `tipos_eventos`: servicios principales como Coffee Break, Aperitivo, Cocktail y Menu. Se crea en linea 34.
- `departamentos`: codigos y descripciones de departamentos.
- `responsables`: personas responsables asociadas a departamentos.
- `personas`: base comun para solicitantes y roles futuros.
- `departamento_personas`: relaciona personas con departamentos y roles como `solicitante`.
- `reservas`: reservas creadas en calendario. Se crea en linea 83.
- `evento_componentes`: comida, bebida, servicios y notas de cada opcion. Se crea en linea 141.
- `evento_extras`: extras seleccionables, como extra dulce, extra salado, extra tortilla o camarero extra. Se crea en linea 155.
- `reserva_evento_extras`: extras elegidos en una reserva concreta. Se crea en linea 171.
- `intolerancias`: catalogo de alergenos y necesidades dieteticas.
- `reserva_intolerancias`: intolerancias asociadas a reservas.

**En palabras simples: una tabla guarda las opciones de servicio, otra guarda lo que incluye cada opcion, otra guarda departamentos y personas, y otra guarda las reservas reales.**

## 5. Servicios

La pantalla `Servicios` muestra el catalogo de Coffee, Aperitivo, Cocktail, Menu y Otros.

Archivos implicados:

- Pantalla: `views/pages/events_page.py`, clase `EventsModule`, linea 29.
- Entrada de la pantalla: `views/pages/events_page.py`, `create_events_page`, linea 297.
- Servicio de lectura: `services/event_service.py`, `list_events`, linea 8.
- Detalle de servicio: `services/event_service.py`, `get_event_detail`, linea 15.
- Consultas SQL: `models/event_repository.py`.
- Datos base: `models/database.py`, `eventos_catalogo`, linea 290.

**En palabras simples: la pantalla Servicios no tiene los datos escritos dentro. Los pide al controlador, el controlador los pide a la base de datos y la base los devuelve ordenados.**

### Como Cambiar El Nombre De Un Servicio

Ejemplo: cambiar `Coffee Break 4`.

1. Abrir `models/database.py`.
2. Buscar `eventos_catalogo`, linea 290.
3. Buscar el bloque con `"codigo": "COF4"`.
4. Cambiar el campo `"nombre"`.
5. Reiniciar la app o ejecutar `init_db()`.

**En palabras simples: el nombre que se ve en pantalla viene del catalogo de la base de datos, no de la pantalla.**

### Como Cambiar Lo Que Incluye Un Servicio

Dentro de cada servicio en `eventos_catalogo` hay una lista `componentes`.

Ejemplo de componente:

```python
("comida", "Mini bolleria dulce (1 unidad)", 60, 0)
```

Cada componente tiene:

- grupo: `comida`, `bebida`, `postre`, `servicio` o `nota`;
- descripcion;
- orden visual;
- si es nota interna.

**En palabras simples: para cambiar el texto que aparece en la descripcion de una opcion, hay que modificar su lista de componentes.**

### Como Cambiar Extras Con Precio

Los extras seleccionables estan en `evento_extras`. Actualmente `Coffee Break 4` tiene:

- `Extra dulce`: 1 EUR por pax.
- `Extra salado`: 1 EUR por pax.
- `Extra tortilla`: 2 EUR por pax.

Los aperitivos y cocktails tienen tambien:

- `Camarero extra`: precio a confirmar.

En codigo viven dentro del bloque de cada servicio, en `models/database.py`, dentro de la lista `extras`.

**En palabras simples: si algo se contrata aparte, no debe ir solo como texto. Debe estar como extra para que luego pueda guardarse en la reserva.**

## 6. Departamentos

La pantalla `Departamentos` muestra los codigos reales de departamento, sus responsables y los solicitantes autorizados para pedir servicios.

Archivos implicados:

- Pantalla: `views/pages/departments_page.py`, clase `DepartmentsModule`.
- Servicio de negocio: `services/department_service.py`.
- Consultas SQL: `models/department_repository.py`.
- Tablas base: `departamentos`, `responsables`, `personas` y `departamento_personas`.
- Datos iniciales: `models/database.py`, lista `departamentos_catalogo`.

**En palabras simples: los departamentos no estan escritos dentro de la pantalla. La pantalla los lee desde la base de datos y permite editar datos basicos y agregar solicitantes.**

### Responsables y solicitantes

El responsable del departamento y el solicitante son conceptos distintos:

- `responsables`: persona de referencia asociada al departamento.
- `solicitantes`: personas autorizadas para pedir un servicio en nombre del departamento.

**En palabras simples: el responsable es quien representa el departamento; el solicitante es quien pide concretamente el evento.**

En el formulario de reservas, al elegir un departamento, se filtran automaticamente:

- responsables de ese departamento;
- solicitantes autorizados de ese departamento.

**En palabras simples: si eliges Marketing, no deberian aparecer solicitantes de Direccion Campus.**

## 7. Reservas

El flujo de una reserva es:

1. El usuario abre un dia desde el calendario.
2. Elige espacio y hora.
3. Se abre el formulario.
4. El usuario elige servicio, pax, departamento, responsable, solicitante, intolerancias y extras si existen.
5. El servicio de reservas valida reglas.
6. Si todo es correcto, se guarda en la base de datos.

Archivos implicados:

- Vista de dia: `views/pages/calendar/day_view.py`, `render_day`, linea 70.
- Formulario nuevo: `views/pages/calendar/reservation_form.py`, `render_reservation_form`, linea 123.
- Editor de reserva: `views/pages/calendar/reservation_form.py`, `render_reservation_editor_dialog`, linea 315.
- Controles compartidos del formulario: `views/pages/calendar/reservation_form.py`, `create_reservation_controls`, linea 40.
- Coordinador del calendario: `views/pages/calendar/calendar_module.py`, `CalendarModule`, linea 12.
- Guardar reserva desde vista: `calendar_module.py`, `save_reservation`, linea 104.
- Editar reserva desde vista: `calendar_module.py`, `update_reservation`, linea 173.
- Cancelar reserva: `calendar_module.py`, `cancel_reservation`, linea 213.
- Servicio de negocio: `services/reservation_service.py`.
- Contexto de reserva compartido: `services/reservation_service.py`, `_prepare_reservation_context`, linea 10.
- Fuente unica de departamentos: `models/department_repository.py`, `fetch_departments`.
- Reglas: `services/reservation_rules.py`.
- SQL: `models/reservation_repository.py`.

**En palabras simples: la pantalla recoge datos, pero quien decide si la reserva es valida es la capa de reglas y servicio.**

## 8. Reglas De Negocio

Las reglas principales estan en `services/reservation_rules.py`.

Reglas actuales:

- horario permitido entre 08:00 y 22:00;
- hora de fin posterior a hora de inicio;
- pax mayor que cero;
- departamento, responsable, solicitante y servicio obligatorios;
- responsable y solicitante deben pertenecer al departamento elegido;
- aforo segun tipo de servicio;
- bloqueo de solapes;
- 2 horas de reacondicionamiento despues de cada evento;
- intolerancias no pueden superar individualmente el total de pax;
- extras seleccionados deben pertenecer al servicio elegido.

Referencias:

- Validacion general: `validate_reservation`, linea 107.
- Extras seleccionados: `parse_selected_extras`, linea 82.
- Conflictos de horario: `has_reservation_conflict`, linea 35.

**En palabras simples: si algo no se puede reservar, la razon vive aqui. No conviene esconder reglas dentro de la pantalla.**

## 9. Extras En Reservas

Los extras se muestran en el formulario solo si el servicio elegido los tiene.

Referencias:

- Cargar extras en formulario: `views/pages/calendar/reservation_form.py`, `populate_extras_container`, linea 24.
- Texto visible de extra: `format_extra_label`, linea 19.
- Obtener extras disponibles: `views/pages/calendar/calendar_module.py`, `get_event_extras`, linea 92.
- Consultar extras de servicio: `models/reservation_repository.py`, `fetch_event_extras`, linea 153.
- Guardar extras en reserva: `models/reservation_repository.py`, `insert_reservation`, linea 177.
- Editar extras en reserva: `models/reservation_repository.py`, `update_reservation`, linea 246.
- Leer extras de una reserva existente: `models/reservation_repository.py`, `fetch_reservation_extras`, linea 90.

**En palabras simples: si eliges Coffee Break 4, aparecen sus extras. Si eliges Aperitivo o Cocktail, aparece camarero extra. Si marcas uno, queda guardado con la reserva y con el precio o estado que tenia en ese momento.**

## 10. Calendario

La seccion Calendario permite ver meses, abrir dias, ver disponibilidad por espacio y crear o editar reservas.

Referencias:

- Vista mensual: `views/pages/calendar/month_view.py`, linea 10.
- Estilo del dia actual: `month_view.py`, lineas 69-75.
- Colores segun cantidad de reservas: `calendar_module.py`, `get_day_style`, linea 57.
- Vista diaria: `views/pages/calendar/day_view.py`, linea 70.
- Celdas horarias y ocupacion: `day_view.py`, `create_hour_cell`, linea 37.
- Color ocupado: `config/settings.py`, `COLOR_OCCUPIED`, linea 29.

**En palabras simples: el mes muestra resumen; el dia muestra disponibilidad real por espacio y media hora.**

## 11. Como Cambiar Cosas Frecuentes

| Quiero cambiar... | Archivo | Que tocar |
|---|---|---|
| Nombre del boton `Servicios` del menu | `views/components/sidebar.py` | linea 28 |
| Titulo de pantalla Servicios | `views/pages/events_page.py` | linea 272 |
| Categorias visibles | `models/database.py` | campo `categoria` en `eventos_catalogo` |
| Nombre/precio de una opcion | `models/database.py` | bloque de la opcion en `eventos_catalogo` |
| Comida o bebida incluida | `models/database.py` | lista `componentes` de la opcion |
| Extra con precio | `models/database.py` | lista `extras` de la opcion |
| Departamento real | `models/database.py` | lista `departamentos_catalogo` |
| Pantalla Departamentos | `views/pages/departments_page.py` | `DepartmentsModule` |
| Validacion de solicitante | `services/reservation_rules.py` | `validate_reservation` |
| Colores de la app | `config/settings.py` | constantes `COLOR_*` |
| Capacidad de un espacio | `models/database.py` | datos de `espacios_data` |
| Horario de reservas | `services/reservation_rules.py` | `OPENING_MINUTES` y `CLOSING_MINUTES` |
| Tiempo de reacondicionamiento | `services/reservation_rules.py` | `CLEANUP_MINUTES` |
| Mensajes de error de reservas | `services/reservation_rules.py` | retornos de `validate_reservation` |

**En palabras simples: para cambiar datos estables, normalmente vas a `database.py`. Para cambiar reglas, vas a `reservation_rules.py`. Para cambiar pantallas, vas a `views/`.**

## 12. Advertencias Importantes

`init_db()` no solo crea tablas: tambien actualiza datos base. Como se ejecuta al arrancar la app, los cambios manuales hechos directamente en SQLite pueden ser sobrescritos si afectan al catalogo sembrado en `eventos_catalogo`.

**En palabras simples: si cambias un servicio directamente en la base de datos, puede volver a cambiar cuando reinicies la app. Por ahora, la fuente principal del catalogo es `models/database.py`.**

Cuando el proyecto crezca, convendra separar los datos sembrados en migraciones o en una pantalla administrativa. Por ahora, para el tamano actual de la aplicacion, mantenerlo en `database.py` es aceptable y simple.

**En palabras simples: hoy esta bien para avanzar rapido y ordenado; mas adelante convendra una herramienta para editar servicios sin tocar codigo.**

## 13. Verificacion Rapida

Nota de cambio 2026-06-09: los filtros de facturacion deben tratarse como fechas de calendario puras (`YYYY-MM-DD`). Si una UI o API envia un ISO datetime con zona horaria, el servicio lo convierte a fecha local antes de filtrar para evitar que la casilla muestre el dia anterior.

Despues de cambios importantes, ejecutar:

```powershell
python -m py_compile main.py models\database.py models\reservation_repository.py models\event_repository.py models\department_repository.py services\event_service.py services\department_service.py services\reservation_service.py services\reservation_rules.py views\pages\events_page.py views\pages\departments_page.py views\pages\calendar\calendar_module.py views\pages\calendar\reservation_form.py views\components\sidebar.py
```

Para aplicar cambios del esquema o datos base:

```powershell
python -c "from models.database import init_db; init_db()"
```

**En palabras simples: el primer comando comprueba que el codigo Python no esta roto. El segundo actualiza la base local con las tablas y datos definidos.**

