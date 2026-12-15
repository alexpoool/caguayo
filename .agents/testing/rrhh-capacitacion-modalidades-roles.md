# Pruebas: Capacitación sin sesiones

- Ejecutar `uv run pytest tests/test_rrhh_capacitacion_fase2.py -q`.
- Ejecutar Alembic upgrade head en PostgreSQL desechable y comprobar una sola cabeza.
- Validar modalidades y roles de instructores.
- Validar unicidad de asistencia por convocatoria e inscripción.
- Validar que no existan rutas de sesiones.
- Validar aislamiento por departamento y flujo de evaluación/certificación.
- Verificar conservación de tablas históricas.
