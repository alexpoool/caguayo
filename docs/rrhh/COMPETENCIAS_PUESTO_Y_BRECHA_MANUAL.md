# Competencias asignadas por puesto y análisis manual de brecha

## Asignación
El perfil vigente del puesto determina el conjunto de competencias activas del empleado. La sincronización ocurre al crear el contrato inicial, crear o modificar un contrato que pasa a ser vigente y publicar una nueva versión del perfil. Existe una acción manual para sincronizar expedientes anteriores.

Cada competencia conserva por separado el nivel requerido (definido por el perfil) y el nivel demostrado (valoración del empleado). Las competencias compartidas conservan su valoración cuando la escala no cambia. Las nuevas se crean sin nivel y como `NO_EVALUADO`. Si cambia la escala, se reinicia la valoración incompatible y se deja trazabilidad. Las competencias retiradas del perfil dejan de mostrarse en la lista activa; sus registros históricos no se borran.

## Brecha manual
La pantalla no consulta la brecha automáticamente al seleccionar un empleado. El usuario pulsa **Analizar brecha** para ejecutar la comparación entre los niveles del perfil vigente y las valoraciones del empleado. Cambiar una valoración no dispara un nuevo análisis.

## Separación de conceptos
Las acreditaciones y certificaciones registran formación o cualificaciones. No modifican competencias demostradas. Estas solo cambian mediante una valoración explícita. No se crean relaciones automáticas curso-competencia que alteren el nivel del empleado.

## Sin migración
Se reutilizan `rrhh_competencias_empleado`, `rrhh_historial_competencias`, los perfiles y sus requisitos. No se agregan tablas ni columnas. Los registros que dejan de pertenecer al puesto se conservan y la API limita la vista activa al perfil actual.
