# Inventario del circuito económico de compra y venta

## Alcance
Análisis estático de la rama de integración. No se ejecutan pruebas ni migraciones. Se excluyen RRHH, nóminas y liquidaciones de personal.

## Componentes revisados
- `backend/src/models/contrato.py`: Contrato (cliente y moneda), Factura (contrato, monto, pago_actual, tipo y estado), VentaEfectivo (dependencia, slip, cajero, monto; sin cliente ni moneda explícitos en este modelo).
- `backend/src/models/venta.py` y `compra.py`: Ventas y Compra tienen cliente, total y estados PENDIENTE, COMPLETADA, ANULADA. No equivalen por sí solos a pagos ni a facturas.
- `backend/src/services/venta_service.py` y `compra_service.py`: crean detalles y calculan totales; gestionan estados y borrado. Revisar la conexión efectiva con facturación y pagos antes de asumir que completar equivale a cobrar.
- `backend/src/services/contrato_service.py`: gestión de contratos, suplementos y mapeo de facturas.
- `backend/src/models/pago.py`: Pago, FacturaCobro, DistribucionPago, DevolucionPago, ReversionDistribucionPago y EntregaDevolucion.
- `backend/src/services/pago_service.py`: resuelve facturas comerciales y de servicios; consulta pendientes por cliente y moneda, calcula aplicaciones netas y contempla rectificación.
- `backend/src/models/movimiento_monetario_cliente.py` y servicio homónimo: movimientos pendientes y confirmados; la entrada exige factura de servicio y la salida se vincula a pago.
- `backend/src/services/estado_cuenta_servicios_service.py`: proyección limitada a documentos de servicios y movimientos; no incluye aún el circuito comercial.

## Hallazgos
1. El motor de pagos ya admite obligaciones de Factura y FacturaServicio mediante FacturaCobro. No crear un segundo motor de pagos.
2. El estado de cuenta actual consulta servicios, no facturación comercial. Debe evolucionar a una consulta general por cliente, con origen y moneda.
3. Los movimientos monetarios están ligados a FacturaServicio para entradas. Generalizar el vínculo hacia la obligación cobrable y revisar las restricciones y la compatibilidad de datos.
4. El pago, su distribución y la entrega de una devolución son hechos distintos. Mostrar sus vínculos sin contabilizar dos veces el mismo dinero.
5. VentaEfectivo no muestra cliente ni moneda explícitos en el modelo revisado: verificar su flujo de emisión y si corresponde a una factura o a venta anónima antes de incorporarla a una cuenta individual.
6. Compra y Ventas referencian clientes en los modelos revisados. No inferir automáticamente que Compra representa una cuenta por pagar a proveedor; confirmar su semántica y relaciones reales. No compensar saldos automáticamente.
7. Factura comercial utiliza contrato para cliente y moneda. El servicio de pagos filtra facturas activas de tipo FACTURA. Revisar las reglas de prefactura comercial antes de extenderlas: el modelo comenta un flujo distinto al acordado para servicios.

## Reglas transversales
- Pago del mismo cliente y moneda; referencia única e idempotencia.
- Confirmar entrada crea Pago y distribución; confirmar salida crea devolución correspondiente, con trazabilidad y sin duplicados.
- Pendientes, rechazados y anulados no alteran saldos confirmados.
- No sumar monedas distintas ni duplicar factura, pago y distribución.
- Sin vencimiento automático si no existe fecha ni condición configurada.
- No crear anticipos ni saldo disponible por exceso; tratar el exceso como pago indebido.

## Pendientes de inventario
- Localizar y revisar las rutas comerciales y de pagos, permisos efectivos y pantallas de compra, venta, facturación y caja.
- Seguir emisión, aprobación, anulación y rectificación de factura comercial hasta creación de FacturaCobro.
- Seguir venta al contado desde frontend hasta registro de cobro, incluyendo identidad del cliente, moneda y relación documental.
- Determinar si Compra corresponde a adquisición a proveedor o a otra operación en la interfaz; separar cuentas por pagar de cuentas por cobrar.
- Revisar DTO y permisos de movimientos, y trazabilidad de devoluciones y entregas en el estado de cuenta.
- No se ha certificado cobertura completa de rutas ni frontend; no se ejecutaron pruebas.

## Secuencia de trabajo
1. Inventario comercial (este documento; completar pendientes antes de implementar).
2. Unificar obligaciones sin duplicar registros.
3. Estado de cuenta general de cliente.
4. Generalizar movimientos monetarios.
5. Integrar frontend.
6. Actualizar documentación funcional y técnica.
7. Validación y pruebas aplazadas por indicación del usuario.
