# Pruebas: modalidades y roles de Capacitación

- Ejecutar uv run pytest tests/test_rrhh_capacitacion_fase2.py -q.
- Ejecutar uv run alembic upgrade head sobre una base PostgreSQL desechable.
- Verificar rrhh_convocatorias admite AUTOSUPERACION.
- Verificar asignaciones históricas quedan con rol INSTRUCTOR.
- Verificar se rechazan roles distintos de COORDINADOR, EVALUADOR e INSTRUCTOR.
- Verificar UI permite asignar y muestra el rol de cada instructor.
- Confirmar que cursos siguen usando su propio catálogo de modalidades.
