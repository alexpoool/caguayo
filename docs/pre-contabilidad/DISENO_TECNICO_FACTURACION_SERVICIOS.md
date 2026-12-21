# Diseño técnico de facturación de servicios

- **Estado:** diseño técnico de referencia para implementación.
- **Rama:** `pre-contabilidad`.
- **Documento funcional rector:** [Reglas funcionales de facturación](ARQUITECTURA_FACTURACION_SERVICIOS.md).
- **Alcance:** diseño de datos, integridad, servicios, migración y pruebas.
- **Restricción operativa:** no aplicar migraciones ni ejecutar escrituras en bases de datos reales como parte de este diseño.

## 1. Estado del código inspeccionado

La rama contiene los modelos `Oferta`, `ItemOferta`, `FacturaServicio` e `ItemFacturaServicio`, además de `FacturaCobro`, `Pago`, `DistribucionPago`, `DevolucionPago`, `ReversionDistribucionPago` y `EntregaDevolucion`.

La tabla `factura_servicio` representa actualmente prefacturas y facturas mediante el campo `tipo`. La aprobación de prefactura existente muta el registro original, por lo que no satisface la decisión de crear dos identidades documentales independientes en la conversión.

La oferta y sus partidas no tienen un versionado inmutable completo ni una relación persistente que garantice una sola emisión. Las rutas de actualización/eliminación y los servicios de pagos requieren revisión para impedir alteraciones silenciosas y permitir resolver devoluciones históricas.

La prueba `backend/tests/test_prefacturas_factura.py` corresponde al flujo de facturas de tienda (`factura`), no demuestra por sí sola el cumplimiento del flujo de `factura_servicio`. No se debe confundir ambos dominios.

## 2. Decisiones de arquitectura

### 2.1. Reutilización

Se reutilizan los modelos y servicios financieros existentes. No se crea un segundo sistema de pagos para prefacturas.

### 2.2. Versionado de ofertas

Crear una identidad estable de oferta y tablas de versión:
- `oferta_version`: oferta, número de versión, estado, datos comerciales completos, importe, usuario/fecha de creación, usuario/fecha de aceptación y motivo.
- `items_oferta_version`: instantánea de partidas de esa versión, incluyendo concepto, unidad, cantidad, precio, ajustes y referencias opcionales a tareas.

La versión aceptada es inmutable. `Oferta` puede conservar campos de compatibilidad/lectura durante la transición, pero la fuente canónica de la instantánea será la versión. No se debe hacer backfill suponiendo datos no presentes.

### 2.3. Documentos independientes

Ampliar `factura_servicio` con relaciones opcionales:
- `id_oferta`: oferta de origen en emisión directa o prefactura;
- `id_oferta_version`: versión exacta utilizada;
- `id_prefactura_origen`: prefactura de la que deriva una factura definitiva.

Restricciones:
- índice único parcial sobre `id_oferta` no nulo: una sola prefactura o factura directa por oferta;
- índice único parcial sobre `id_prefactura_origen` no nulo: una sola factura definitiva por prefactura;
- FK autorreferente de `id_prefactura_origen` a `factura_servicio.id_factura_servicio`;
- checks que impidan que un documento sea simultáneamente prefactura y factura derivada;
- validación de tipo/estado y de la pertenencia de la prefactura origen.

La prefactura conserva su fila, código y partidas; pasa a estado documental CONVERTIDA. La factura definitiva es una nueva fila con su propio código, partidas copiadas y FK a la prefactura. La factura directa referencia la oferta y versión, sin prefactura origen.

La unicidad se aplica a la oferta, no a cada versión: una oferta solo puede generar un documento. Las nuevas condiciones deben resolverse antes de emitir mediante la nueva versión aprobada.

### 2.4. Obligación financiera única

Mantener `FacturaCobro` anclada al documento que originó la obligación:
- prefactura emitida: `FacturaCobro.id_factura_servicio` apunta a la prefactura;
- factura directa emitida: apunta a esa factura;
- factura convertida: no se crea una segunda obligación ni se cambia la FK original.

Implementar un resolver común que, dada una prefactura o su factura definitiva, devuelva la misma obligación cobrable. Las consultas de pagos, distribuciones, devoluciones y saldo deben usar ese resolver. La factura definitiva no debe crear ni copiar movimientos.

No introducir una tabla de obligación paralela en esta fase salvo que la inspección completa de las restricciones actuales demuestre que el anclaje propuesto no puede sostenerse.

### 2.5. Auditoría append-only

Crear tabla `auditoria_documental` con:
- id;
- tipo y clave de entidad;
- tipo de evento;
- actor;
- timestamp con zona horaria;
- motivo;
- snapshot anterior y posterior (JSONB);
- identificador de correlación/idempotencia cuando aplique.

Proteger INSERT/UPDATE/DELETE según política de base de datos. La aplicación solo inserta eventos; no debe actualizar ni borrar auditoría. Los eventos deben registrarse dentro de la misma transacción de la operación documental.

### 2.6. Conclusión del trabajo

Registrar una declaración explícita de conclusión ligada a la prefactura. La operación registra documento, actor, fecha/hora y motivo/evidencia. La conversión exige esa declaración y bloquea el documento durante la transición. No inferir conclusión a partir de pago, fecha de entrega ni `Etapa.pagada`.

## 3. Estados y transición

Mantener separado:
- `tipo`: PREFACTURA o FACTURA;
- estado documental: EN_PREPARACION, EMITIDA, CONVERTIDA, CANCELADA o ANULADA según tipo;
- estado financiero: derivado de pagos, distribuciones, reversiones y devoluciones.

Antes de renombrar valores existentes, inventariar estados históricos y todos los consumidores del campo. La migración debe traducir estados de manera explícita y reversible en datos, sin asumir que todos los registros históricos son equivalentes.

Transiciones esperadas:
- oferta: BORRADOR → PENDIENTE_ACEPTACION → ACEPTADA | RECHAZADA | CANCELADA;
- prefactura: EN_PREPARACION → EMITIDA → CONVERTIDA; desde los estados permitidos, cancelación formal;
- factura: EN_PREPARACION → EMITIDA → ANULADA.

Los nombres de constantes finales se adaptarán al estilo del proyecto, sin cambiar el significado funcional.

## 4. Operaciones transaccionales

### Emisión desde oferta
1. Iniciar transacción.
2. Bloquear oferta y versión aceptada (`SELECT ... FOR UPDATE`).
3. Validar aceptación, ausencia de documento derivado y coherencia de importes/partidas.
4. Crear documento completo y partidas como instantánea.
5. Crear obligación cobrable solo al emitir.
6. Registrar auditoría.
7. Confirmar transacción.

### Emisión de prefactura sin oferta
Crear documento completo en preparación; al emitir, crear la obligación y registrar evento.

### Conversión
1. Iniciar transacción.
2. Bloquear prefactura.
3. Validar tipo PREFACTURA, estado EMITIDA, conclusión registrada y ausencia de factura derivada.
4. Crear factura nueva y copiar partidas exactamente.
5. Marcar prefactura como CONVERTIDA y establecer FK en la factura nueva.
6. Mantener intactos cobro, pagos, distribuciones, reversiones y devoluciones.
7. Registrar auditoría en ambos documentos.
8. Confirmar transacción.

Si ya existe factura derivada, una repetición idempotente devuelve el mismo resultado; no crea otra. Restricciones únicas son la última defensa ante concurrencia.

### Cancelación/anulación
Bloquear documento y obligación; validar permisos, motivo y situación financiera. No borrar filas ni movimientos. Resolver efectos económicos y devoluciones según reglas antes de liberar importes. La consulta histórica debe seguir disponible.

## 5. Pagos y devoluciones

Separar dos responsabilidades:
- resolver la obligación y sus movimientos históricos;
- validar si el documento admite nuevos cobros.

No permitir nuevos cobros a documentos cancelados/anulados. No impedir por ese motivo consultar pagos anteriores, completar devoluciones ni registrar reversiones autorizadas. El resolver debe seguir la cadena prefactura–factura definitiva hacia la obligación original.

El saldo se calcula desde movimientos efectivos y reversiones. El campo `FacturaServicio.pagado`, si se mantiene, será una proyección actualizada transaccionalmente y reconciliable.

## 6. Acumulados

Definir consultas separadas para valor ofertado, importe prefacturado, importe facturado, cobrado, devuelto y saldo. Los informes deben excluir el documento precursor cuando ya se cuenta la factura definitiva de la misma cadena para métricas que representan operaciones únicas. No sumar oferta + prefactura + factura.

La conversión no modifica importes económicos ni genera nuevas filas financieras. Las métricas por estado documental pueden contar documentos por separado, pero deben etiquetarse como conteos documentales, no como volumen económico.

## 7. Plan de migración de datos

La migración se diseñará en dos pasos:
1. **Migración estructural aditiva:** tablas, columnas, índices, claves y restricciones inicialmente compatibles con filas existentes.
2. **Backfill controlado:** solo después de un inventario de datos de la base de pruebas/dev, con reglas deterministas y reporte de excepciones.

Inventario obligatorio antes de backfill:
- ofertas y sus estados;
- ofertas con uno o más documentos relacionados;
- prefacturas y facturas existentes;
- partidas y totales;
- obligaciones `factura_cobro`;
- pagos, distribuciones, reversiones y devoluciones;
- códigos/numeraciones;
- documentos sin partidas, inconsistentes o duplicados.

No inferir relaciones si no existe evidencia suficiente. Las filas ambiguas se reportan y se excluyen del backfill automático. La migración debe abortar de forma segura si se incumplen invariantes críticos.

Preparar backup y rollback probado en entorno no productivo. Ninguna migración se ejecutará contra una base real en esta fase.

## 8. Pruebas técnicas

- restricciones únicas con inserciones duplicadas;
- emisión idempotente y concurrente;
- conversión idempotente y concurrente;
- copia exacta de partidas y totales;
- una sola obligación cobrable;
- pagos a prefactura emitida;
- continuidad de pagos y saldo tras conversión;
- devoluciones y reversiones antes y después de conversión;
- rechazo de nuevos cobros en documentos anulados/cancelados;
- acceso histórico a movimientos tras anulación;
- versionado y rechazo de mutación de versiones aceptadas;
- auditoría append-only;
- acumulados sin doble conteo;
- migración sobre fixtures históricos sintéticos y datos de prueba anonimizados;
- regresión del circuito general de pagos.

Las pruebas que usan `DATABASE_URL` deben ejecutarse únicamente con una base aislada de pruebas. No ejecutar la suite si el destino no está verificado como test.

## 9. Orden de implementación

1. Consolidar documentación funcional y técnica.
2. Revisar el grafo Alembic y definir una única revisión sucesora válida.
3. Crear migraciones aditivas y modelos.
4. Implementar versionado y auditoría de ofertas.
5. Implementar emisión completa e idempotente.
6. Implementar obligación cobrable de prefacturas emitidas.
7. Adaptar resolver de pagos/devoluciones y consultas.
8. Implementar conversión documental a factura independiente.
9. Implementar cancelaciones/anulaciones.
10. Corregir acumulados e informes.
11. Adaptar API y frontend.
12. Ejecutar pruebas aisladas y registrar evidencias.

## 10. Riesgos y bloqueos previos a migrar

- La suite actual incluye pruebas que conectan directamente a `DATABASE_URL`; debe verificarse el aislamiento antes de ejecutar.
- La prueba existente `test_prefacturas_factura.py` cubre facturación de tienda y no debe usarse como evidencia del flujo de servicios.
- El grafo de revisiones Alembic tiene múltiples merges históricos; no crear una revisión hasta identificar todos los heads efectivos.
- El estado histórico `APROBADA` puede significar algo distinto a `EMITIDA`; requiere inventario y mapeo explícito.
- No hay señal inequívoca actual de conclusión del trabajo; la operación explícita debe incorporarse.
- No hay evidencia todavía de datos reales inspeccionados. La compatibilidad histórica no puede darse por demostrada.


## Detalles incorporados durante la implementación

- La etapa tiene el indicador explícito `trabajo_concluido`, que solo cambia mediante una operación autenticada y auditada. No se infiere la conclusión a partir de pagos, fechas o indicadores de cobro.
- La emisión de una prefactura exige que el trabajo siga en ejecución; la factura definitiva y la conversión de prefactura exigen que la etapa haya sido declarada concluida.
- Las partidas de oferta y factura conservan `id_tarea_etapa_origen` sin FK destructiva. La referencia operativa `id_tarea_etapa` admite `NULL` y usa `ON DELETE SET NULL`, por lo que eliminar una tarea no elimina el snapshot documental.
- La auditoría documental dispone de consulta ordenada por entidad y de snapshots anteriores/nuevos; la tabla está protegida contra UPDATE y DELETE en PostgreSQL.
- Las emisiones desde oferta y las emisiones directas crean partidas, obligación de cobro y auditoría dentro de una transacción. La conversión crea otra fila documental, pero conserva la obligación en la prefactura.
- La migración documental se encadena después de `devoluciones_pagos_20261218`.
