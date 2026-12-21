# Arquitectura de facturación de servicios: oferta, prefactura y factura

- **Estado:** reglas funcionales aprobadas; diseño técnico pendiente.
- **Rama:** `pre-contabilidad`.
- **Ámbito:** facturación y pagos de servicios.
- **Fecha:** 2026-12-20.
- **Relación:** complementa `LOGICA_PAGOS_SERVICIOS.md` y prevalece sobre sus definiciones anteriores de prefactura cuando exista contradicción.
- **Alcance de este documento:** formaliza decisiones funcionales. No autoriza cambios de código, migraciones, ETL ni operaciones sobre bases de datos reales.

## 1. Decisión fundamental

La prefactura es un documento de facturación real con efectos económicos. No es un borrador, una oferta, una simple solicitud de pago ni una factura pendiente de aprobación.

Una prefactura puede emitirse mientras el servicio o la parte de trabajo que representa todavía está en ejecución. Desde su emisión puede recibir pagos y debe participar en el circuito financiero de servicios con las mismas capacidades esenciales que una factura.

La prefactura debe convertirse obligatoriamente en factura definitiva cuando se complete el servicio o la parte de trabajo que documenta. No puede permanecer indefinidamente como prefactura una vez cumplida esa condición.

La conversión es un cambio de condición documental, no una nueva operación económica. No debe generar un segundo cobro, duplicar pagos ni perder movimientos existentes.

## 2. Conceptos y diferencias

### 2.1. Oferta

Documento comercial que presenta al cliente una propuesta de servicio, alcance, partidas y precio.

- No representa por sí misma una cuenta por cobrar.
- No admite pagos ni distribuciones.
- Puede aceptarse, rechazarse o quedar pendiente.
- Una oferta aceptada puede originar una factura o una prefactura, según la situación real del trabajo.
- La oferta confirmada debe conservarse como antecedente y no confundirse con el documento de facturación generado.

### 2.2. Prefactura

Documento de facturación emitido antes de concluir el servicio o la parte de trabajo que representa.

Debe tener, como mínimo, el mismo comportamiento financiero que una factura:

- Identidad y numeración propias.
- Cliente, moneda, fecha, descripción, importe y partidas.
- Pagos parciales o totales.
- Distribuciones de pagos.
- Saldo pendiente y estado financiero calculable.
- Devoluciones y entregas de devolución.
- Anulación conforme a las mismas reglas de integridad y auditoría que las facturas.
- Historial documental y financiero.
- Presencia en las consultas, vistas de detalle y listados del circuito de pagos de servicios.

La prefactura no se convierte automáticamente en factura por estar pagada. La condición que obliga a convertirla es la conclusión del trabajo que documenta.

### 2.3. Factura definitiva

Documento que representa la facturación definitiva del trabajo concluido. Mantiene las capacidades financieras de la prefactura y conserva la continuidad documental y económica con ella cuando provenga de una conversión.

Una factura puede originarse directamente desde una oferta aceptada cuando el trabajo ya está concluido y no se necesita una prefactura.

## 3. Flujos permitidos

### 3.1. Trabajo concluido antes de facturar

`Oferta aceptada → Factura definitiva`

No es obligatorio crear una prefactura intermedia.

### 3.2. Facturación durante la ejecución

`Oferta aceptada → Prefactura → Pagos durante la ejecución → Conclusión del trabajo → Factura definitiva`

La prefactura es válida y operativa mientras el trabajo está en ejecución. Su conversión no depende de que tenga saldo cero.

### 3.3. Trabajo concluido por partes

Cuando una prefactura cubra varias partes de trabajo y solo una de ellas haya concluido, se permite convertir únicamente el importe correspondiente a la parte concluida.

El resultado funcional debe separar:

- La parte concluida, representada por una factura definitiva.
- La parte todavía no concluida, que permanece como prefactura.

La separación debe conservar la suma de los importes originales y no duplicar ni perder pagos, aplicaciones, devoluciones o saldos. La asignación de pagos y aplicaciones entre la factura definitiva y la prefactura residual deberá ser explícita, verificable y auditable; no se debe inventar una distribución automática que altere el destino económico de un pago.

La operación completa de división y conversión deberá ser atómica. Si falla cualquier paso, no puede quedar creada solo una parte del resultado.

## 4. Reglas de pagos y saldos

1. Las prefacturas son destinos válidos para pagos de servicios desde su emisión.
2. Los pagos pueden ser parciales o totales.
3. Un pago puede distribuirse entre prefacturas y facturas definitivas del circuito de servicios, siempre que se cumplan las reglas generales de cliente, moneda, saldo, ámbito e integridad.
4. Las distribuciones deben identificar el documento destinatario y el importe aplicado.
5. Los estados financieros (pendiente, parcialmente pagada y pagada) son independientes del tipo documental (prefactura o factura).
6. Una prefactura pagada puede seguir siendo prefactura mientras el trabajo no haya concluido.
7. La conversión no reinicia el saldo ni modifica el total económico pendiente.
8. La conversión no crea un pago, una aplicación, una devolución ni un cobro nuevo.
9. Las devoluciones parciales o totales y sus entregas conservan su vínculo con el movimiento económico original.
10. No se permite eliminar ni sobrescribir el historial de pagos, aplicaciones, devoluciones, anulaciones o intentos de entrega.

## 5. Conversión obligatoria

La conversión se activa cuando el trabajo documentado por la prefactura se declara concluido. La aplicación debe impedir que una prefactura concluida permanezca indefinidamente sin convertirse.

La conversión debe:

- Identificar la prefactura de origen.
- Registrar fecha, usuario responsable y motivo/alcance de la conversión.
- Generar o establecer la factura definitiva correspondiente.
- Conservar la relación entre ambos documentos.
- Mantener partidas, cantidades, precios, ajustes, moneda e importes del trabajo convertido.
- Conservar el historial de pagos, distribuciones, devoluciones y saldo.
- Evitar que los mismos importes aparezcan dos veces en los acumulados de la etapa o del proyecto.
- Ser idempotente: repetir la solicitud no puede crear otra factura ni duplicar movimientos.
- Protegerse ante concurrencia y fallos parciales mediante una transacción atómica y restricciones persistentes adecuadas.

La identidad técnica y la numeración final (transformar el mismo registro o crear una factura vinculada) quedan sujetas al diseño de datos y a la validación de los requisitos legales de numeración. Cualquiera de las alternativas debe satisfacer todos los invariantes anteriores. No se debe decidir esa implementación por conveniencia aislada.

## 6. Relación con la oferta y trazabilidad

Debe poder reconstruirse la cadena documental:

`Oferta → Prefactura → Factura definitiva`

o bien:

`Oferta → Factura definitiva`

En conversiones parciales, la trazabilidad debe permitir identificar la prefactura original, la factura de la parte concluida y la prefactura residual, así como las partidas y movimientos financieros que corresponden a cada una.

La oferta confirmada se conserva como antecedente comercial. No debe sumarse simultáneamente con los documentos de facturación que derivan de ella al calcular importes facturados o comprometidos.

## 7. Invariantes de importes y acumulados

- El importe de la factura definitiva más el importe de la prefactura residual debe ser igual al importe de la prefactura antes de una conversión parcial, salvo ajustes documentados y autorizados.
- La suma de aplicaciones válidas después de la conversión debe ser igual a la suma anterior; solo puede cambiar su asignación entre documentos cuando la conversión parcial lo requiera y exista trazabilidad de esa reasignación.
- Las devoluciones ejecutadas y pendientes no pueden duplicarse ni superar los importes que corresponda devolver.
- La conversión no puede aumentar ni reducir por sí misma el total facturado.
- Los acumulados de etapa/proyecto deben contabilizar una sola vez el valor económico vigente. Oferta, prefactura y factura vinculadas no son tres operaciones económicas independientes.
- Los importes se conservan con precisión de dos decimales.

## 8. Reglas que quedan sin efecto

Esta decisión sustituye expresamente las definiciones anteriores de `LOGICA_PAGOS_SERVICIOS.md` que establecían que:

- Las prefacturas no eran elegibles para recibir pagos.
- La prefactura era solo un documento previo sin efectos financieros.
- Los pagos de servicios solo podían aplicarse a facturas definitivas.

Desde esta decisión, las prefacturas sí son documentos elegibles para recibir pagos y sus aplicaciones forman parte del circuito financiero de servicios. La prohibición de anticipos no aplicados se mantiene: todo pago debe aplicarse a una prefactura o factura elegible, y no puede quedar dinero disponible sin aplicación.

## 9. Diseño técnico pendiente

Antes de modificar el código se debe investigar y especificar:

1. Modelo de datos actual de facturas, prefacturas, pagos, aplicaciones, devoluciones, tareas, certificaciones y ofertas.
2. Si el campo `tipo` actual permite separar el tipo documental del estado financiero sin ambigüedades.
3. Qué significa actualmente `estado` en `factura_servicio` y cómo se combina con el estado de pago.
4. Estrategia de identidad y numeración al convertir.
5. Relaciones persistentes entre oferta, prefactura, factura definitiva y prefactura residual.
6. Algoritmo de división de partidas e importes en conversiones parciales.
7. Reasignación explícita de aplicaciones de pagos sin crear ni perder movimientos.
8. Tratamiento de devoluciones iniciadas, parciales, ejecutadas o fallidas durante una conversión.
9. Bloqueos, idempotencia, restricciones únicas y atomicidad ante concurrencia.
10. Cálculo de importes de etapa/proyecto sin doble contabilización.
11. Compatibilidad de backend, API, permisos, frontend, listados, detalles e informes.
12. Plan de pruebas automatizadas con datos sintéticos y resultados persistidos.

No se deben ejecutar migraciones, ETL, escrituras sobre bases reales ni cambios funcionales hasta completar ese diseño y aprobar el plan de implementación.

## 10. Pruebas de aceptación funcional

- **FS-DOC-01:** una oferta aceptada con trabajo concluido puede originar factura directa.
- **FS-DOC-02:** una oferta aceptada con trabajo en ejecución puede originar prefactura.
- **FS-DOC-03:** una prefactura admite un pago parcial.
- **FS-DOC-04:** una prefactura admite varios pagos y distribuciones válidas.
- **FS-DOC-05:** una prefactura totalmente pagada permanece como prefactura mientras el trabajo no concluya.
- **FS-DOC-06:** al concluir el trabajo, la prefactura se convierte obligatoriamente en factura.
- **FS-DOC-07:** convertir no duplica pagos, aplicaciones, devoluciones ni cobros.
- **FS-DOC-08:** una conversión repetida no crea una segunda factura.
- **FS-DOC-09:** una conversión concurrente produce un único resultado válido.
- **FS-DOC-10:** una conversión parcial crea factura por la parte concluida y prefactura residual por la parte pendiente.
- **FS-DOC-11:** la división conserva el importe total y la suma de aplicaciones, con reasignaciones explícitas y auditables.
- **FS-DOC-12:** si falla la conversión parcial, se revierte toda la operación.
- **FS-DOC-13:** pagos y devoluciones anteriores siguen consultables después de la conversión.
- **FS-DOC-14:** oferta, prefactura y factura vinculadas no duplican los acumulados de etapa/proyecto.
- **FS-DOC-15:** la trazabilidad permite reconstruir el origen y todas las conversiones.

## 11. Criterio de cierre

La arquitectura se considerará correctamente implementada cuando los flujos directos, las prefacturas con pagos, las conversiones completas y parciales, la conservación de movimientos, la idempotencia, la concurrencia, la trazabilidad y los acumulados superen las pruebas de aceptación. La documentación por sí sola no implica que la funcionalidad esté implementada.
