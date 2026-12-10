# Pruebas — RRHH Empleados y Contratos Fase 1

## Cobertura añadida
- Alta integrada crea expediente y contrato en una sola transacción.
- Un fallo de commit ejecuta rollback.
- Renovación cierra el contrato anterior y reutiliza el mismo empleado.

## Ejecución segura
Desde `backend`, con la configuración de pruebas y una base aislada:

```bash
uv run pytest tests/test_rrhh_empleado_contrato.py -q
```

Nunca ejecutar la suite con una URL de producción. El `conftest.py` general puede limpiar datos de RRHH.

## Validaciones de integración antes de cerrar la PR
- `uv run alembic heads`: una sola cabeza.
- `uv run alembic upgrade head` y `uv run alembic downgrade -1` en una BD temporal.
- Comparar cantidad de empleados y contratos tras el backfill.
- Verificar que todas las FK históricas siguen apuntando a `empleados.id`.
- Probar alta, rollback, renovación, asistencia por fecha y nómina con salario contractual.
- Ejecutar typecheck, lint, tests y build de frontend.

## Criterio de aceptación
Ningún expediente nuevo puede quedar sin su primer contrato; una renovación nunca crea otro empleado y los importes históricos de nómina no se recalculan.
