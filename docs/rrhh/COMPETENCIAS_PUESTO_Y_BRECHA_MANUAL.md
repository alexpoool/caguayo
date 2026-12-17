# Competencias asignadas por puesto y análisis manual de brecha

## Perfil único y asignación
Cada puesto tiene un único perfil editable, almacenado en `rrhh_perfiles_puesto`. No existe versionado, borrador ni publicación. El perfil determina las competencias requeridas, su escala y el nivel objetivo.

Al cambiar requisitos se sincronizan los empleados con contrato vigente en el puesto. Las competencias compartidas conservan la valoración si la escala se mantiene. Las nuevas se crean como `NO_EVALUADO`. Si cambia la escala, se reinicia únicamente la valoración incompatible y se deja trazabilidad. Las competencias retiradas se marcan inactivas y se conservan sus evidencias e historial; si vuelven a ser requeridas, se reactivan.

## Brecha manual
La pantalla no consulta la brecha automáticamente al seleccionar un empleado. El usuario pulsa **Analizar brecha** para ejecutar la comparación entre los niveles del perfil actual y las valoraciones del empleado. Cambiar una valoración no dispara un nuevo análisis.

## Separación de conceptos
Las acreditaciones y certificaciones registran formación o cualificaciones. No modifican competencias demostradas. Estas solo cambian mediante una valoración explícita.

## Plan de Desarrollo Individual
Cada PDI guarda en `perfil_puesto_snapshot` una copia JSON de los datos del perfil y de sus requisitos al momento de creación. Así, la evolución posterior del perfil del puesto no altera el contexto histórico del plan. Los PDI no actualizan competencias ni generan inscripciones automáticamente.

## Pantalla Competencias del puesto
La pantalla debe mostrar siempre el perfil cuando se abre con `soloPerfiles`. La cabecera ubica título y descripción a la izquierda y la acción **Nuevo** a la derecha. El buscador va en una fila inferior alineado a la izquierda. El selector de requisitos excluye competencias ya asignadas; la API rechaza duplicados e inactivas con HTTP 409. Cambiar la competencia limpia escala y nivel. La eliminación requiere confirmación. Los estados de carga, error, perfil sin requisitos y búsqueda sin coincidencias se distinguen. La sincronización con empleados conserva las reglas de valoración e historial existentes.

## Ubicación del catálogo maestro
El catálogo maestro de competencias y sus escalas se administra en **Administración → RRHH → Competencias**. Esta pantalla no gestiona competencias requeridas por puesto ni valoraciones de empleados: esas operaciones se realizan desde las fichas correspondientes. La ruta anterior `/rrhh/competencias` se conserva como redirección y el acceso al catálogo utiliza la funcionalidad centralizada `rrhh_catalogos`.
