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
- Líneas de compra: al pasar de PENDIENTE a COMPLETADA, se crea un movimiento de entrada por línea.
- Líneas de venta: al pasar de PENDIENTE a COMPLETADA, se valida y descuenta el origen exacto de cada línea.
- Facturas y ventas en efectivo: cada línea conserva `id_anexo` e `id_item_anexo`; el movimiento pendiente valida la disponibilidad de esa partición antes de guardar el documento.
- Las anulaciones revierten el saldo solo si el movimiento lleva `stock_aplicado = true`. Los movimientos confirmados históricos quedan marcados como no migrados y no se revierten contra un saldo nuevo inexistente.
- Los endpoints de productos vendibles, productos por anexo, existencias por dependencia, resumen y consulta de existencia leen exclusivamente `stock`.
- La selección de artículos comerciales de contratos calcula la disponibilidad desde `stock` agrupado por `id_item_anexo`; `item_anexo.entrada/vendido` no se usa para calcular cantidades.
- La validación de liquidaciones consulta el saldo unificado y no los campos históricos de cantidad de `item_anexo`.
- Las consultas agregadas antiguas se mantienen por compatibilidad, pero las operaciones nuevas deben conservar el origen exacto por línea; no hay asignación FIFO.
- Cada línea conserva `id_dependencia`, `id_anexo` e `id_item_anexo`; el anexo interno ID 1 es el valor predeterminado para nuevas líneas.
- Las líneas históricas pueden conservar dependencia/anexo nulos tras la migración; no se completan automáticamente porque no existe una fuente fiable para inferir la ubicación física. Deben asignarse antes de completar el documento.
- La confirmación del documento, sus movimientos, los saldos y el estado quedan dentro de una sola transacción. La fila del documento se bloquea en PostgreSQL para impedir la generación doble de movimientos por solicitudes concurrentes.

## Compatibilidad y límites pendientes

Esta entrega no realiza backfill ni suma automáticamente saldos de `item_anexo` o `saldos`: la Fase 1 documentó ambigüedades de origen y dependencia y el riesgo de doble conteo. Antes de activar el motor en una base con existencias históricas, se debe completar una conciliación explícita.

Pendiente dentro de la Fase 2:
- Añadir selectores de origen y dependencia en las pantallas frontend de compras/ventas que utilicen los endpoints CRUD genéricos.
- Completar pruebas de integración de facturas y ventas en efectivo, incluidas anulaciones, cambios de líneas y movimientos históricos.
- Revisar los reportes de inventario restantes y confirmar que todos los consumidores externos usan las nuevas respuestas de stock.
- Ampliar pruebas de integración PostgreSQL para concurrencia, idempotencia, anulaciones y rollback; el workflow específico de Fase 2 ejecuta migraciones y pruebas unitarias del motor.

## Referencias al código

- Modelo: [stock.py](../../src/models/stock.py)
- Motor: [stock_service.py](../../src/services/stock_service.py)
- Confirmación/cancelación: [movimiento_service.py](../../src/services/movimiento_service.py)
- Snapshot histórico: [saldo_service.py](../../src/services/saldo_service.py)
- Puente de documentos: [documento_stock_service.py](../../services/documento_stock_service.py)
- Compras: [compra_service.py](../../services/compra_service.py)
- Ventas: [venta_service.py](../../services/venta_service.py)
- Pruebas unitarias: [test_stock_service.py](../../tests/test_stock_service.py) y [test_documento_stock_service.py](../../tests/test_documento_stock_service.py)
- API de orígenes vendibles: [productos.py](../../src/routes/productos.py) y [movimiento_service.py](../../src/services/movimiento_service.py)
- Auditoría previa: [audit_stock_reconciliation.sql](../../scripts/audit_stock_reconciliation.sql)
