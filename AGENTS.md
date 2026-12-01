# Instrucciones para agentes — Caguayo

## Objetivo
Mantener la coherencia funcional, arquitectónica y de seguridad del ERP Caguayo. Estas instrucciones aplican a todo el repositorio.

## Antes de modificar código
- Lee este archivo y el `AGENTS.md` más cercano al área que vas a modificar.
- Inspecciona la implementación existente, sus dependencias, pruebas y convenciones antes de proponer cambios.
- Identifica los módulos afectados y los contratos entre backend, frontend y mobile.
- No asumas nombres de tablas, campos, endpoints ni reglas de negocio: compruébalos en el código y los esquemas actuales.

## Reglas generales
- Realiza cambios pequeños, enfocados y compatibles con el comportamiento existente.
- No sobrescribas trabajo ajeno ni reviertas cambios que no formen parte de la tarea.
- No introduzcas secretos, credenciales, tokens ni datos reales en el repositorio.
- No agregues dependencias sin justificar su necesidad y revisar alternativas existentes.
- Mantén los nombres, idioma, formato y patrones usados por el módulo.
- Evita duplicar lógica de negocio entre capas.
- Actualiza documentación y pruebas cuando cambie un contrato o comportamiento.

## Base de datos y migraciones
- Toda modificación del esquema debe incluir una migración Alembic coherente con el historial real.
- Revisa `revision`, `down_revision`, ramas y heads antes de crear o fusionar migraciones.
- No reescribas migraciones ya compartidas ni ejecutes operaciones destructivas sobre datos.
- Comprueba tanto el upgrade como, cuando corresponda, el downgrade.
- No marques una migración como correcta sin verificar el estado de Alembic.

## Validación
- Ejecuta las pruebas y verificaciones pertinentes al área modificada.
- Para backend, valida al menos importación/lint o pruebas específicas disponibles.
- Para frontend, valida TypeScript y build cuando el entorno lo permita.
- Para mobile, valida compilación y pruebas aplicables cuando el entorno lo permita.
- Informa con claridad qué se ejecutó, qué pasó y qué no pudo comprobarse. Nunca afirmes que una prueba pasó si no se ejecutó.

## Git y Pull Requests
- Las ramas de trabajo deben partir de la rama base vigente y mantenerse actualizadas.
- Los PR de funcionalidades y correcciones se dirigen a `dev`; `master` se reserva para promociones estables.
- Antes de integrar, revisa conflictos, cambios de la rama base, alcance del diff, pruebas y posibles regresiones.
- No mezcles un PR ni cambies su destino sin autorización explícita.
- Describe el problema, solución, impacto, pruebas y riesgos en cada PR.

## Seguridad
- Valida autorización y permisos en el backend; ocultar controles en el frontend no es una medida de seguridad.
- Valida entradas y evita consultas SQL inseguras, exposición de información y registros con datos sensibles.
- Revisa dependencias y cambios de autenticación/autorización con especial cuidado.
