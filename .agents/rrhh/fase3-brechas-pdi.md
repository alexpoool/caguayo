# RRHH — Fase 3: evaluación, brechas y PDI

## Objetivo
Cerrar el ciclo entre perfil del puesto, competencias demostradas y desarrollo
individual. La comparación se realiza contra la versión vigente del perfil.

## Reglas funcionales
- Las valoraciones vigentes requieren nivel de una escala compatible.
- La progresión se compara por el orden de los niveles; funciona con escalas
  numéricas, cualitativas y binarias.
- Una competencia sin valoración vigente queda como pendiente de evaluación.
- Una escala incompatible no se interpreta como una brecha numérica.
- La cobertura se calcula sobre requisitos comparables; no compara cursos con
  competencias ni acredita competencias automáticamente.
- La generación del PDI crea un borrador y las actividades que RR.HH. define para
  cada competencia seleccionada con brecha o sin valoración. No aprueba gastos ni inscribe empleados.
- Cada PDI generado conserva la versión de perfil que originó las acciones.
- No se permite duplicar un PDI abierto para el mismo empleado y versión.

## Integración
El PDI se genera desde el análisis del empleado y queda disponible en la gestión
de Capacitación. Las acciones pueden asociarse a cursos relacionados con la
competencia; la validación de una nueva competencia sigue el flujo de valoración
y evidencia existente.

## Datos y migraciones
No se agregan tablas: se reutilizan `rrhh_planes_desarrollo`,
`rrhh_acciones_desarrollo`, perfiles, requisitos, valoraciones y cursos.
Por tanto, esta entrega no requiere migración Alembic.

## Permisos
La generación requiere `rrhh_pdi_admin`. La consulta y valoración conservan los
permisos de Gestión de Competencias y sus controles de ámbito actuales.

## PDI configurable desde brechas
- Permitir seleccionar solo competencias con brecha o sin valoración.
- Exigir objetivo general, fecha de inicio y al menos una actividad por competencia.
- Cada actividad tiene descripción y fecha objetivo opcional.
- El backend valida perfil vigente y revalida la brecha antes de guardar.
- Crear el plan como BORRADOR; nunca alterar valoraciones ni incluir competencias cubiertas.
