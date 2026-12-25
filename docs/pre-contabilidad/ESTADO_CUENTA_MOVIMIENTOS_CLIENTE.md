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

La consulta cuenta con interfaz en el perfil del cliente y en el módulo Estado financiero. Permite filtrar por fechas, moneda, situación financiera y antigüedad; configurar los tres límites de los tramos; exportar los datos a CSV e imprimir o guardar como PDF desde el navegador. La interfaz señala visualmente cuando existen saldos vencidos. La captura, confirmación, rechazo o anulación de movimientos monetarios continúa siendo un flujo separado.


## Vencimientos y antigüedad de saldos de servicios

La configuración de pago queda definida en dos niveles:

- `clientes.plazo_pago_dias`: plazo predeterminado en días para nuevas facturas de servicios. Debe ser mayor que cero; NULL significa que el cliente no tiene plazo predeterminado.
- `factura_servicio.fecha_vencimiento`: fecha concreta que prevalece sobre cualquier plazo.
- `factura_servicio.plazo_pago_dias`: copia del plazo aplicado al emitir la factura, para que un cambio posterior en la ficha del cliente no altere documentos ya emitidos.

Al emitir una factura o prefactura, el sistema toma el plazo indicado en el documento si se proporciona; en caso contrario, copia el plazo predeterminado del cliente. Si no hay fecha concreta ni plazo, el documento queda sin vencimiento. La conversión de prefactura a factura definitiva conserva ambos valores y la obligación financiera original.

La antigüedad se calcula con una fecha de corte consultable y solo sobre saldos pendientes:

- `NO_VENCIDO`: vence en la fecha de corte o después.
- `1_30`, `31_60`, `61_90`, `MAS_90`: días transcurridos desde el vencimiento.
- `SIN_VENCIMIENTO`: no existe fecha ni plazo.
- `SALDADA`: saldo pendiente igual o menor que cero.

El resumen por moneda incorpora saldo vencido y desglose por tramo. Los documentos sin vencimiento no generan alertas ni entran en los tramos de antigüedad.

La migración `vencimientos_facturas_servicio_20261225` es aditiva. No asigna vencimientos retroactivos a documentos existentes: sus nuevos campos quedan NULL hasta que se establezcan explícitamente.


Los límites de antigüedad pueden configurarse en cada consulta mediante `dias_tramo_1`, `dias_tramo_2` y `dias_tramo_3`. Deben ser enteros positivos y estrictamente crecientes. Los códigos de tramo son ordinales (`TRAMO_1`, `TRAMO_2`, `TRAMO_3`, `MAS_3`) para que no se interpreten erróneamente como rangos fijos cuando se personalizan los límites.


## Interfaz y exportación

La pantalla `/clientes/{id}/estado-cuenta-servicios` presenta el resumen por moneda, documentos, vencimientos, pagos y movimientos monetarios. Incluye filtros por período, fecha de corte, moneda, situación y tramo. Los límites de antigüedad son configurables para cada consulta y se validan como valores positivos y crecientes.

La exportación CSV incluye resumen, documentos, pagos y movimientos. La opción de impresión utiliza el diálogo del navegador y permite guardar el estado de cuenta como PDF.


## Mejoras de consulta del apartado 3.4

La consulta admite `tipo_movimiento=ENTRADA|SALIDA`, aplicado exclusivamente a los movimientos monetarios; no altera el conjunto de facturas ni pagos. El resumen por moneda incluye `total_rectificado`, calculado como diferencia neta (importe original menos importe vigente). Un resultado positivo representa una disminución neta; uno negativo, un aumento neto. Para prefacturas convertidas, el cálculo del importe vigente considera las rectificaciones registradas sobre la prefactura y sobre su factura definitiva, sin crear una segunda obligación.

El detalle de cada movimiento expone fechas, referencia, justificante, origen/destino, vínculos con factura/pago, medio de pago, clave de idempotencia y responsables/fechas de confirmación o rechazo. Para movimientos pendientes se muestra su antigüedad en días desde la creación; esta información es orientativa y no provoca caducidad ni modifica saldos.

### Pendientes de cierre

La entidad actual no conserva datos propios de quién anuló un movimiento, cuándo lo hizo ni el motivo de anulación, y tampoco presenta un historial append-only de cada transición. Por tanto, el detalle ampliado no equivale todavía a trazabilidad completa del ciclo de vida. También queda pendiente verificar la asignación efectiva de los permisos a grupos/roles. Estos puntos no se consideran resueltos por el filtro ni por la ampliación de la consulta.
