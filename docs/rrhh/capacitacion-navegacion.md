# Navegación de Capacitación

## Estructura
- Capacitación es un grupo del sidebar de RRHH con Cursos y Convocatorias.
- Ambas vistas reutilizan la página existente mediante el parámetro `tab`.
- No se agregan rutas ni endpoints duplicados.

## Cursos
- Página de listado con búsqueda, botón Nuevo y tabla.
- El formulario de alta/edición es contextual.
- La selección del curso mantiene la gestión de competencias objetivo.

## Convocatorias
- Página de listado con búsqueda, botón Nueva convocatoria y tabla.
- Opciones replica el menú contextual de la tabla Clientes.
- Instructores y Participantes abren la gestión correspondiente a la convocatoria seleccionada.

## Compatibilidad
Se conservan API, modelos, modalidades y roles existentes. No se reintroducen sesiones ni se modifican datos históricos.
