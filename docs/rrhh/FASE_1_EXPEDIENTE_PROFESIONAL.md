# RRHH — Fase 1: expediente profesional y acreditaciones

## Auditoría de la base existente en `dev`

La estructura de competencias ya existe y debe reutilizarse:
- `rrhh_competencias`, `rrhh_escalas_competencia` y `rrhh_niveles_escala`: catálogo y niveles.
- `rrhh_versiones_perfil_puesto` y `rrhh_perfil_puesto_competencias`: perfiles versionados por puesto.
- `rrhh_competencias_empleado`, `rrhh_evidencias_competencia` y `rrhh_historial_competencias`: competencias demostradas, evidencias e historial.
- `rrhh_certificaciones_empleado`: certificados existentes ligados opcionalmente a una inscripción.
- `rrhh_empleados` y `rrhh_puestos`: entidades existentes; no se duplican.

## Implementación de esta entrega

Se añade el expediente general de acreditaciones:
- `rrhh_tipos_acreditacion`: catálogo de tipos.
- `rrhh_acreditaciones_empleado`: acreditaciones generales asociadas al empleado.
- Origen `INTERNA` o `EXTERNA`, validación pendiente/validada/rechazada y vigencia.
- Relación opcional con curso; la acreditación no genera una competencia automáticamente.
- La columna `legacy_certificacion_id` permite rastrear el certificado anterior y evita migrarlo dos veces.

La migración conserva la tabla heredada y copia sus certificados a la nueva estructura. No elimina ni modifica los registros originales. El tipo inicial asignado a esos registros es `CURSO`, con origen `INTERNA`.

## API

- `GET /api/v1/rrhh/acreditaciones/tipos`
- `GET /api/v1/rrhh/acreditaciones/empleados/{empleado_id}`
- `POST /api/v1/rrhh/acreditaciones/empleados/{empleado_id}`
- `PUT /api/v1/rrhh/acreditaciones/{acreditacion_id}`
- `POST /api/v1/rrhh/acreditaciones/{acreditacion_id}/validar`

La administración y validación requieren el permiso `rrhh_acreditaciones`; el administrador se incorpora mediante la migración. La consulta requiere autenticación.

## Límites pendientes dentro de Fase 1

- Incorporar las pestañas de Acreditaciones y Competencias en la ficha de empleado.
- Conectar la interfaz con estos endpoints y con la API existente de competencias.
- Ejecutar pruebas sobre PostgreSQL desechable, downgrade, typecheck y build.
- Verificar el único head Alembic en CI antes de fusionar.

La referencia del archivo es metadato: no equivale a una carga segura de documentos. La subida real requiere integrar el servicio de almacenamiento documental del ERP.
