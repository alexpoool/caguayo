# Competencias del empleado y puesto

## Perfil único del puesto
- Cada puesto tiene un único perfil de competencias editable; no existen versiones, borradores ni publicación.
- El perfil define competencia, escala y nivel requerido.
- Los cambios en requisitos sincronizan a los empleados con contrato vigente en ese puesto.
- Las competencias compartidas conservan el nivel demostrado si la escala no cambia.
- Las competencias nuevas nacen como `NO_EVALUADO`, sin nivel demostrado.
- Si cambia la escala, se limpia el nivel incompatible y se registra el cambio en el historial.
- Las competencias retiradas se marcan inactivas; no se borran sus valoraciones, evidencias ni historial.
- Si una competencia vuelve a ser requerida, se reactiva conservando su valoración cuando sea compatible.
- El usuario puede ejecutar manualmente la sincronización para expedientes históricos.

## Brecha
- La brecha solo se consulta cuando el usuario pulsa **Analizar brecha**.
- La comparación usa el perfil actual y los niveles demostrados actuales.
- Cambiar valoraciones no ejecuta automáticamente otro análisis.
- Acreditaciones y certificaciones son registros independientes y nunca actualizan competencias por sí solas.

## Capacitación y PDI
- Aprobar cursos registra resultados/acreditaciones, no cambia competencias.
- El nivel demostrado solo cambia mediante una valoración explícita con responsable, fecha y evidencia.
- El PDI conserva una copia JSON del perfil y de sus requisitos al crearse; no depende del perfil actual ni de una tabla de versiones.
- El PDI no modifica competencias ni crea inscripciones automáticamente.

## Pantalla Competencias del puesto
- La pantalla siempre muestra el perfil cuando se abre en modo `soloPerfiles`.
- La cabecera presenta título y descripción a la izquierda y la acción principal **Nuevo** a la derecha.
- El buscador va debajo de la cabecera, alineado a la izquierda; no se muestra un filtro si no existen criterios de filtrado.
- El selector de altas solo ofrece competencias activas que aún no estén asignadas. Cambiar la competencia limpia escala y nivel.
- La API rechaza competencias duplicadas o inactivas con HTTP 409. La pantalla confirma antes de quitar un requisito y diferencia carga, error, perfil vacío y búsqueda sin coincidencias.
- Al agregar o quitar requisitos se conserva la sincronización: nuevas no evaluadas, compartidas conservadas y retiradas inactivas con historial.

## Ubicación del catálogo maestro
- El catálogo maestro de competencias y sus escalas se administra en **Administración → RRHH → Competencias**.
- La pantalla del catálogo no gestiona competencias del puesto ni valoraciones de empleados; esas operaciones se realizan desde las fichas de puestos y empleados.
- La ruta anterior `/rrhh/competencias` se conserva como redirección a Administración. El acceso al catálogo usa la funcionalidad centralizada `rrhh_catalogos`.
