# RRHH — Fase 1.1: perfiles y trazabilidad

## Alcance

Esta entrega completa el ciclo de edición de valoraciones y el ciclo de vida de
versiones de perfiles de puesto. Reutiliza empleados, puestos, competencias y
escalas existentes. No incorpora carga binaria de evidencias: el repositorio no
ha permitido verificar un servicio backend común de almacenamiento seguro.

## Valoraciones de empleados

- `PUT /rrhh/competencias/valoraciones/{valoracion_id}` actualiza una
  valoración existente.
- Cada actualización agrega una fila a `rrhh_historial_competencias` con
  nivel y estado anteriores y nuevos, fuente, fecha y observaciones.
- `VIGENTE` exige un nivel perteneciente a la escala de la valoración.
- `NO_EVALUADO`, `SIN_EVIDENCIA` y `PENDIENTE_VALIDACION` no admiten nivel.
- Una ausencia de valoración nunca se convierte en nivel cero.

## Versiones de perfiles

- `GET /rrhh/competencias/perfiles/{perfil_id}` devuelve la versión y sus
  requisitos.
- `PUT /rrhh/competencias/perfiles/{perfil_id}` modifica metadatos solo en
  borrador.
- `POST /rrhh/competencias/perfiles/{perfil_id}/requisitos` agrega requisitos
  solo en borrador y valida la pertenencia del nivel a la escala.
- `DELETE /rrhh/competencias/perfiles/{perfil_id}/requisitos/{requisito_id}`
  elimina requisitos solo en borrador.
- `POST /rrhh/competencias/perfiles/{perfil_id}/publicar` exige al menos un
  requisito. La versión vigente anterior pasa a histórica y termina el día
  anterior al inicio de la nueva versión.
- Una versión publicada no se edita: se crea otra versión para cambiar el
  perfil.

## Límites pendientes

1. Integrar evidencia binaria cuando se identifique y valide el servicio seguro
   de documentos del backend.
2. Incorporar interfaz para gestionar perfiles y editar valoraciones; esta
   entrega amplía la API, no presenta todavía esos formularios.
3. Ejecutar pruebas de integración con una base de datos de pruebas aislada y
   validar migraciones/CI antes de fusionar.
4. Definir gobernanza de aprobación y alcance organizativo de lectura/escritura.

No se modifica la migración de Fase 1 ni se añade una migración nueva.
