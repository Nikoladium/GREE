# Arquitectura y Carpetas

La aplicacion esta organizada por capas simples:

## `views/`

Pantallas y componentes Flet. Dibujan la interfaz, capturan eventos de usuario y delegan el trabajo a `services/`.

## `services/`

Servicios de aplicacion y reglas de negocio. Aqui viven validaciones, flujos de reserva, facturacion, exportacion y lectura coordinada para la UI.

## `models/`

Acceso a datos, repositorios SQLite, schema SQL, migraciones y seeding.

## `data/`

Catalogos JSON usados para cargar datos base.

## `utils/`

Funciones transversales: conversion de filas, exportacion de archivos, formateos compartidos.

## `scripts/`

Comandos de mantenimiento. Los scripts historicos estan en `scripts/legacy/` y no forman parte del flujo normal.

## Regla Principal

`views/` no debe importar repositorios directamente. La ruta normal es:

`views -> services -> models`
