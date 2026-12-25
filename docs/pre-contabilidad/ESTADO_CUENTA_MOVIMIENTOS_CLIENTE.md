# Estado de cuenta de movimientos monetarios por cliente

## Alcance
Primera entrega orientada exclusivamente a facturas de servicios. El estado de cuenta es una vista financiera unificada, no una segunda fuente de verdad de pagos ni de devoluciones.

## Fuentes de verdad
- `Pago`: dinero efectivamente recibido.
- `DistribucionPago`: aplicación del pago a facturas; no es una entrada monetaria adicional.
- `DevolucionPago`: obligación de devolver importes recibidos.
- `EntregaDevolucion`: salida de dinero efectivamente ejecutada.
- `MovimientoMonetarioCliente`: ciclo de vida de operaciones pendientes/manuales. Una entrada requiere factura de servicios como justificación y, al confirmarse, debe enlazarse con el pago económico definitivo.

## Restricción del circuito
Los pagos nuevos del estado de cuenta de servicios solo se distribuyen entre facturas de servicios. No se mezclan facturas generales y facturas de servicios dentro de una misma operación.

## Reglas funcionales
- Las operaciones pendientes no vencen automáticamente.
- Se conserva fecha efectiva, fecha prevista y fecha de registro.
- Las entradas requieren factura de servicios; todo movimiento exige justificación.
- Importes positivos, moneda explícita y cliente explícito.
- Las operaciones confirmadas no se editan silenciosamente.
- Rechazos y anulaciones requieren autorización, motivo y auditoría.
- Los movimientos pendientes no alteran el saldo monetario confirmado.
- Los pagos y distribuciones no se duplican en la vista unificada.

## Permisos
Se registran en el catálogo existente:
- clientes.movimientos.ver
- clientes.movimientos.crear
- clientes.movimientos.editar
- clientes.movimientos.confirmar
- clientes.movimientos.rechazar
- clientes.movimientos.anular
- clientes.movimientos.revertir
- clientes.movimientos.auditoria
- clientes.movimientos.exportar

La migración registra los códigos, pero la asignación efectiva a grupos debe hacerse mediante la administración de permisos ya existente.

## Migración
La migración es aditiva: crea una entidad nueva e índices y registra permisos. No modifica pagos, distribuciones, facturas, saldos ni datos históricos. El downgrade está bloqueado para evitar borrar historial financiero.

## Estado de implementación

La primera consulta de solo lectura está expuesta en:

- `GET /api/v1/clientes/{id_cliente}/estado-cuenta/servicios`
- Filtros: `fecha_desde`, `fecha_hasta`, `id_moneda` y `situacion` (`PENDIENTE`, `PARCIAL`, `PAGADA`).
- Devuelve resumen por moneda, obligaciones documentales de servicios, pagos con sus distribuciones/devoluciones y movimientos monetarios asociados.
- Las prefacturas convertidas se representan como una sola obligación financiera; la factura definitiva se muestra como documento vigente relacionado.
- Los movimientos pendientes se muestran para seguimiento, pero no se suman a los importes cobrados ni reducen saldos.

Esta entrega no implementa todavía la captura, confirmación, rechazo o anulación de movimientos; exportación/impresión; interfaz; ni vencimientos y antigüedad de saldos. Las facturas sin vencimiento configurado deben permanecer como `SIN_VENCIMIENTO`; no se asigna un plazo automático. La fecha de vencimiento y las condiciones de pago requieren un diseño de datos y una migración aditiva independiente.
