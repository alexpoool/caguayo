# Plan maestro de preparación para el módulo de contabilidad

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama de trabajo:** `pre-contabilidad`
- **Estado:** planificación documentada; diagnóstico integral pendiente
- **Versión:** 1.0
- **Fecha:** 15 de diciembre de 2026

## 1. Propósito y alcance

El objetivo de esta etapa es preparar los módulos existentes del ERP para que, cuando se desarrolle el módulo de contabilidad, este reciba información económica íntegra, trazable, consistente y verificable.

La contabilidad no debe convertirse en el lugar donde se corrijan manualmente errores originados en facturación, pagos, compras, inventario, nóminas o tesorería. Los módulos operativos deben registrar correctamente sus documentos y movimientos, conservar su historia y exponer hechos económicos bien definidos.

Esta etapa comprende:

1. Diagnosticar el estado real del sistema y su base de datos.
2. Identificar brechas funcionales, técnicas, contables, de seguridad y de integridad.
3. Definir las reglas de negocio que aún no estén cerradas.
4. Corregir progresivamente los módulos operativos prioritarios.
5. Preparar contratos de integración y trazabilidad para la futura contabilidad.
6. Verificar mediante pruebas automatizadas y evidencias que el ERP está preparado.

**Fuera del alcance inmediato:** construir el libro diario, mayor, catálogo contable definitivo, asientos automáticos o interfaz del módulo contable antes de completar los requisitos de preparación y las decisiones correspondientes.

## 2. Principios que guían el trabajo

- **Fuente única del hecho económico:** cada operación se registra en el módulo responsable de originarla.
- **Trazabilidad:** una operación confirmada no debe desaparecer ni perder su historia.
- **Corrección mediante reversión:** los errores de operaciones confirmadas se corrigen mediante movimientos compensatorios o documentos rectificativos, no mediante borrado silencioso.
- **Saldos reconstruibles:** los saldos deben poder calcularse desde documentos y movimientos registrados.
- **Separación de estados:** el estado documental, operativo y financiero no deben confundirse.
- **Moneda explícita:** no se suman importes de monedas diferentes sin conversión documentada.
- **Precisión decimal:** mantener los criterios numéricos acordados en el proyecto, evitando aritmética binaria para importes.
- **Seguridad por backend:** permisos y validaciones se aplican en el servidor, no solo en la interfaz.
- **Evolución incremental:** conservar la arquitectura y el comportamiento válido; no proponer una reescritura total sin evidencia.
- **Evidencia verificable:** una tarea no se marca como terminada solo porque exista código o documentación.

## 3. Estado de partida y límites de lo conocido

### 3.1 Elementos existentes identificados preliminarmente

La propuesta funcional de facturación aportada para el proyecto describe una base con facturas vinculadas a contratos, prefacturas, partidas o ítems, monedas, anexos y pagos. También propone fortalecer el ciclo documental, pagos, rectificaciones, saldos, cálculos, documentos, seguridad e integraciones.

En inspecciones preliminares anteriores del código se identificaron modelos de factura, ítems de factura y pagos, así como servicios, repositorios, DTO, rutas API y frontend. La factura contempla tipos de factura y prefactura, estados y numeración. Se observó un flujo en el que la aprobación de una prefactura transforma el mismo registro en factura. Este comportamiento debe verificarse en el estado actual y someterse a decisión funcional; no se considera automáticamente incorrecto.

También se identificaron riesgos preliminares en el tratamiento de pagos: relación directa con factura, posibilidad de eliminación física en el flujo existente, cálculo de pagado a partir de pagos conservados y un campo de pago acumulado que no debería ser una fuente independiente de verdad. Debe repetirse la inspección sobre el código actual antes de convertir estas observaciones en hallazgos definitivos.

### 3.2 Decisiones y criterios ya registrados en el proyecto

- Los importes y cantidades de negocio sujetos a la política numérica acordada se manejan con dos decimales y redondeo decimal `ROUND_HALF_UP`; Ficha de Costo permanece excluida de esa política.
- En la ETL de liquidaciones, `persona_liquidacion.importe` conserva el importe bruto; `porciento caguayo` se corresponde con `porciento gestion`; el importe de Caguayo se calcula como `importe * gestion / 100`; el monto tributario se calcula sobre el devengado; y el saldo de etapa se reduce utilizando el neto a pagar.
- Estas reglas deben mantenerse como antecedentes documentados y verificarse en las implementaciones actuales cuando se auditen los módulos afectados.

### 3.3 Lo que todavía no se puede afirmar

A la fecha de este documento no se declara:
- completada una auditoría integral de backend, frontend, mobile y bases de datos;
- validada la consistencia de todos los saldos;
- comprobada la ausencia de operaciones destructivas en todos los módulos;
- certificada la conformidad normativa del ERP;
- cerradas todas las reglas fiscales, monetarias y documentales;
- lista la arquitectura para generar asientos automáticos.

Cada una de estas afirmaciones requiere evidencia específica.

## 4. Fase 0 — Diagnóstico integral del ERP

**Objetivo:** establecer una línea base verificable antes de cambiar reglas o estructuras.

### 4.1 Arquitectura y código
- [ ] Inventariar módulos funcionales y sus responsabilidades.
- [ ] Identificar estructura real de backend, frontend y aplicación mobile.
- [ ] Revisar modelos SQLModel/ORM, DTO, servicios, repositorios, rutas y componentes.
- [ ] Identificar dependencias y acoplamientos entre módulos.
- [ ] Revisar operaciones que modifican o eliminan datos económicos.
- [ ] Localizar cálculos duplicados entre backend y frontend.
- [ ] Identificar procesos asíncronos, tareas programadas, ETL y mecanismos de mensajería.
- [ ] Revisar autenticación, autorización y permisos por operación.

### 4.2 Base de datos
- [ ] Inventariar tablas, campos, tipos, restricciones, claves y relaciones.
- [ ] Revisar todas las migraciones Alembic, sus dependencias y número de heads.
- [ ] Comparar modelos, migraciones y esquema desplegable.
- [ ] Identificar campos calculados o acumulados que puedan divergir de los movimientos fuente.
- [ ] Revisar cascadas de borrado y efectos sobre documentos y movimientos.
- [ ] Identificar datos históricos incompletos, duplicados o inconsistentes.
- [ ] Diseñar consultas de conciliación entre documentos, pagos, saldos e inventario.

### 4.3 Pruebas y CI
- [ ] Inventariar pruebas unitarias, integración, API, frontend, mobile y E2E.
- [ ] Identificar módulos sin pruebas o con cobertura insuficiente.
- [ ] Revisar workflows de GitHub Actions y sus resultados reales.
- [ ] Identificar pruebas que requieren PostgreSQL, datos de prueba, dumps o servicios externos.
- [ ] Preparar una matriz de validaciones reproducibles en CI.

### 4.4 Entregables de la fase
1. Inventario técnico del sistema.
2. Diagrama de módulos y dependencias.
3. Inventario del esquema y migraciones.
4. Matriz por módulo: implementado, parcial, ausente, defectuoso o no verificado.
5. Registro priorizado de riesgos y defectos con evidencia.
6. Plan de correcciones y pruebas.

**Criterio de cierre:** cada módulo y riesgo relevante tiene estado sustentado por archivos, consultas, pruebas o ejecución reproducible. Lo no comprobado queda explícitamente como pendiente.

## 5. Fase 1 — Fortalecimiento de facturación

**Objetivo:** que las facturas sean documentos íntegros, controlados y trazables.

### 5.1 Ciclo de vida documental
- [ ] Definir estados y transiciones permitidas: borrador, emitida/confirmada, anulada y otros estados que el negocio necesite.
- [ ] Definir qué significa emitir y en qué momento se asigna el número definitivo.
- [ ] Definir series, períodos, reinicios y concurrencia de numeración.
- [ ] Impedir la edición libre de documentos emitidos.
- [ ] Definir anulación controlada, motivo obligatorio, permisos y efectos.
- [ ] Separar estado documental de estado financiero (pendiente, parcial, pagada, vencida, etc.).
- [ ] Determinar el tratamiento definitivo de prefacturas: documento independiente o transición controlada, conservando historial.
- [ ] Registrar fechas distintas cuando correspondan: creación, emisión, vencimiento, entrega y registro.
- [ ] Conservar instantáneas de descripción, precio, cantidad, moneda y datos fiscales relevantes al emitir.

### 5.2 Cálculos y contenido
- [ ] Definir subtotales, descuentos, impuestos, retenciones y total.
- [ ] Centralizar reglas de cálculo en backend.
- [ ] Establecer precisión y redondeo por moneda y concepto.
- [ ] Validar cantidades, precios, descuentos y tasas.
- [ ] Evitar sumar monedas distintas sin conversión explícita.
- [ ] Definir los datos obligatorios del emisor, receptor y operación.
- [ ] Mantener relación con contrato, cliente y origen de la operación.

### 5.3 Criterio de cierre
Una factura emitida debe tener identidad documental estable, numeración no duplicable, contenido histórico preservado, transiciones válidas, permisos y pruebas de concurrencia y auditoría.

## 6. Fase 2 — Rediseño del registro y aplicación de pagos

**Objetivo:** representar correctamente cobros, aplicaciones, anticipos y reversos.

### 6.1 Registro de pagos
- [ ] Distinguir pago registrado, confirmado, aplicado y reversado.
- [ ] Definir qué estados permiten modificar datos y quién puede confirmarlos.
- [ ] Evitar la eliminación física de pagos confirmados.
- [ ] Registrar método, cuenta/caja receptora, referencia, fecha, moneda, usuario y comprobante cuando aplique.
- [ ] Establecer reglas de idempotencia para evitar duplicados.
- [ ] Definir el procedimiento de reversión, motivo y autorización.

### 6.2 Aplicaciones
- [ ] Separar el registro del pago de su aplicación a documentos.
- [ ] Permitir pagos parciales.
- [ ] Permitir que un pago se aplique a varias facturas.
- [ ] Permitir anticipos no aplicados.
- [ ] Permitir aplicar anticipos posteriormente.
- [ ] Impedir aplicaciones superiores al saldo disponible del pago.
- [ ] Impedir sobreaplicar una factura.
- [ ] Definir el tratamiento de pagos en moneda distinta a la factura.
- [ ] Mantener historial de aplicaciones, deshacer aplicaciones mediante operaciones trazables y conservar las referencias.

### 6.3 Saldos
- [ ] Calcular saldo de factura desde total vigente, rectificaciones y aplicaciones válidas.
- [ ] No usar un campo acumulado editable como fuente única de verdad.
- [ ] Crear verificaciones para comparar valores almacenados y reconstruidos.
- [ ] Definir conciliación de anticipos, pagos no aplicados y saldos pendientes.

### 6.4 Criterio de cierre
Los saldos de facturas y pagos pueden reconstruirse desde los movimientos fuente; las operaciones confirmadas no desaparecen; los casos parciales, múltiples, anticipos, reversos y concurrencia están probados.

## 7. Fase 3 — Documentos rectificativos y auditoría documental

- [ ] Definir notas de crédito y débito u otros documentos rectificativos aplicables.
- [ ] Vincular cada rectificativo con el documento original.
- [ ] Permitir rectificaciones parciales y totales según reglas acordadas.
- [ ] Exigir motivo y usuario responsable.
- [ ] Definir numeración y ciclo de vida propios.
- [ ] Impedir duplicidad o rectificación por encima del importe/cantidad admisible.
- [ ] Conservar el documento original y todos sus rectificativos.
- [ ] Reflejar el efecto en saldos, pagos, reportes y futura integración contable.
- [ ] Registrar antes/después, actor, fecha, motivo y referencia de la operación.
- [ ] Proteger la auditoría frente a modificación o borrado ordinario.

**Criterio de cierre:** cualquier corrección puede rastrearse desde el documento original hasta sus efectos, sin borrar la historia.

## 8. Fase 4 — Gestión financiera de clientes y cuentas por cobrar

- [ ] Definir perfil financiero del cliente y condiciones de pago.
- [ ] Consolidar facturas, rectificaciones, pagos, anticipos y saldos por moneda.
- [ ] Crear estado de cuenta por cliente.
- [ ] Mostrar documentos pendientes, parcialmente pagados, vencidos y pagados.
- [ ] Definir vencimientos y antigüedad de saldos.
- [ ] Definir alertas y recordatorios, sin automatizar comunicaciones sin regla aprobada.
- [ ] Permitir filtros y exportación de reportes.
- [ ] Conciliar estado de cuenta con documentos y aplicaciones fuente.

**Criterio de cierre:** los reportes de cliente concilian con documentos y movimientos, y nunca mezclan monedas sin una conversión identificable.

## 9. Fase 5 — Política monetaria y cálculos económicos

- [ ] Inventariar monedas utilizadas por cada módulo.
- [ ] Definir moneda de operación, moneda de presentación y moneda de liquidación cuando difieran.
- [ ] Definir tipo de cambio, fecha, fuente y política de actualización.
- [ ] Guardar la tasa utilizada en cada operación que convierta moneda.
- [ ] Definir tratamiento de diferencias cambiarias.
- [ ] Centralizar operaciones monetarias con Decimal y redondeo explícito.
- [ ] Revisar que no existan conversiones implícitas ni sumas entre monedas.
- [ ] Definir precisión por moneda y concepto; no asumir que dos decimales resuelven todos los casos.
- [ ] Añadir pruebas de límites, redondeo, conversión y conciliación.

**Nota:** la política general de dos decimales registrada en el proyecto debe respetarse en los campos incluidos en su alcance; Ficha de Costo está excluida. Cualquier excepción monetaria o de precisión deberá documentarse y aprobarse.

## 10. Fase 6 — Documentos, comprobantes y archivos

- [ ] Revisar plantillas de facturas y documentos actuales.
- [ ] Definir datos obligatorios y presentación de moneda, impuestos, totales y vencimientos.
- [ ] Garantizar consistencia entre el documento guardado y su representación PDF/impresa.
- [ ] Conservar versión o instantánea del documento emitido.
- [ ] Definir adjuntos y comprobantes de pago.
- [ ] Validar tipo, tamaño y contenido de archivos.
- [ ] Guardar metadatos, hash, autor y fecha.
- [ ] Controlar permisos de lectura y descarga.
- [ ] Definir política de conservación documental según normativa aplicable.

## 11. Fase 7 — Preparación de los módulos operativos restantes

No se debe iniciar el módulo contable mientras los módulos que originan hechos económicos carezcan de trazabilidad y reglas suficientemente definidas.

### 11.1 Compras y proveedores
- [ ] Revisar registro de proveedores y documentos de compra.
- [ ] Definir ciclo de vida de compras y facturas de proveedores.
- [ ] Registrar cuentas por pagar, vencimientos y condiciones.
- [ ] Soportar pagos parciales, anticipos y aplicaciones.
- [ ] Definir notas de crédito/débito de proveedores y devoluciones.
- [ ] Conservar comprobantes y trazabilidad.
- [ ] Conciliar compras, pagos y saldos pendientes.

### 11.2 Inventario
- [ ] Identificar todos los movimientos de entrada, salida, transferencia y ajuste.
- [ ] Definir documentos fuente y responsables.
- [ ] Evitar duplicidad de movimientos.
- [ ] Definir método de valoración de inventario aplicable.
- [ ] Asegurar trazabilidad de costos, existencias y ajustes.
- [ ] Registrar mermas, pérdidas, devoluciones y diferencias.
- [ ] Conciliar existencias físicas y registros.
- [ ] Definir qué movimientos producen efectos económicos y cuándo se reconocen.

### 11.3 Recursos humanos y nóminas
- [ ] Revisar datos laborales, contratos, salarios y cambios históricos.
- [ ] Identificar componentes de nómina, deducciones, bonificaciones y retenciones.
- [ ] Definir períodos, cierres y aprobación de nóminas.
- [ ] Impedir la modificación silenciosa de nóminas cerradas.
- [ ] Definir correcciones, reliquidaciones y pagos pendientes.
- [ ] Identificar obligaciones laborales y tributarias que se originan.
- [ ] Conciliar nómina calculada, aprobada y pagada.

### 11.4 Tesorería
- [ ] Inventariar cajas, bancos y cuentas financieras.
- [ ] Definir ingresos, egresos, transferencias y movimientos internos.
- [ ] Registrar anticipos, devoluciones y otros movimientos.
- [ ] Definir conciliación bancaria y diferencias.
- [ ] Definir cierres de caja y responsables.
- [ ] Conservar referencias y comprobantes.
- [ ] Evitar duplicar el registro de un cobro que ya existe en el módulo de pagos.
- [ ] Definir la relación entre tesorería y pagos/cobros.

**Criterio de cierre:** cada módulo tiene documentos fuente, estados, permisos, reversos, historia, saldos o existencias reconstruibles y pruebas de conciliación.

## 12. Fase transversal — Arquitectura e integración entre módulos

La solución debe evolucionar de forma incremental, sin una reescritura general salvo que el diagnóstico demuestre que es imprescindible.

- [ ] Definir límites y responsabilidades de los módulos.
- [ ] Evitar que un módulo actualice directamente tablas internas de otro.
- [ ] Exponer operaciones mediante servicios/casos de uso y contratos explícitos.
- [ ] Centralizar reglas de dominio y cálculos.
- [ ] Usar transacciones para operaciones que deban ser atómicas.
- [ ] Definir claves de idempotencia para comandos y eventos.
- [ ] Establecer identificadores estables de documentos y movimientos.
- [ ] Definir eventos de dominio o integración versionados.
- [ ] Evaluar patrón Outbox para publicación fiable de eventos.
- [ ] Registrar eventos procesados y permitir reintentos seguros.
- [ ] Definir correlación y causalidad para seguir una operación entre módulos.
- [ ] Documentar los contratos antes de conectar consumidores contables.

### 12.1 Eventos económicos candidatos

La lista es preliminar y debe validarse con los flujos reales:

- FacturaEmitida
- FacturaAnulada
- DocumentoRectificativoEmitido
- CobroRegistrado
- CobroAplicado
- CobroReversado
- CompraRegistrada
- PagoAProveedorRegistrado
- MovimientoInventarioRegistrado
- NóminaAprobada
- NóminaPagada
- MovimientoTesoreríaRegistrado

Cada evento deberá incluir identificador del hecho, tipo y versión, fecha efectiva, moneda e importes relevantes, referencia al documento fuente, entidad/tenant, actor cuando corresponda y metadatos de correlación. Se evitará publicar información personal que el consumidor no necesite.

## 13. Fase transversal — Seguridad, permisos y auditoría

- [ ] Revisar matriz actual de roles y funcionalidades.
- [ ] Definir permisos granulares por operación: crear, confirmar, emitir, anular, aplicar, reversar, rectificar y consultar.
- [ ] Validar permisos en backend para todos los endpoints.
- [ ] Evaluar separación de funciones para operaciones sensibles.
- [ ] Definir cuándo se requiere doble aprobación.
- [ ] Registrar actor, fecha, acción, motivo y referencias.
- [ ] Evitar que usuarios ordinarios alteren registros de auditoría.
- [ ] Proteger comprobantes y documentos.
- [ ] Revisar exposición de datos personales y financieros en logs y APIs.
- [ ] Probar concurrencia, acceso cruzado entre dependencias/tenants y escalamiento de privilegios.

## 14. Investigación normativa cubana y validación de aplicabilidad

La investigación normativa es una línea de trabajo obligatoria, pero la mención de una norma no equivale a certificar que el sistema cumple todos sus requisitos. Debe identificarse la forma jurídica, actividad, régimen tributario y obligaciones concretas de la entidad destinataria.

### 14.1 Referencias iniciales identificadas

- **Resolución 55/2021 del Ministerio de Finanzas y Precios:** modifica el modelo SC-2-12 Factura. La revisión inicial identifica datos del proveedor y comprador, identificación fiscal/registral y bancaria cuando corresponda, concepto de operación, detalle de bienes o servicios, cantidades, precios, importes, tributos, moneda, totales, numeración y constancias de entrega/recepción cuando resulten aplicables. Para facturación digital, la regulación contempla condiciones de seguridad, trazabilidad, autenticidad y mecanismos autorizados; deben verificarse el texto íntegro y su aplicabilidad al caso.
- **Ley 113/2012 del Sistema Tributario, versión concordada publicada en enero de 2026:** se identificó el artículo 393 como referencia para obligaciones de conservación y disponibilidad de libros, registros, comprobantes y soportes, incluidos medios electrónicos, durante el plazo aplicable. El alcance concreto debe confirmarse para el contribuyente y tipo de documento.
- **Resolución 235/2005 del MFP y Normas Cubanas de Información Financiera:** referencia inicial para el marco de registro, valoración, exposición y nomenclador de cuentas. Deben revisarse las normas específicas vigentes y sus modificaciones posteriores.

### 14.2 Investigación pendiente
- [ ] Obtener y archivar textos oficiales íntegros y vigentes.
- [ ] Verificar modificaciones, derogaciones y normas complementarias.
- [ ] Identificar régimen tributario y obligaciones de la entidad que utilizará el ERP.
- [ ] Determinar requisitos de facturación en papel y digital.
- [ ] Determinar requisitos de numeración, firma, autenticidad y conservación.
- [ ] Identificar impuestos, retenciones, exenciones y reportes aplicables.
- [ ] Investigar moneda de registro/presentación y tipos de cambio aplicables.
- [ ] Revisar normas específicas por actividad económica y forma jurídica.
- [ ] Construir una matriz: requisito, norma/artículo, módulo afectado, evidencia de cumplimiento, responsable y estado.
- [ ] Someter interpretaciones contables y tributarias a validación de especialistas competentes.

**Límite:** este apartado es una base de investigación, no un dictamen jurídico, fiscal ni contable.

## 15. Fase de pruebas y aceptación

Las pruebas deben demostrar los invariantes del sistema, no limitarse a comprobar que las pantallas cargan.

### 15.1 Pruebas funcionales
- [ ] Ciclo de vida de facturas y prefacturas.
- [ ] Numeración única bajo concurrencia.
- [ ] Bloqueo de edición y anulación autorizada.
- [ ] Cálculos, descuentos, impuestos, retenciones y redondeos.
- [ ] Pagos parciales y pagos distribuidos entre facturas.
- [ ] Anticipos y aplicaciones posteriores.
- [ ] Reversos y prevención de duplicados.
- [ ] Notas de crédito/débito parciales y totales.
- [ ] Saldos reconstruidos y estados de cuenta.
- [ ] Compras, proveedores, inventario, nómina y tesorería.
- [ ] Generación y consistencia de PDF/impresión.

### 15.2 Pruebas técnicas y de integridad
- [ ] Pruebas unitarias de reglas de dominio.
- [ ] Pruebas de integración con PostgreSQL real en CI.
- [ ] Pruebas de API y autorización.
- [ ] Pruebas de migraciones upgrade/downgrade cuando sea seguro.
- [ ] Pruebas de concurrencia e idempotencia.
- [ ] Pruebas de reversión y recuperación ante fallos.
- [ ] Pruebas de aislamiento entre dependencias/tenants.
- [ ] Pruebas de integridad referencial y detección de duplicados.
- [ ] Pruebas de outbox, reintentos y eventos fuera de orden.
- [ ] Regresión frontend y mobile según módulos afectados.
- [ ] Pruebas de restauración de respaldos.

### 15.3 Evidencias
Cada workflow deberá conservar resultados, logs y artefactos útiles. El informe debe indicar pruebas ejecutadas, omitidas, fallidas, causa y responsable. No se considerará aprobado un proceso que no se haya ejecutado.

## 16. Orden de ejecución propuesto

La secuencia evita construir soluciones sobre supuestos:

1. **Diagnóstico integral:** línea base del código, datos, arquitectura, seguridad y pruebas.
2. **Investigación normativa y definición de reglas:** confirmar las obligaciones y decisiones del negocio.
3. **Facturación:** ciclo de vida, numeración, cálculos y documentos.
4. **Pagos y aplicaciones:** registro, anticipos, aplicaciones y reversos.
5. **Rectificativos y auditoría documental.**
6. **Cuentas por cobrar y estado financiero de clientes.**
7. **Política monetaria y cálculos transversales.**
8. **Documentos, comprobantes y archivos.**
9. **Seguridad y permisos transversales.**
10. **Compras y proveedores.**
11. **Inventario y valoración.**
12. **RRHH y nóminas.**
13. **Tesorería y conciliaciones.**
14. **Contratos de integración y eventos económicos.**
15. **Pruebas integrales, conciliaciones y aceptación.**
16. **Diseño detallado del módulo contable**, solo cuando se cumplan los criterios de salida.

La arquitectura, seguridad, pruebas y regulación son actividades transversales: no deben posponerse hasta el final aunque aparezcan como fases separadas en esta secuencia.

## 17. Criterios globales para autorizar el inicio de contabilidad

El desarrollo del módulo contable podrá comenzar cuando exista evidencia de que:

- [ ] Los documentos económicos tienen ciclo de vida y numeración definidos.
- [ ] Las operaciones confirmadas no pueden desaparecer por borrado ordinario.
- [ ] Los errores se corrigen mediante reversos o documentos rectificativos trazables.
- [ ] Los pagos y sus aplicaciones se pueden reconstruir.
- [ ] Los saldos por cobrar y pagar concilian con sus documentos fuente.
- [ ] Los movimientos de inventario y sus valoraciones son trazables.
- [ ] Las nóminas y sus pagos tienen historia y cierres controlados.
- [ ] Los movimientos de tesorería se concilian con bancos/cajas.
- [ ] Las monedas y conversiones están explícitamente definidas.
- [ ] Los cálculos económicos son consistentes y probados.
- [ ] Los permisos y la auditoría cubren operaciones sensibles.
- [ ] Las migraciones son coherentes y reproducibles.
- [ ] Los contratos de integración identifican hechos económicos sin duplicarlos.
- [ ] Los workflows críticos pasan y conservan evidencia.
- [ ] Las decisiones contables, fiscales y documentales aplicables están validadas.
- [ ] Existe documentación funcional y técnica suficiente para diseñar el módulo contable.

Si un criterio no se cumple, debe registrarse la brecha, su impacto, responsable y plan de resolución. La autorización de inicio no debe basarse en una impresión general.

## 18. Gestión de decisiones y cambios

Toda regla aún no definida debe registrarse como decisión pendiente, con:
- pregunta concreta;
- alternativas;
- impacto operativo, financiero, contable y técnico;
- norma o evidencia relacionada;
- decisión aprobada y responsable;
- fecha y versión;
- módulos y pruebas afectados.

No se debe transformar una recomendación técnica en regla de negocio sin aprobación. Tampoco se debe dar por válida una interpretación normativa sin verificar la fuente y su aplicabilidad.

## 19. Forma de trabajo en la rama

- La rama `pre-contabilidad` conserva el trabajo de diagnóstico y preparación.
- Antes de modificar un módulo se inspeccionan sus modelos, migraciones, servicios, API, interfaz y pruebas.
- Los cambios funcionales se mantienen pequeños y enfocados.
- Las migraciones requieren revisar el historial Alembic y respaldos; no se realizan operaciones destructivas sobre datos reales.
- Cada cambio se acompaña de pruebas y actualización documental.
- Se respetan las instrucciones del repositorio: no trabajar directamente sobre `dev` ni `master`; los cambios se proponen mediante PR dirigido a `dev`; no se fusiona sin autorización.
- El plan se actualizará con hallazgos reales. Las casillas solo se marcarán cuando exista evidencia.

## 20. Fuentes de partida

1. **Propuesta funcional de facturación**, documento proporcionado para el proyecto: *Evolución del módulo de facturación – Propuesta funcional, reglas de negocio y arquitectura preparada para crecer*, versión 1.0, diciembre de 2026. Se utiliza como propuesta funcional y arquitectónica, no como descripción certificada de todo el código existente.
2. **Resolución 55/2021 del MFP**, relacionada con el modelo SC-2-12 Factura. Texto íntegro y vigencia deben verificarse en la Gaceta Oficial.
3. **Ley 113/2012**, Sistema Tributario, versión concordada publicada en enero de 2026. Debe verificarse la aplicación de cada obligación a la entidad concreta.
4. **Resolución 235/2005 del MFP**, Normas Cubanas de Información Financiera. Deben revisarse las normas específicas y modificaciones vigentes.
5. Código, modelos, migraciones, pruebas y documentación del repositorio `alexpoool/caguayo`, rama `pre-contabilidad`. El diagnóstico debe registrar commit, rutas inspeccionadas y comandos ejecutados para que los hallazgos sean reproducibles.

---

**Resultado esperado de esta etapa:** un ERP operativo con documentos y movimientos confiables, reglas de negocio definidas, saldos conciliables, seguridad y auditoría suficientes, e interfaces de integración estables. Sobre esa base podrá diseñarse un módulo contable que registre los hechos económicos sin inventar ni reconstruir manualmente la información de origen.
