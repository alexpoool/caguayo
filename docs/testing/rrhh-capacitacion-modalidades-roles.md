# Pruebas: Capacitación sin sesiones

- Ejecutar `uv run pytest tests/test_rrhh_capacitacion_fase2.py -q`.
- Ejecutar `uv run alembic upgrade head` sobre una base PostgreSQL desechable.
- Verificar que el grafo Alembic tenga una sola cabeza.
- Verificar modalidades de convocatoria: PRESENCIAL, DISTANCIA, MIXTA y AUTOSUPERACION.
- Verificar roles COORDINADOR, EVALUADOR e INSTRUCTOR.
- Verificar una sola asistencia por convocatoria e inscripción.
- Verificar que la API no publique rutas de sesiones.
- Verificar aislamiento por departamento en consulta y registro de asistencia.
- Verificar que evaluación, certificados e historial continúen operativos.
- Confirmar que las tablas antiguas de sesiones y asistencias históricas no se eliminan.
