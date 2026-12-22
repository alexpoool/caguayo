# Reglas funcionales de facturación de servicios: oferta, prefactura y factura

- **Estado:** reglas funcionales aprobadas.
- **Rama de trabajo:** `pre-contabilidad`.
- **Fecha de consolidación:** 2026-12-20.
- **Ámbito:** ofertas y documentos de facturación de servicios; pagos, distribuciones, devoluciones y acumulados relacionados.
- **Precedencia:** este documento consolida las decisiones aprobadas en la conversación y sustituye las reglas anteriores incompatibles de este archivo o de `LOGICA_PAGOS_SERVICIOS.md`.
- **Nota:** la aprobación funcional no equivale a que la implementación esté terminada ni autoriza operaciones sobre bases de datos reales.

## 1. Principios

1. La oferta es el origen comercial y la plantilla documental; no es una cuenta por cobrar.
2. La prefactura es un documento emitido con efectos económicos y puede recibir pagos.
3. La factura definitiva es un documento independiente de la prefactura cuando se produce una conversión.
4. El estado documental y la situación financiera son dimensiones distintas.
5. La conversión es una transición documental, no una nueva operación económica.
6. Ningún documento emitido ni movimiento financiero se elimina o altera silenciosamente.
7. Los importes se conservan con precisión de dos decimales y los acumulados no duplican una misma operación.

## 2. Oferta como origen de facturación

Una oferta aceptada puede generar:
- una prefactura completa si el trabajo continúa en ejecución; o
- una factura definitiva completa si el trabajo ya concluyó.

También se permite crear prefacturas o facturas sin una oferta previa.

Al generar el documento se copia una instantánea de los datos comerciales de la versión aprobada: cliente, proyecto/etapa, moneda, descripción, observaciones, partidas, cantidades, precios, ajustes, descuentos e importes. El documento generado es independiente. Los cambios posteriores en la oferta nunca modifican documentos derivados.

La oferta original se conserva como antecedente histórico y mantiene una relación navegable con el documento generado.

## 3. Regla de facturación completa: sin parciales

Una oferta aceptada puede originar **un solo documento de facturación**, que será una prefactura o una factura directa, por el importe completo de la versión aprobada.

Queda prohibido:
- generar varias prefacturas o facturas a partir de una misma oferta;
- facturar solo una parte del importe ofertado;
- convertir parcialmente una prefactura;
- crear una prefactura residual después de una conversión;
- dividir partidas o importes de una oferta para producir documentos derivados parciales.

La regla se protege en backend y base de datos, no solo en la interfaz.

Si el importe o las condiciones cambian antes de facturar, se crea una nueva versión de la oferta y se somete a una nueva aprobación. No se modifica una oferta aceptada en el lugar. Si ya existe un documento derivado, la oferta no se altera retroactivamente ni se utiliza para producir otro documento.

## 4. Estados documentales

### 4.1. Oferta

- **Borrador:** en preparación; editable conforme a permisos.
- **Pendiente de aceptación:** presentada al cliente.
- **Aceptada:** aprobada; no editable directamente y habilitada para generar un único documento completo.
- **Rechazada:** no puede facturarse; se registra usuario, fecha y motivo.
- **Cancelada:** cerrada mediante operación formal, sin borrar la oferta ni sus documentos derivados.

Una oferta rechazada o cancelada no se reactiva para facturar. Para condiciones nuevas se crea otra oferta o versión según corresponda.

### 4.2. Prefactura

- **En preparación:** todavía no emitida y sin obligación cobrable.
- **Emitida:** documento con numeración propia y obligación cobrable; admite pagos, distribuciones y devoluciones según las reglas financieras.
- **Convertida:** conserva su identidad e historial y queda vinculada a una factura definitiva independiente.
- **Cancelada:** resultado de una operación formal y auditable; no equivale a borrar.

### 4.3. Factura definitiva

- **En preparación:** todavía no emitida y sin obligación cobrable.
- **Emitida:** documento definitivo con numeración propia.
- **Anulada:** resultado de una operación formal y auditable; no equivale a borrar.

Los nombres concretos de los valores almacenados se normalizarán en el diseño técnico, conservando compatibilidad histórica durante la migración.

## 5. Emisión y conversión

### 5.1. Emisión desde oferta

La operación debe validar que la oferta:
- existe y pertenece al ámbito autorizado;
- está aceptada;
- no está rechazada ni cancelada;
- no tiene ya una prefactura o factura derivada;
- tiene una versión aprobada y partidas coherentes.

La emisión copia la versión exacta aprobada y registra actor, fecha, operación y referencia a esa versión.

### 5.2. Emisión directa

Si el trabajo ya concluyó, la oferta aceptada puede originar directamente una factura definitiva. No se exige prefactura intermedia.

### 5.3. Conversión de prefactura

La conversión solo se permite cuando el trabajo documentado está concluido y esa conclusión se ha registrado explícitamente.

La conversión:
- crea una factura definitiva nueva, con identidad y numeración propias;
- conserva la prefactura original y la marca como convertida;
- establece una relación permanente prefactura → factura;
- conserva partidas, cantidades, precios, ajustes, moneda e importe total;
- no crea ni duplica pagos, distribuciones, devoluciones, reversiones ni obligaciones;
- conserva el saldo y la historia financiera;
- no depende de que la prefactura esté pagada;
- es atómica, idempotente y protegida ante concurrencia.

No se permite conversión parcial ni prefactura residual.

## 6. Conclusión del trabajo

El pago no demuestra que el trabajo haya concluido. La fecha de entrega, el estado general del proyecto o el indicador de etapa pagada tampoco se usarán como prueba automática sin una semántica confirmada.

Debe existir una operación explícita para marcar como concluido el trabajo cubierto por la prefactura. Registrará, como mínimo:
- documento afectado;
- usuario responsable;
- fecha y hora;
- motivo, evidencia o referencia justificativa.

La conversión exige esa constancia. La operación debe impedir que se marque como concluido un documento incorrecto, cancelado o que no sea una prefactura emitida.

## 7. Pagos, distribuciones y devoluciones

1. Una prefactura emitida es destino válido para pagos.
2. Puede recibir pagos parciales o totales.
3. El pago total no la convierte automáticamente en factura.
4. La factura definitiva convertida consulta la misma obligación financiera y los mismos movimientos de su prefactura de origen.
5. Los movimientos no se copian ni se reasignan por el solo hecho de convertir.
6. Las devoluciones y reversiones mantienen su relación con los pagos y distribuciones originales.
7. No se admiten nuevos cobros sobre documentos cancelados o anulados.
8. La consulta y resolución de devoluciones/reversiones históricas debe seguir disponible aunque el documento haya sido cancelado o anulado.
9. La fuente de verdad financiera son los pagos, distribuciones, reversiones y entregas de devolución; cualquier campo acumulado como `pagado` es una proyección y debe reconciliarse.
10. No se permite dinero recibido sin aplicación válida a una obligación elegible, de acuerdo con las reglas generales del circuito.

## 8. Estado financiero

La situación financiera se calcula independientemente del estado documental. Como mínimo se distinguen:
- Sin pagos.
- Parcialmente pagado.
- Pagado.
- Con devolución parcial.
- Con devolución total.

El saldo se deriva de los movimientos válidos y sus reversiones/devoluciones; no es una etiqueta editable. Una prefactura convertida puede seguir parcialmente pagada o pagada. Convertir no modifica su situación financiera.

## 9. Cancelación, anulación y correcciones

- Cancelar o anular nunca significa eliminar físicamente.
- Las ofertas pueden cancelarse conservando los documentos derivados.
- Una prefactura emitida requiere una operación formal que evalúe pagos, distribuciones, devoluciones pendientes y saldo.
- Una factura emitida no se elimina ni se edita silenciosamente; se corrige o anula mediante una operación formal.
- Los importes solo podrán quedar disponibles para una nueva operación cuando los efectos económicos estén resueltos y exista autorización.
- Toda operación registra actor, fecha, motivo, documentos afectados y consecuencias financieras.
- Los movimientos históricos siguen consultables y las devoluciones/reversiones no se bloquean por el estado documental.

## 10. Versionado y trazabilidad

Una oferta mantiene identidad permanente y versiones inmutables. Una oferta aceptada no se modifica directamente: las nuevas condiciones crean una versión que requiere nueva aprobación. El documento generado referencia exactamente la versión aprobada utilizada.

La auditoría documental debe permitir reconstruir quién hizo qué, cuándo, por qué y sobre qué datos. Como mínimo registra:
- entidad y documento afectados;
- versión;
- tipo de evento;
- usuario responsable;
- fecha y hora;
- motivo;
- datos anteriores y posteriores o una instantánea suficiente para reconstruir el cambio.

Los eventos de auditoría son append-only y deben estar protegidos contra modificación y eliminación.

## 11. Relaciones documentales y navegación

Flujos permitidos:
- `Oferta aceptada → Factura definitiva`.
- `Oferta aceptada → Prefactura emitida → Factura definitiva`.
- `Prefactura sin oferta → Factura definitiva`.
- `Factura directa sin oferta`.

Desde cualquier documento debe poder consultarse el origen, la versión de oferta, los documentos relacionados, los movimientos financieros y la auditoría. Las relaciones no se pierden al cancelar o anular.

## 12. Acumulados

Deben distinguirse:
- valor ofertado;
- importe prefacturado;
- importe facturado;
- importe cobrado;
- importe devuelto;
- saldo pendiente.

Oferta, prefactura y factura de una misma cadena son estados/documentos de una sola operación económica, no importes que deban sumarse entre sí. La conversión no incrementa el total facturado ni crea un segundo cobro. Los informes deben definir explícitamente qué dimensión presentan y evitar doble contabilización por relaciones documentales.

## 13. Detalle de documentos

El detalle de oferta, prefactura y factura debe presentar, según corresponda:
- datos comerciales y partidas;
- estado documental y versión;
- origen y documentos relacionados;
- fechas, responsables y motivos;
- importe, moneda y situación financiera;
- pagos, distribuciones, devoluciones, entregas y reversiones;
- conversiones, cancelaciones y anulaciones;
- historial de auditoría.

## 14. Pruebas de aceptación

- **DOC-01:** oferta aceptada con trabajo concluido genera factura directa completa.
- **DOC-02:** oferta aceptada con trabajo en ejecución genera una prefactura completa.
- **DOC-03:** una oferta no puede generar un segundo documento derivado.
- **DOC-04:** una solicitud repetida de emisión no duplica documentos.
- **DOC-05:** dos emisiones concurrentes producen como máximo un documento.
- **DOC-06:** una oferta rechazada o cancelada no puede facturarse.
- **DOC-07:** cambios en la oferta no alteran el documento generado.
- **DOC-08:** una oferta aceptada solo cambia mediante nueva versión y aprobación.
- **DOC-09:** una prefactura emitida admite pagos parciales y totales.
- **DOC-10:** una prefactura totalmente pagada no se convierte automáticamente.
- **DOC-11:** la conversión exige conclusión explícita del trabajo.
- **DOC-12:** la conversión crea factura independiente con numeración propia.
- **DOC-13:** convertir no duplica obligación, pagos, distribuciones, devoluciones ni reversiones.
- **DOC-14:** la conversión repetida o concurrente no crea otra factura.
- **DOC-15:** los saldos y acumulados se conservan sin doble contabilización.
- **DOC-16:** cancelar/anular no borra documentos ni bloquea la resolución de movimientos históricos.
- **DOC-17:** la auditoría permite reconstruir cambios y operaciones.
- **DOC-18:** el detalle permite navegar la cadena documental y financiera completa.

## 15. Criterio de cierre

La implementación solo se considera completa cuando backend, base de datos, API, frontend, informes y pruebas respetan estas reglas. La actualización documental no implica que el comportamiento ya esté implementado.
