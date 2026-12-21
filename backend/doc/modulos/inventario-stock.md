# Inventario unificado — motor transaccional (Fase 2)

## Propósito y alcance

La Fase 1 introdujo `stock` como saldo actual particionado por producto, dependencia física y origen. Esta fase inicia el traslado de las operaciones al nuevo motor sin usar `item_anexo.entrada/vendido` como cantidad disponible.

## Reglas implementadas en esta entrega

- El saldo se identifica por `id_producto + id_dependencia + id_anexo + id_item_anexo`.
- Si un movimiento no especifica anexo, se interpreta como inventario interno (`id_anexo = 1`).
- `id_item_anexo` se conserva como partición opcional para los orígenes comerciales.
- Confirmar un movimiento aplica `cantidad × tipo_movimiento.factor` a `stock`.
- Cancelar un movimiento confirmado aplica el delta inverso en la misma partición.
- Una salida se valida contra el saldo de su origen y dependencia, descontando otras salidas pendientes del mismo origen.
- El servicio no hace commit: la escritura de stock, el cambio de estado del movimiento y el snapshot histórico quedan dentro de la transacción del caso de uso.
- PostgreSQL usa un advisory transaction lock por clave lógica para serializar incluso la primera inserción de un saldo que todavía no existe.
- No se crea una fila comercial ficticia para el anexo interno. Los artículos comerciales creados por compras mantienen `entrada = 0`; la cantidad se registra en `stock`.

## Flujos conectados

- Confirmación de movimientos de entrada y salida.
- Cancelación/reversión de movimientos confirmados.
- Ajustes que se representan como movimientos de quitar/agregar.
- Recepción interna en el anexo de empresa.

## Compatibilidad y límites pendientes

Esta entrega no realiza backfill ni suma automáticamente saldos de `item_anexo` o `saldos`: la Fase 1 documentó ambigüedades de origen y dependencia y el riesgo de doble conteo. Antes de activar el motor en una base con existencias históricas, se debe completar una conciliación explícita.

Pendiente dentro de la Fase 2:
- Añadir asignación explícita de origen por línea en compras y ventas.
- Conectar los módulos CRUD independientes `Compra/DetalleCompra` y `Venta/DetalleVenta` cuando formen parte del flujo operativo de inventario.
- Migrar lecturas, validaciones y reportes que todavía consultan el sistema híbrido.
- Retirar los últimos caminos que lean o escriban cantidades en `item_anexo.entrada/vendido`.
- Añadir pruebas de integración PostgreSQL para concurrencia, idempotencia y rollback.

## Referencias al código

- Modelo: [stock.py](../../src/models/stock.py)
- Motor: [stock_service.py](../../src/services/stock_service.py)
- Confirmación/cancelación: [movimiento_service.py](../../src/services/movimiento_service.py)
- Snapshot histórico: [saldo_service.py](../../src/services/saldo_service.py)
- Pruebas unitarias: [test_stock_service.py](../../tests/test_stock_service.py)
- Auditoría previa: [audit_stock_reconciliation.sql](../../scripts/audit_stock_reconciliation.sql)
