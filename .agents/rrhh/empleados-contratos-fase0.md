# RRHH: empleados y contratos — Fase 0

## Objetivo y decisiones
Separar expediente personal y relaciones laborales sin cambiar `empleados.id`.
- Puesto/departamento: contrato.
- Salario: contrato.
- Estado laboral: calculado desde contratos.
- Renovación: nuevo contrato, mismo empleado.
- Nóminas históricas conservan sus importes congelados.

## Auditoría verificada en `dev`
- Modelo: `backend/src/models/rrhh_empleado.py`.
- DTO/servicio/ruta: `rrhh_empleado_dto.py`, `rrhh_empleado_service.py`,
  `rrhh_empleados.py`.
- UI/tipos: `EmpleadosPage.tsx`, `frontend/src/types/rrhh.ts`.
- `empleados` mezcla identidad, puesto, departamento, supervisor, tipo y
  fecha de contrato, salario, jornada, horario, estado y marca administrativa.
- El formulario actual crea/edita esos campos como parte del empleado.
- Nómina detalle congela importes por empleado; usuario se vincula por CI.

## Clasificación propuesta
- Empleado: id, código, nombre, apellido, nacimiento, CI, dirección,
  teléfono, correo y auditoría.
- Contrato: tipo, fechas, puesto, departamento, supervisor, salario,
  jornada, horario, tipo de asistencia, estado y observaciones.
- Revisar `puesto_descripcion` para no perder texto legado no catalogado.
- `activo` sigue siendo marca administrativa del expediente.
- `estado` deja de ser editable y se calcula.
 
## Modelo propuesto
- Mantener `empleados` y su PK `id`.
- Crear `rrhh_contratos`: PK `id_contrato`, FK `empleado_id` a empleados.
- Relación 1:N; índices por empleado y fechas.
- Campos: tipo_contrato_id, numero, fecha_inicio/fin/firma, puesto_id,
  departamento_id, supervisor_id, salario_base, moneda_id, tipo_asistencia,
  horas/días, horario, estado, observaciones y auditoría.
- Reutilizar catálogos existentes; importes DECIMAL(2) con precisión compatible.

## Estado laboral derivado
- Activo: contrato vigente activo.
- Suspendido: contrato vigente suspendido.
- Terminado: existe historial sin contrato vigente.
- Sin contrato: expediente sin contratos.
- Vacaciones se determina por solicitudes aprobadas, no por estado contractual.
- Definir contratos futuros, solapamientos y casos con varios contratos vigentes.

## Dependencias que deben conservar empleado_id
- `asistencia.empleado_id`, `nomina_empleados.empleados_id`.
- `evaluaciones.empleado_id`, `objetivos.empleado_id`, `solicitudes.empleado_id`.
- `pago_x_resultado_empleado.empleado_id`.
- `departamentos.responsable`, `empleados.supervisor`.
- Usuario–Empleado continúa vinculado por CI.

## Trazabilidad y migración futura
- Evaluar `contrato_id` opcional en nómina detalle; nunca recalcular históricos.
- Evaluar `contrato_id` en asistencia para identificar la jornada de esa fecha.
- Backfill por fechas solo si la relación es inequívoca; no inventar contratos.
- Fase 1: crear tabla, backfill, validar conteos/huérfanos/rangos, adaptar
  servicios y UI, mantener compatibilidad y retirar columnas al final.
- No borrar empleados ni contratos con movimientos asociados.

## Bloqueos y cierre de Fase 0
- Último estado local comunicado: dos heads Alembic,
  `3bbc39942fa3` y `rrhh_turnos_nocturnos`; confirmar en el checkout actual.
- No crear migraciones ni ejecutar `upgrade head` durante esta fase.
- En local: `uv run alembic heads`, `current` e `history`; comparar BD
  objetivo con revisiones antes de decidir un merge.
- No se ejecutaron pruebas ni comandos contra la BD desde esta auditoría remota.
- Cierre: aprobar reglas de estado/solapamiento, validar Alembic/BD y
  documentar conteos y casos ambiguos del backfill.
