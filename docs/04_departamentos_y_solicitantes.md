# Departamentos y Solicitantes

## 1. Objetivo

La seccion `Departamentos` sirve para consultar y mantener la informacion operativa de cada departamento: codigo, descripcion, responsables y personas autorizadas para solicitar servicios.

**En palabras simples: aqui se guarda quien puede pedir un evento para cada departamento.**

## 2. Decision principal

Por ahora no se crea un sistema de login. La aplicacion la usara una persona gestora, pero eso no debe mezclarse con los solicitantes de cada departamento.

**En palabras simples: la secretaria es quien usa el programa; el solicitante es quien pide el servicio. Son cosas diferentes.**

## 3. Tablas usadas

### `departamentos`

Guarda el codigo y la descripcion de cada departamento.

Campos principales:

- `codigo`: identificador del departamento, por ejemplo `3206`.
- `nombre`: texto visible en la app.
- `descripcion`: descripcion operativa.
- `comentarios`: notas internas.
- `activo`: permite ocultar un departamento sin borrar historial.
- `orden`: orden visual.

**En palabras simples: es la lista oficial de departamentos que se muestra en la app.**

### `responsables`

Guarda las personas responsables asociadas a cada departamento. Esta tabla se mantiene porque las reservas ya guardan `responsable_codigo`.

**En palabras simples: no se rompe lo que ya existia; se mejora alrededor.**

### `personas`

Guarda nombres de personas que pueden tener roles operativos, especialmente solicitantes.

**En palabras simples: una persona se guarda una vez y luego puede asociarse a uno o varios departamentos.**

### `departamento_personas`

Relaciona una persona con un departamento y un rol. Actualmente se usa sobre todo para el rol `solicitante`.

**En palabras simples: aqui se guarda que una persona puede pedir servicios para un departamento concreto.**

### `reservas.solicitante_id`

La tabla `reservas` incorpora el campo `solicitante_id`, que apunta a `personas.id`.

**En palabras simples: cada reserva puede guardar quien pidio realmente el evento.**

## 4. Archivos importantes

| Parte | Archivo |
|---|---|
| Crear tablas y datos base | `models/database.py` |
| Consultas SQL de departamentos | `models/department_repository.py` |
| Reglas simples de departamento | `services/department_service.py` |
| Pantalla visual | `views/pages/departments_page.py` |
| Enlace desde menu | `views/main_layout.py` |
| Campo solicitante en reservas | `views/pages/calendar/reservation_form.py` |
| Validacion de reserva | `services/reservation_rules.py` |

**En palabras simples: si quieres cambiar datos, mira `database.py`; si quieres cambiar la pantalla, mira `departments_page.py`; si quieres cambiar la validacion, mira `reservation_rules.py`.**

## 5. Datos iniciales

Los departamentos se cargan desde `data/seeds/departamentos_responsables_personas.json`.

Cada elemento incluye:

- codigo del departamento;
- descripcion;
- responsables impresos en la hoja;

Los solicitantes se agregan manualmente desde la pantalla `Departamentos`.

**En palabras simples: lo impreso en la hoja entra como dato base; los solicitantes se cargan cuando se conocen los nombres reales.**

## 6. Comportamiento en reservas

Cuando se abre el formulario de reserva:

1. Se elige un departamento.
2. La app filtra responsables de ese departamento.
3. La app filtra solicitantes autorizados de ese departamento.
4. Al guardar, se valida que ambos pertenezcan al departamento.

**En palabras simples: el formulario se adapta al departamento elegido y evita combinaciones incorrectas.**

## 7. Futuro login

Cuando se agregue login, deberia crearse una tabla separada, por ejemplo `usuarios_app`. Esa tabla representaria a la persona que entra al programa, no a los solicitantes de departamentos.

**En palabras simples: el login sera para controlar quien usa la aplicacion; no reemplaza la lista de solicitantes.**

