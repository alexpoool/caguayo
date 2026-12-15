# Navegación y formularios de Capacitación

## Páginas
- Capacitación ofrece accesos a Cursos, Convocatorias y Certificaciones.
- Cada página tiene un único encabezado principal: icono, título y subtítulo. No se repite un segundo título/subtítulo inmediatamente debajo.
- Instructores y Participantes no aparecen en el sidebar: se abren desde Opciones de la fila de convocatoria.
- Planes de desarrollo conserva su ruta propia.

## Formularios y modales
- Los formularios se abren en modales siguiendo el patrón visual y de interacción de Nómina.
- Cada modal tiene encabezado propio, contenido desplazable, acción de guardar y cierre explícito.
- Crear y editar cursos utiliza el mismo modal contextual.
- Asociar competencias objetivo, crear convocatorias, registrar instructores, asignar instructores, cambiar el estado de convocatoria, inscribir participantes, registrar asistencia, evaluar participantes, crear PDI, crear acciones de desarrollo y registrar certificaciones se realiza en modales.
- Los listados permanecen visibles fuera de los modales y se actualizan al guardar.
- Los modales se cierran al guardar correctamente; si ocurre un error, permanecen abiertos.

## Rutas y contexto
- Cursos: `/rrhh/capacitacion/cursos`.
- Convocatorias: `/rrhh/capacitacion/convocatorias`.
- Certificaciones: `/rrhh/capacitacion/certificaciones`.
- Instructores: `/rrhh/capacitacion/convocatorias/:convocatoriaId/instructores`.
- Participantes: `/rrhh/capacitacion/convocatorias/:convocatoriaId/participantes`.
- Opciones de la convocatoria navega con su ID y conserva el contexto de gestión.
- La ruta histórica `/rrhh/capacitacion` redirige a Cursos.

## Compatibilidad
- Se reutilizan endpoints, modelos y consultas existentes.
- No se incorporan sesiones ni migraciones.
- Se mantienen modalidades PRESENCIAL, DISTANCIA, MIXTA y AUTOSUPERACION.
- Se mantienen los roles COORDINADOR, EVALUADOR e INSTRUCTOR.
