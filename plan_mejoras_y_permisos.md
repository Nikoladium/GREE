# 📋 Plan de Mejoras, Control de Permisos y Auditoría para GREE

Este documento detalla el plan de desarrollo y refactorización para la gestión de accesos, restricciones departamentales, políticas de tiempo, respaldos por correo electrónico y mejoras de usabilidad en la aplicación.

---

## 🔑 1. Sistema de Logins y Permisos de Acceso

Implementaremos un control de acceso basado en roles (**RBAC**) para segmentar las capacidades dentro de la aplicación.

### 👥 Grupos de Usuarios Principales
*   **🧑‍💻 Administrador (`admin`):**
    *   Acceso total y sin restricciones a todas las funciones del sistema.
    *   Capacidad para editar, eliminar y crear reservas de cualquier departamento.
    *   Gestión de usuarios y configuración de reglas de negocio (límites de tiempo, credenciales de correo).
    *   Acceso a logs de auditoría completos.
*   **👤 Usuario (`usuario`):**
    *   Acceso limitado.
    *   Operaciones restringidas según su departamento y las restricciones de tiempo vigentes.

---

## 🏢 2. Restricciones y Bloqueos por Departamento

Para garantizar la integridad de los datos de cada reserva, el sistema aplicará un bloqueo estricto basado en el departamento de origen.

```mermaid
graph TD
    A[Usuario Intenta Editar Evento] --> B{¿Es Administrador?}
    B -- Sí --> C[Permitir Edición Completa]
    B -- No --> D{¿Pertenece al Depto. de la Reserva?}
    D -- Sí --> E[Evaluar Restricciones de Tiempo]
    D -- No --> F[Acceso Denegado / Modo Lectura]
```

### 🔒 Reglas de Control Departamental
*   **Propietario del Evento:** Solo el usuario titular de la PC/login que corresponda al departamento asignado a la reserva tiene autorización para modificar los datos clave:
    *   `Pax` (Cantidad de personas)
    *   `Hora` de inicio/término
    *   `Tipo de Servicio`
    *   `Ubicación` / `Salas`
*   **Usuarios Ajenos:** Si un usuario que no pertenece al departamento de la reserva intenta acceder a ella:
    *   Los campos se mostrarán en **Modo Lectura** (deshabilitados para edición).
    *   Se ocultarán o deshabilitarán los botones de guardar/eliminar.

---

## ⏳ 3. Restricciones de Tiempo para Modificaciones

Estableceremos reglas de negocio temporales para evitar cambios de último minuto que afecten la logística y preparación de los servicios.

### 🕒 Matriz de Reglas de Tiempo (Propuesta)

| Campo a Modificar | Límite de Tiempo Mínimo | Justificación / Impacto |
| :--- | :--- | :--- |
| **📍 Cambio de Lugar/Sala** | `X` horas / días antes | Requiere preparación física de montaje e infraestructura. |
| **👥 Cambio de Pax** | `Y` horas antes | Afecta directamente las compras y preparación culinaria del evento. |
| **🍽️ Tipo de Servicio** | `Z` horas antes | Modifica los menús, personal necesario e insumos. |

> [!NOTE]
> *Estas reglas serán parametrizables desde la sección de configuración del Administrador para poder ajustarse dinámicamente si las necesidades del negocio cambian.*

---

## ✉️ 4. Copia de Respaldo por Correo Electrónico (Backup de Auditoría)

Para asegurar un registro histórico inalterable de cada movimiento en la base de datos, implementaremos un sistema automático de notificaciones.

*   **⚡ Eventos Disparadores:**
    *   Creación de un nuevo evento/reserva.
    *   Modificación de cualquier campo en una reserva existente.
*   **📧 Mecanismo de Envío:**
    *   La aplicación se conectará a un servidor SMTP configurado (ej: Gmail corporativo o similar).
    *   Cada acción enviará un email automatizado a una dirección de respaldo dedicada (`backup-reservas@gree...`).
*   **📄 Contenido del Email:**
    *   **Asunto claro:** `[GREE RESERVAS] [CREACIÓN/MODIFICACIÓN] ID Evento #123 - Depto: [Nombre]`
    *   **Cuerpo del mensaje:** Detalle del evento en formato limpio, indicando:
        *   Usuario que realizó la acción.
        *   Fecha y hora de la modificación.
        *   **Historial de cambios (Diff):** Valor anterior ➡️ Valor nuevo (ej. *Pax: 50 ➡️ 65*).

---

## 🔢 5. Selector de Pax Dinámico (Dropdown)

Para mejorar la usabilidad, evitar errores tipográficos (como letras o valores negativos) y acelerar el proceso de registro:

*   **🔧 Cambio de Control:** Reemplazar el cuadro de texto libre por un control desplegable (`QComboBox` o equivalente según la interfaz).
*   **📊 Rango:** Lista ordenada que abarca desde **1** hasta **200** pasajeros.
*   **⚡ Optimización:** Permitir búsqueda rápida al teclear el número para no tener que hacer scroll a través de los 200 valores manualmente.
