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
Esta primera base de esquema no completa por sí sola el flujo de confirmación, la consulta unificada, las exportaciones ni la interfaz. Esos pasos requieren sus servicios, endpoints, controles de permisos y pruebas.
