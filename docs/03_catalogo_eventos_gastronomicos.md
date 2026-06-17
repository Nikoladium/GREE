# Catalogo de Eventos Gastronomicos

**Fecha:** Mayo 2026  
**Objetivo:** definir como se guarda y se consulta la informacion de Coffee, Aperitivo, Cocktail y Menu dentro de la aplicacion.

## 1. Decision principal

Se decidio no crear una tabla separada para cada categoria gastronomica. En lugar de eso, se usa `tipos_eventos` como tabla principal de ofertas y `evento_componentes` como tabla hija para el detalle de cada oferta.

**En palabras simples: todos los eventos viven en la misma lista principal, y lo que trae cada evento se guarda aparte como una lista de ingredientes, bebidas, servicios y notas.**

## 2. Por que no hay una tabla por categoria

Las categorias `Coffee`, `Aperitivo`, `Cocktail` y `Menu` comparten la mayoria de sus datos:

- codigo;
- nombre;
- categoria;
- precio;
- IVA incluido o no incluido;
- tipo de aforo;
- duracion estimada;
- componentes incluidos;
- notas internas;
- estado activo/inactivo.

Separarlas en tablas distintas obligaria a duplicar estructura y complicaria consultas comunes como mostrar todas las ofertas, usar una oferta en una reserva o calcular facturacion futura.

**En palabras simples: aunque visualmente sean categorias distintas, para la base de datos se parecen mucho. Si las separamos demasiado pronto, despues sera mas dificil usarlas juntas.**

## 3. Tabla principal: `tipos_eventos`

Esta tabla sigue siendo la tabla central porque las reservas ya apuntan a ella mediante `reservas.evento_id`.

Campos relevantes:

- `codigo`: codigo corto legible, por ejemplo `COF1`, `APE2`, `COC1`, `MEN3`.
- `nombre`: nombre visible de la oferta.
- `categoria`: `Coffee`, `Aperitivo`, `Cocktail`, `Menu` u `Otros`.
- `tipo_aforo`: `coctel` o `menu`, usado para validar capacidad del espacio.
- `precio_sin_iva`: precio base por pax.
- `iva_incluido`: indica si el precio ya incluye IVA.
- `duracion_minutos`: duracion estimada si se conoce.
- `requiere_camarero_extra`: indica si hay servicio de camarero cobrable aparte.
- `activo`: permite ocultar ofertas sin borrarlas.
- `orden`: controla el orden de presentacion.
- `notas_internas`: observaciones no pensadas como texto principal para el cliente.

**En palabras simples: esta tabla responde a la pregunta "que oferta es, cuanto cuesta y como se comporta dentro de una reserva".**

## 4. Tabla hija: `evento_componentes`

Esta tabla guarda todo lo que incluye cada oferta.

Campos relevantes:

- `evento_id`: relacion con `tipos_eventos`.
- `grupo`: tipo de componente, por ejemplo `comida`, `bebida`, `postre`, `servicio`, `nota`.
- `descripcion`: texto del componente.
- `orden`: posicion visual dentro del detalle.
- `es_nota_interna`: permite separar informacion operativa o manuscrita del contenido principal.

**En palabras simples: si una oferta trae cafe, leche, agua, bolleria y un extra de servicio, cada cosa se guarda como una linea independiente.**

## 4.1. Extras seleccionables

Los extras seleccionables no se guardan solo como texto. Se guardan en `evento_extras`, con su precio cuando esta definido y si aplican por pax o por unidad.

Actualmente `Coffee Break 4` tiene:

- Extra dulce: 1,00 EUR p/pax.
- Extra salado: 1,00 EUR p/pax.
- Extra tortilla: 2,00 EUR p/pax.

Los aperitivos y cocktails tienen:

- Camarero extra: precio a confirmar.

Cuando se eligen en una reserva, quedan registrados en `reserva_evento_extras` junto con el precio aplicado en ese momento.

**En palabras simples: si un extra se contrata aparte, la app lo guarda como dato real, no como una frase suelta. Asi luego se podra revisar o calcular bien el coste de la reserva.**

## 5. Datos iniciales cargados

Se cargaron las ofertas transcritas desde las fotocopias:

- Coffee: `COF1`, `COF2`, `COF3`, `COF4`.
- Aperitivo: `APE1`, `APE2`, `APE3`.
- Cocktail: `COC1`, `COC2`.
- Menu: `MENB`, `MEN1`, `MEN2`, `MEN3`.
- Otros: `PER`.

**En palabras simples: la app ya tiene cargado el catalogo real que vimos en las imagenes, sin crear opciones que no existen en la oferta actual.**

## 6. Tratamiento de anotaciones manuscritas

Las anotaciones hechas con boli no se mezclan con el texto principal de comida y bebida. Cuando aportan contexto operativo, se muestran en el bloque `Servicios y extras`.

**En palabras simples: lo escrito a mano no se mezcla con los platos, pero si sirve para operar el evento, aparece separado como informacion adicional.**

## 7. Relacion con reservas

El formulario de reservas puede seguir usando `tipos_eventos` porque la tabla mantiene los campos necesarios:

- `id`;
- `nombre`;
- `categoria`;
- `tipo_aforo`.

Ademas, ahora puede aprovechar campos nuevos como `precio_sin_iva`, `codigo`, `duracion_minutos` y `requiere_camarero_extra`.

**En palabras simples: no rompimos lo que ya funcionaba. Solo hicimos que la misma tabla tenga informacion mas completa para futuras pantallas.**

## 8. Capa de lectura

Se agregaron:

- `models/event_repository.py`: consultas directas a la base de datos.
- `services/event_service.py`: preparacion de datos para la futura pantalla de eventos.

**En palabras simples: cuando construyamos la pantalla, no tendra que saber SQL ni reglas internas. Pedira "dame las ofertas" y recibira datos ya preparados.**

## 9. Siguiente paso recomendado

El siguiente paso natural es crear la pantalla `views/pages/events/` con:

- filtros por categoria;
- listado compacto de ofertas;
- panel de detalle;
- bloque `Servicios y extras` para condiciones, duracion, camareros o notas adicionales;
- precio y condiciones visibles;
- boton futuro para usar la oferta en una reserva.

**En palabras simples: ya tenemos los datos guardados. Ahora toca construir una pantalla comoda para leerlos y usarlos.**

