# Pruebas — RRHH Empleados y Contratos Fase 1

## Cobertura
- Alta integrada crea empleado y primer contrato.
- Un fallo de commit revierte la transacción.
- Renovación cierra el contrato previo y reutiliza el empleado.
- Contratos finalizados sin fecha fin proyectan estado terminado.
- Se rechazan periodos contractuales solapados.

## Ejecución local
Desde `backend`, con dependencias instaladas y configuración de pruebas:
```bash
uv run pytest tests/test_rrhh_empleado_contrato.py -q
```
Nunca ejecutar la suite con una URL de producción.

## Validación PostgreSQL
El workflow `.github/workflows/rrhh-empleados-contratos-tests.yml` usa una base desechable:
1. Prepara el esquema en `rrhh_competencias_fase1` y siembra un empleado legado.
2. Ejecuta `uv run alembic upgrade head`.
3. Verifica que el backfill conserva salario y fecha de contratación.
4. Ejecuta `uv run alembic downgrade rrhh_capacitacion_fase2`.
5. Verifica que se restaura la información laboral legacy y se elimina la tabla nueva.

## Criterios de aceptación
- Un solo head Alembic.
- Ningún alta deja un expediente sin contrato inicial.
- Renovar no duplica al empleado ni permite solapamientos.
- Las FK históricas siguen apuntando a `empleados.id`.
- Los importes históricos de nómina permanecen intactos.
- Frontend: typecheck, lint, tests y build.
