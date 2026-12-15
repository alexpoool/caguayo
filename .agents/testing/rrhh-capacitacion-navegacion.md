# Pruebas — Navegación de Capacitación

## Manual
1. Entrar en RRHH y comprobar que Capacitación muestra Cursos, Convocatorias y Certificaciones.
2. Confirmar que Instructores y Participantes no aparecen en el sidebar.
3. Abrir Cursos y verificar su propia ruta, título, búsqueda, Nuevo y tabla.
4. Abrir Convocatorias y verificar su propia ruta, título, búsqueda, Nueva convocatoria y tabla.
5. Crear una convocatoria con cada modalidad soportada, incluyendo Autosuperación.
6. Abrir Opciones de una convocatoria y seleccionar Instructores.
7. Confirmar que abre la ruta `/convocatorias/:id/instructores`, muestra el ID correcto y permite gestionar asignaciones.
8. Volver a Convocatorias, abrir Opciones y seleccionar Participantes.
9. Confirmar que abre `/convocatorias/:id/participantes`, conserva la convocatoria correcta y permite gestionar inscripciones, asistencia y resultados.
10. Abrir Certificaciones desde el sidebar y verificar que es una página independiente.
11. Abrir una URL antigua `/rrhh/capacitacion` y confirmar la redirección a Cursos.
12. Probar búsqueda, formularios y navegación con sidebar expandido/compacto.

## Regresión
- Confirmar que se mantienen los endpoints de cursos, convocatorias, instructores, inscripciones, asistencias, resultados y certificaciones.
- Confirmar que no aparecen opciones de Sesiones.
- Confirmar que permisos RRHH existentes controlan todas las rutas nuevas.
- Confirmar que el ID de convocatoria de la URL es el utilizado en las consultas y mutaciones de instructores y participantes.
