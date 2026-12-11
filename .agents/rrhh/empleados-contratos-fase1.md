# RRHH — Fase 1: empleados y contratos

## Objetivo
Separar la identidad personal del historial laboral sin cambiar la PK histórica `empleados.id` ni romper las FK de asistencia, nómina, solicitudes, evaluaciones, objetivos, pagos y departamentos.

## Modelo
- `empleados`: expediente e identidad personal; conserva CI, nombre, apellidos, contacto, código y `activo`.
- `rrhh_contratos`: condiciones laborales por periodo; FK `empleado_id -> empleados.id`.
- Puesto, departamento, supervisor, tipo de contrato, salario, jornada, horario y estado contractual pertenecen al contrato.
- Renovar crea otra fila de contrato para el mismo empleado.
- No se permiten periodos contractuales solapados ni dos contratos activos/suspendidos.
- Vacaciones se deriva de solicitudes aprobadas; `activo` es indicador administrativo del expediente.

## Alta integrada
- Los botones Nuevo de Empleados y Contratos usan `EmpleadoContratoFormModal`.
- Persona nueva: un payload contiene `empleado` y `contrato`; ambos se guardan en una transacción.
- Persona existente: se crea otro contrato sin duplicar empleado.
- Si falla el contrato, se revierte también el empleado.
- Editar expediente no modifica condiciones laborales; estas se editan desde Contratos.

## Integración
Nómina, asistencia, movimientos, solicitudes, evaluaciones y pagos por resultados resuelven salario, jornada, departamento y supervisor desde el contrato efectivo para la fecha del registro. Los importes históricos de nómina no se recalculan.

## API
- `GET /api/v1/rrhh/contratos`: historial con filtros por empleado/estado y paginación.
- `GET /api/v1/rrhh/contratos/{id}`: detalle.
- `POST /api/v1/rrhh/contratos/empleado/{empleado_id}`: alta/renovación.
- `PUT /api/v1/rrhh/contratos/{id}`: editar condiciones.
- `POST /api/v1/rrhh/empleados/alta-integrada`: alta atómica de persona y contrato.

## Frontend
Ruta `/rrhh/contratos`, bajo permiso `rrhh_empleados`. La página muestra historial y permite alta, renovación y edición mediante el formulario compartido.

## Migración y compatibilidad
La migración crea `rrhh_contratos` y traslada los campos laborales existentes, conservando columnas y FK históricas. Vacaciones se proyecta desde solicitudes; empleados terminados se trasladan como contratos finalizados. El downgrade restaura en `empleados` las condiciones del contrato más reciente antes de retirar la tabla; el historial de periodos no cabe en el esquema anterior y se pierde al revertir.

## Validación
CI ejecuta pruebas de alta atómica, rollback, renovación, solapamientos y estado finalizado. En PostgreSQL aislado comprueba backfill, `alembic upgrade head` y downgrade hasta `rrhh_capacitacion_fase2`.
