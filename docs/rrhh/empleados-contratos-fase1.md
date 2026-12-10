# RRHH — Fase 1: empleados y contratos

## Objetivo
Separar la identidad personal del historial laboral sin cambiar la PK histórica `empleados.id` ni romper las FK de asistencia, nómina, solicitudes, evaluaciones, objetivos, pagos y departamentos.

## Modelo
- `empleados`: expediente e identidad personal; conserva CI, nombre, apellidos, contacto, código y `activo`.
- `rrhh_contratos`: condiciones laborales por periodo; FK `empleado_id -> empleados.id`.
- Puesto, departamento, supervisor, tipo de contrato, salario, jornada, horario y estado contractual pertenecen al contrato.
- Renovar crea otra fila de contrato para el mismo empleado.
- Vacaciones no es estado contractual; se deriva de solicitudes aprobadas.
- `activo` es indicador administrativo del expediente, no vigencia contractual.

## Alta integrada
Los botones Nuevo de Empleados y Contratos usan `EmpleadoContratoFormModal`.
- Persona nueva: un payload contiene `empleado` y `contrato`.
- Persona existente: se crea otro contrato sin duplicar empleado.
- `POST /api/v1/rrhh/empleados/alta-integrada` inserta ambas filas en una transacción.
- Si falla el contrato, se revierte también el empleado.
- Editar expediente no modifica condiciones laborales; estas se editan en Contratos.

## Integración con otros procesos
- Nómina resuelve salario, jornada y asistencia desde el contrato efectivo al cierre del periodo; los importes históricos ya guardados no se recalculan.
- Asistencia usa el contrato vigente en la fecha marcada.
- Solicitudes, evaluaciones, movimientos, pagos por resultados y conteos de puestos/departamentos resuelven departamento/supervisor/salario desde el contrato correspondiente.

## API añadida
- `GET /api/v1/rrhh/contratos`: historial, filtro por empleado y estado.
- `GET /api/v1/rrhh/contratos/{id}`: contrato.
- `POST /api/v1/rrhh/contratos/empleado/{empleado_id}`: nuevo contrato o renovación.
- `PUT /api/v1/rrhh/contratos/{id}`: editar condiciones.
- La renovación cierra el contrato activo anterior el día previo al inicio nuevo.

## Frontend
- Ruta `/rrhh/contratos`, visible bajo el permiso existente `rrhh_empleados`.
- La página muestra historial y permite alta, renovación y edición.
- El formulario compartido se reutiliza desde Empleados y Contratos.

## Migración y compatibilidad
La migración debe crear la tabla y hacer backfill desde los campos laborales actuales de `empleados`, conservando todas las FK históricas. No se eliminan columnas antiguas en esta fase. El backfill mapea `vacaciones` a contrato `activo` y `terminado` a `finalizado`; la condición de vacaciones se calculará por solicitudes aprobadas.

**Bloqueo pendiente:** no se debe fijar `down_revision` hasta confirmar todos los heads reales del checkout y de la BD de trabajo. No se ha ejecutado migración ni se ha probado contra una base de datos real.

## Pruebas
Se añaden pruebas unitarias de alta atómica, rollback y renovación sin duplicar empleado. Antes de cerrar la fase deben ejecutarse pruebas backend/frontend y pruebas de migración/backfill sobre una BD aislada.
