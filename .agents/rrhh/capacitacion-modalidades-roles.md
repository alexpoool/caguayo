# Capacitación: modalidades y roles

- Las modalidades de convocatoria admiten PRESENCIAL, DISTANCIA, MIXTA y AUTOSUPERACION.
- Las modalidades históricas se conservan sin transformación.
- rrhh_convocatorias_instructores registra tipo_instructor: COORDINADOR, EVALUADOR o INSTRUCTOR.
- Las asignaciones existentes reciben INSTRUCTOR durante la migración.
- Un instructor puede asumir varios roles en la misma convocatoria; no se duplica el mismo rol.
- La API recibe tipo_instructor al asignar y devuelve el rol al consultar.
- La asistencia sigue en rrhh_asistencias_capacitacion, relacionada con sesión e inscripción.
- Autosuperación no obliga a programar sesiones presenciales; la convocatoria conserva fechas y evaluaciones.
