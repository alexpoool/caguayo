# Pruebas — Pago por Resultado independiente

## Cobertura requerida
- Alta sin `nomina_id` y respuesta sin campos de Nómina.
- Alta permitida aunque exista una pre-nómina para el empleado.
- Un solo lote por período, incluso con distintos empleados.
- Cálculos, impuesto, recálculo y PDF conservan el comportamiento.
- Anular Nómina no bloquea ni elimina el lote de resultado.
- Ruta protegida únicamente por `rrhh_pagos`.

## Ejecución
Desde `backend`, con base de pruebas aislada:

```bash
uv run pytest tests/test_rrhh_pago_resultado.py -q
```

Desde `frontend`:

```bash
pnpm typecheck
pnpm lint
pnpm test
pnpm build
```

No aplicar la migración en producción sin validar primero upgrade/downgrade y
los datos existentes en una copia de la base real.
