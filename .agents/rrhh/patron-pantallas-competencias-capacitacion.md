# Patrón de pantallas: Competencias y Capacitación

## Regla visual
- Cada pantalla de gestión presenta un encabezado único con icono, título y subtítulo.
- La zona de trabajo ofrece búsqueda/filtros y la acción **Nuevo** cuando corresponda.
- Los registros se presentan en tablas; crear y editar se realizan en modales.
- Las relaciones 1:N se abren desde **Opciones** de la fila padre, no como accesos principales duplicados.
- Las tablas deben conservar estado vacío, carga y error cuando aplique.

## Competencias
- Catálogo de competencias: búsqueda, filtro por tipo, tabla y modal de alta.
- Escalas: tabla independiente; sus niveles se administran desde las opciones de la escala en un modal.
- Perfil del puesto: versiones en tabla; requisitos de la versión seleccionada en tabla; alta de requisito en modal.
- Valoraciones del empleado: consulta tabular; edición desde las opciones de la valoración.
- Evidencias: se consultan y registran desde las opciones de la valoración.
- La ficha del empleado conserva la gestión de acreditaciones y competencias demostradas.

## Capacitación
- Cursos: tabla y modal; las competencias objetivo del curso se gestionan desde sus opciones.
- Convocatorias: tabla y modal; instructores y participantes se abren desde las opciones de la convocatoria.
- Instructores y participantes: tablas con búsqueda y operaciones contextuales.
- Planes de desarrollo: tabla filtrada por empleado; las acciones se consultan desde las opciones del PDI.
- Certificaciones: tabla filtrada por empleado y validación desde las opciones.

## Compatibilidad
- No se modifican endpoints, modelos, permisos ni reglas de negocio.
- No se agregan migraciones ni tablas.
- Se mantienen rutas existentes y la semántica de las operaciones.
