# Navegación de Capacitación

## Páginas y sidebar
- Capacitación ofrece accesos directos a Cursos, Convocatorias y Certificaciones.
- Cada acceso abre una ruta y una página independiente; no hay botones internos para cambiar entre páginas.
- Instructores y Participantes no aparecen en el sidebar: se abren desde Opciones de la fila de convocatoria.
- Planes de desarrollo conserva su ruta propia y no se mezcla con el catálogo ni con la operación de convocatorias.

## Convocatorias y contexto
- Cursos: `/rrhh/capacitacion/cursos`.
- Convocatorias: `/rrhh/capacitacion/convocatorias`.
- Certificaciones: `/rrhh/capacitacion/certificaciones`.
- Instructores: `/rrhh/capacitacion/convocatorias/:convocatoriaId/instructores`.
- Participantes: `/rrhh/capacitacion/convocatorias/:convocatoriaId/participantes`.
- Las opciones de cada fila navegan a la página asociada usando el ID de esa convocatoria.
- Las páginas de Instructores y Participantes muestran el contexto seleccionado y permiten volver al listado de convocatorias.
- La ruta histórica `/rrhh/capacitacion` redirige a Cursos.

## Reglas preservadas
- Se reutilizan endpoints, modelos y consultas existentes.
- No se incorporan sesiones.
- Se mantienen modalidades PRESENCIAL, DISTANCIA, MIXTA y AUTOSUPERACION.
- Se mantienen los roles COORDINADOR, EVALUADOR e INSTRUCTOR.
- La convocatoria continúa siendo el contexto de instructores y participantes.
