# Competencias del empleado y puesto

## Regla principal
- Las competencias activas del empleado son exactamente las del perfil vigente de su puesto actual.
- El puesto define competencia, escala y nivel requerido; el empleado conserva su nivel demostrado.
- Al asignar/cambiar el puesto o publicar un perfil nuevo, se sincronizan las competencias.
- Las competencias compartidas conservan su valoración si mantienen la misma escala.
- Las competencias nuevas nacen como `NO_EVALUADO`, sin nivel demostrado.
- Si cambia la escala de una competencia, se limpia el nivel incompatible y se registra el cambio en el historial.
- Las competencias que salen del perfil dejan de mostrarse como activas, pero sus filas e historial se conservan.
- El usuario puede ejecutar manualmente la sincronización para expedientes históricos.

## Brecha
- La brecha solo se consulta cuando el usuario pulsa **Analizar brecha**.
- La comparación usa el perfil vigente y los niveles demostrados actuales.
- Cambiar valoraciones no ejecuta automáticamente otro análisis.
- Acreditaciones y certificaciones son registros independientes y nunca actualizan competencias por sí solas.

## Capacitación y PDI
- Aprobar cursos registra resultados/acreditaciones, no cambia competencias.
- El nivel demostrado solo cambia mediante una valoración explícita con responsable, fecha y evidencia.
- El PDI se genera desde el análisis solicitado por el usuario y conserva el perfil que lo originó.
