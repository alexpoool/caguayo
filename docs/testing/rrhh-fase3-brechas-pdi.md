# Pruebas — RRHH Fase 3

## Automatizadas
Ejecutar desde `backend/`:

```bash
uv run pytest tests/test_rrhh_competencias_fase1.py tests/test_rrhh_competencias_fase3.py -q
bash scripts/check_migrations.sh
```

## Validación funcional
- Seleccionar empleado con puesto y perfil vigente.
- Comprobar resumen de requisitos, cubiertas, brechas y pendientes.
- Probar escalas numéricas y cualitativas: se compara el orden de nivel.
- Probar valoración ausente y escala no comparable.
- Generar PDI y comprobar que queda en BORRADOR con las actividades definidas.
- Intentar generar otro PDI abierto para la misma versión: debe responder 409.
- Confirmar que no se matricula al empleado ni se actualiza su competencia.

- Seleccionar solo una parte de las competencias con brecha y comprobar que las demás no se incorporan.
- Incluir varias actividades para una competencia y comprobar su vínculo.
- Rechazar competencias fuera del perfil vigente o que ya estén cubiertas.
- Validar objetivo general, fechas del PDI y fechas objetivo de actividades.
- Confirmar que un PDI se crea como BORRADOR y que las valoraciones permanecen intactas.
