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

## Flujo obligatorio de Git y Pull Requests

Estas reglas aplican a cualquier agente que modifique el repositorio:

1. **Nunca trabajar directamente sobre `dev` ni `master`.** Crear una rama de trabajo descriptiva a partir de la base vigente.
2. Toda funcionalidad, corrección, refactorización o cambio de documentación debe proponerse mediante un Pull Request.
3. Los PR de trabajo se dirigen a `dev`. `master` se reserva para promociones estables desde `dev`.
4. No hacer push directo a ramas protegidas ni intentar eludir sus reglas.
5. Antes de abrir o actualizar un PR, revisar el diff, ejecutar las verificaciones pertinentes y documentar resultados y riesgos.
6. Solicitar revisión. Resolver las conversaciones y esperar las aprobaciones y verificaciones requeridas por las reglas de GitHub.
7. **Un agente no puede aprobar su propio PR ni fusionarlo por iniciativa propia.** La aprobación e integración final corresponden al responsable autorizado del repositorio.
8. No cambiar el destino de un PR ni fusionarlo sin autorización explícita del usuario responsable.
9. Si no se dispone de permisos para crear ramas o PR, entregar los comandos y el estado exacto; nunca simular que el PR fue creado.

El procedimiento operativo completo está en `.agents/workflows/pull-request.md`.


## Estándar obligatorio de ventanas y formularios
- Para toda tarea frontend que cree, rediseñe o modifique una pantalla de gestión, listado, modal o formulario, lee y aplica ` .agents/docs/frontend/window_and_form.md` (sin el espacio inicial del nombre de ruta).
- La referencia visual/funcional es Clientes; adapta el patrón al dominio. No copies campos ni reglas exclusivas de Clientes.
- Antes de cerrar el trabajo, verifica la lista de aceptación del documento y reporta cualquier punto no aplicable o pendiente.
- Si esta instrucción entra en conflicto con una regla específica del módulo o un requisito explícito del usuario, conserva el requisito funcional y documenta la excepción.
