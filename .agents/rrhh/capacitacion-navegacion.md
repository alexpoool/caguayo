# Navegación de Capacitación

## Estructura
- Capacitación aparece como grupo del sidebar de RRHH.
- Sus opciones son Cursos y Convocatorias.
- Ambas opciones reutilizan la página y los casos de uso existentes mediante el parámetro `tab`.
- No se crean rutas ni endpoints duplicados.

## Cursos
- Listado con título, búsqueda, acción Nuevo y tabla.
- Alta y edición se muestran en un formulario contextual.
- La selección de un curso permite consultar y asociar competencias objetivo.
- Desactivar conserva el registro y su historial.

## Convocatorias
- Listado con título, búsqueda, acción Nueva convocatoria y tabla.
- La columna Opciones utiliza el patrón de menú desplegable de Clientes.
- Instructores abre la gestión de asignaciones de la convocatoria seleccionada.
- Participantes abre la operación de inscripciones y asistencia de esa convocatoria.

## Reglas preservadas
- Se reutilizan los endpoints y modelos existentes.
- No se incorporan sesiones.
- Se mantienen modalidades PRESENCIAL, DISTANCIA, MIXTA y AUTOSUPERACION.
- Se mantienen los roles COORDINADOR, EVALUADOR e INSTRUCTOR.
- La convocatoria continúa siendo el contexto de instructores y participantes.
