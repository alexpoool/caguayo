# Pruebas — RRHH Fase 3

- `uv run pytest tests/test_rrhh_competencias_fase1.py tests/test_rrhh_competencias_fase3.py -q`
- Verificar que el análisis devuelva resumen, requisitos, nivel actual y requerido.
- Validar progresión por orden en escalas numéricas y cualitativas.
- Validar estados SIN_VALORACION, NO_COMPARABLE, BRECHA y CUBIERTA.
- Generar PDI y comprobar que se guardan las actividades definidas para cada competencia seleccionada.
- Rechazar PDI duplicado abierto para el mismo empleado/perfil.
- Verificar que la generación no inscriba ni certifique automáticamente.
- Ejecutar `bash scripts/check_migrations.sh`; esta fase no añade migraciones.


## Integridad de generación del PDI

Las acciones de desarrollo requieren `plan_id`. La implementación debe crear
primero el plan y después construir las acciones vinculadas al identificador
persistido. La selección de valoraciones debe ser determinista y priorizar la
valoración más reciente. La generación ocurre únicamente por petición explícita.

## PDI configurable
- Probar selección parcial de brechas y competencias sin valoración.
- Probar una o varias actividades por competencia.
- Rechazar competencias cubiertas o ajenas al perfil vigente.
- Validar fechas, objetivo general y creación en estado BORRADOR.
- Verificar que las valoraciones no cambien y que no haya inscripción automática.
