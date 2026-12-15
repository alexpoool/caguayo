# Pruebas — RRHH Fase 3

- `uv run pytest tests/test_rrhh_competencias_fase1.py tests/test_rrhh_competencias_fase3.py -q`
- Verificar que el análisis devuelva resumen, requisitos, nivel actual y requerido.
- Validar progresión por orden en escalas numéricas y cualitativas.
- Validar estados SIN_VALORACION, NO_COMPARABLE, BRECHA y CUBIERTA.
- Generar PDI y comprobar una acción por brecha pendiente.
- Rechazar PDI duplicado abierto para el mismo empleado/perfil.
- Verificar que la generación no inscriba ni certifique automáticamente.
- Ejecutar `bash scripts/check_migrations.sh`; esta fase no añade migraciones.
