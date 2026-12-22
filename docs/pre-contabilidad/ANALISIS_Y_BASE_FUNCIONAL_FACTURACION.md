# Análisis y organización de la propuesta de evolución del módulo de facturación

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama documental:** `pre-contabilidad`
- **Documento de referencia:** *Evolución del módulo de facturación – Propuesta funcional, reglas de negocio y arquitectura preparada para crecer*, versión 1.0, diciembre de 2026.
- **Estado:** análisis inicial organizado; pendiente de validación funcional y contraste con el código de `pre-contabilidad`.
- **Naturaleza:** documento de análisis y preparación. No autoriza cambios funcionales, migraciones ni despliegues.

---

## 1. Propósito

Organizar la propuesta de evolución de facturación en una base de trabajo comprensible, verificable y aprobable. El objetivo es convertir las ideas de la propuesta en:

1. principios que deben conservarse;
2. capacidades funcionales esperadas;
3. reglas de negocio que deben definirse;
4. decisiones pendientes;
5. requisitos técnicos y de datos;
6. pruebas de aceptación;
7. una secuencia de trabajo para una futura implementación incremental.

Este documento no certifica que las capacidades descritas existan actualmente en el ERP. Tampoco declara defectos del código sin evidencia obtenida en la rama de trabajo.

## 2. Relación con el Plan Maestro

El Plan Maestro del repositorio organiza el fortalecimiento de los módulos operativos en fases propias: la **Fase 1** está dedicada al fortalecimiento de facturación y la **Fase 2** al rediseño del registro y aplicación de pagos.

Por tanto, este documento organiza el análisis de facturación como preparación de ese trabajo. No cambia la numeración ni el alcance aprobado del Plan Maestro. Las reglas de pagos, anticipos y aplicaciones se documentan aquí como interfaces y dependencias que facturación debe contemplar; su diseño detallado deberá coordinarse con el trabajo específico de pagos.

La Fase 1 de diagnóstico integral es distinta de estas fases de fortalecimiento funcional. La auditoría estática ejecutada el 17 de diciembre de 2026 constituye una línea base parcial, no una certificación funcional.

## 3. Principios rectores

Se consideran principios recomendados para el diseño objetivo:

- **Integridad documental:** una factura emitida conserva su identidad y contenido histórico.
- **Trazabilidad:** las operaciones confirmadas no desaparecen; sus correcciones conservan la historia.
- **Corrección controlada:** utilizar anulaciones, reversos o documentos rectificativos según el caso, en lugar de modificar o borrar silenciosamente operaciones confirmadas.
- **Separación de estados:** distinguir estado documental, estado operativo y estado financiero.
- **Saldos reconstruibles:** obtener los saldos a partir de documentos y movimientos válidos, sin depender exclusivamente de acumulados editables.
- **Moneda explícita:** no sumar ni aplicar importes de monedas distintas sin una conversión definida, identificable y conservada.
- **Precisión decimal:** utilizar aritmética decimal y reglas de redondeo explícitas.
- **Seguridad en servidor:** validar permisos y reglas en backend, no solo en la interfaz.
- **Responsabilidad modular:** cada módulo mantiene la autoridad sobre sus propios documentos y movimientos; otros módulos no deben modificar directamente sus tablas internas.
- **Evolución incremental:** preservar comportamiento válido y evitar una reescritura total sin evidencia que la justifique.
- **Evidencia verificable:** ningún requisito se considera satisfecho solo porque exista código, documentación o una prueba no ejecutada.

## 4. Alcance funcional organizado

### 4.1 Ciclo de vida de la factura

La solución deberá definir y controlar, como mínimo:

- creación de borradores;
- validación previa a la emisión;
- emisión y asignación de numeración definitiva;
- conservación del contenido emitido;
- anulación controlada;
- relación con documentos rectificativos;
- consulta del historial y de las fechas relevantes.

La propuesta también menciona reapertura excepcional. Esta capacidad no debe interpretarse como autorización para editar libremente una factura emitida. Se deberá decidir si la reapertura se limita a borradores o si existe un procedimiento excepcional con permisos, motivo, registro de auditoría y consecuencias documentales claramente definidos.

**Decisiones pendientes:**

- catálogo definitivo de estados documentales;
- transiciones permitidas y sus responsables;
- momento exacto de emisión;
- tratamiento de prefacturas: entidad independiente o transición controlada;
- reglas de numeración, series, períodos y concurrencia;
- datos que se congelan al emitir;
- causas y efectos de una anulación;
- fechas que deben conservarse: creación, emisión, vencimiento, entrega y registro.

### 4.2 Contenido y cálculo

La factura deberá conservar una instantánea de los datos relevantes de la operación, sin depender de que el catálogo actual mantenga los mismos nombres o precios.

Se deben especificar:

- cantidades y unidades;
- precios unitarios;
- descuentos por línea y por documento;
- bases imponibles;
- impuestos, exenciones y retenciones cuando correspondan;
- subtotal y total;
- moneda;
- precisión y redondeo;
- datos del emisor, receptor y operación;
- vínculo con cliente, contrato y documento de origen.

La fórmula general `total = subtotal - descuentos + impuestos` no es suficiente como especificación. Deben definirse el orden de cálculo, las bases, las tasas, el tratamiento de exenciones y retenciones y el momento del redondeo.

La política numérica general ya documentada en el proyecto (dos decimales y `ROUND_HALF_UP` para los campos incluidos) debe respetarse; Ficha de Costo permanece excluida de esa política. No se debe extender ni cambiar esa regla por inferencia.

### 4.3 Cobros, aplicaciones y anticipos: interfaz con pagos

La propuesta distingue correctamente entre dinero recibido y dinero aplicado a una factura. Esta separación debe mantenerse en el diseño.

Conceptos que no deben confundirse:

1. **Cobro:** constancia del dinero recibido.
2. **Aplicación:** distribución de una parte del cobro a una o varias obligaciones.
3. **Anticipo o disponible:** importe recibido que todavía no se ha aplicado.
4. **Reverso:** operación trazable que neutraliza total o parcialmente un movimiento anterior, conforme a reglas aprobadas.

Ejemplo conceptual: si se reciben 1 000 unidades monetarias y se aplican 600 a una factura, la aplicación reduce esa obligación en 600; los 400 restantes continúan disponibles y no deben registrarse como pago aplicado a esa factura.

Reglas que deberán definirse en coordinación con el diseño específico de pagos:

- pagos parciales y aplicaciones múltiples;
- anticipos y aplicaciones posteriores;
- límites para impedir aplicaciones superiores al disponible;
- límites para impedir sobreaplicar una factura;
- reversos parciales y totales;
- idempotencia y prevención de duplicados;
- moneda del cobro y de la factura;
- autorización y auditoría de cada operación;
- conciliación entre cobros, aplicaciones, anticipos y saldos.

No se establece aquí el modelo definitivo de pagos ni se declara que las tablas actuales deban sustituirse.

### 4.4 Documentos rectificativos

La propuesta contempla documentos de crédito y débito vinculados al documento original. Su finalidad es corregir efectos económicos conservando la historia.

Requisitos que deben especificarse:

- numeración y ciclo de vida propios;
- referencia obligatoria al documento original;
- motivo y responsable;
- rectificación parcial o total;
- límites por importe, cantidad y conceptos;
- efecto sobre el saldo;
- efecto sobre impuestos y reportes;
- tratamiento de documentos ya pagados o parcialmente pagados;
- relación con pagos y aplicaciones;
- conservación de la cadena documental.

Debe diferenciarse la anulación de una factura de su rectificación. Son operaciones distintas y sus efectos deben aprobarse expresamente.

### 4.5 Auditoría, permisos y concurrencia

Las operaciones sensibles deben tener permisos diferenciados. Como mínimo, se deben analizar permisos para crear, editar borradores, emitir, anular, rectificar, consultar y administrar series documentales.

La auditoría deberá permitir reconstruir:

- actor;
- fecha y hora;
- operación;
- documento afectado;
- motivo;
- valores o estado anterior y posterior cuando corresponda;
- identificador de la operación relacionada;
- resultado de la operación.

La numeración y las operaciones concurrentes deben protegerse en la base de datos mediante mecanismos transaccionales y restricciones apropiadas. Una validación únicamente en la interfaz no es suficiente.

### 4.6 Integración

La propuesta recomienda que los módulos consumidores interactúen con facturación mediante servicios y contratos explícitos, no mediante escrituras directas sobre sus tablas.

Eventos candidatos a validar:

- `FacturaEmitida`;
- `FacturaAnulada`;
- `DocumentoRectificativoEmitido`;
- `CobroRegistrado`;
- `CobroAplicado`;
- `CobroReversado`.

El patrón Outbox puede evaluarse para garantizar publicación recuperable de eventos. No se debe implementar ni conectar consumidores externos hasta definir contratos, versiones, idempotencia, reintentos y datos mínimos necesarios.

## 5. Modelo conceptual propuesto

La propuesta enumera las siguientes entidades conceptuales. La lista es una hipótesis de diseño, no una instrucción para crear once tablas nuevas:

| Entidad conceptual | Responsabilidad |
|---|---|
| Factura | Documento comercial principal. |
| ItemFactura | Partidas o conceptos facturados. |
| Pago | Registro del dinero recibido. |
| AplicacionPago | Distribución del cobro entre obligaciones. |
| AnticipoCliente | Importe recibido todavía no aplicado. |
| DocumentoRectificativo | Corrección vinculada al documento original. |
| ItemRectificativo | Detalle de la corrección. |
| SerieDocumental | Control de numeración. |
| AuditoriaDocumental | Historial de operaciones relevantes. |
| EventoOutbox | Publicación fiable de eventos. |
| ArchivoDocumental | Metadatos y referencia a archivos adjuntos. |

Antes de proponer migraciones se debe comparar cada concepto con los modelos, tablas, restricciones y migraciones existentes en la rama `pre-contabilidad`. Para cada uno se clasificará: existente y adecuado, existente que requiere ajuste, ausente, duplicado o pendiente de evidencia.

## 6. Requisitos no funcionales

- Integridad referencial y restricciones en base de datos.
- Atomicidad de emisión y asignación de número.
- Protección frente a concurrencia y solicitudes duplicadas.
- Autorización en backend.
- Registro de auditoría protegido.
- Consistencia entre datos persistidos y representación PDF/impresa.
- Conservación de adjuntos y metadatos con permisos.
- Capacidad de reconstruir y conciliar saldos.
- Pruebas automatizadas reproducibles.
- Migraciones revisadas y reversibles cuando sea técnicamente viable, sin comprometer datos confirmados.

## 7. Decisiones pendientes para aprobación

| ID | Decisión | Pregunta que debe resolverse | Prioridad |
|---|---|---|---|
| FAC-D01 | Prefactura | ¿Es documento independiente o estado/transición de una factura? | Crítica |
| FAC-D02 | Emisión | ¿Qué validaciones y autorizaciones permiten emitir? | Crítica |
| FAC-D03 | Numeración | ¿Cómo se organizan series, períodos y concurrencia? | Crítica |
| FAC-D04 | Inmutabilidad | ¿Qué datos quedan congelados al emitir y qué correcciones se permiten? | Crítica |
| FAC-D05 | Anulación | ¿Qué causas, permisos y efectos tiene? | Crítica |
| FAC-D06 | Estados | ¿Qué estados documentales y financieros existen y cómo se derivan? | Crítica |
| FAC-D07 | Cálculo | ¿Cuál es el orden exacto de descuentos, impuestos, retenciones y redondeos? | Crítica |
| FAC-D08 | Monedas | ¿Qué reglas aplican cuando cobro y factura usan monedas diferentes? | Crítica |
| FAC-D09 | Rectificativos | ¿Qué límites y efectos tienen las rectificaciones parciales y totales? | Alta |
| FAC-D10 | Auditoría | ¿Qué operaciones requieren motivo, aprobación adicional y registro detallado? | Alta |
| FAC-D11 | Adjuntos | ¿Qué formatos, límites, permisos y plazos de conservación aplican? | Media |
| FAC-D12 | Integración | ¿Qué eventos y contratos necesitan los módulos consumidores? | Alta |
| FAC-D13 | Reapertura | ¿Existe una reapertura excepcional y bajo qué salvaguardas? | Alta |
| FAC-D14 | Reportes | ¿Qué reportes deben conciliar con documentos y movimientos fuente? | Media |

Cada decisión deberá registrar alternativas, impactos, evidencia, responsable de aprobación y fecha. Una recomendación técnica no se convierte automáticamente en regla de negocio.

## 8. Matriz inicial de riesgos y controles

| Riesgo | Consecuencia | Control o evidencia requerida |
|---|---|---|
| Modificar una factura emitida | Pérdida de integridad histórica | Inmutabilidad, rectificación trazable y pruebas. |
| Numeración duplicada | Documentos ambiguos o inválidos | Restricción única y prueba concurrente. |
| Confundir cobro con aplicación | Saldos incorrectos | Registro y aplicación separados; conciliación. |
| Sobreaplicar cobros o facturas | Saldos negativos indebidos | Validaciones transaccionales y pruebas de límites. |
| Borrar movimientos confirmados | Pérdida de trazabilidad | Reversos y restricciones de borrado. |
| Redondeo inconsistente | Diferencias acumuladas | Política decimal centralizada y casos de prueba. |
| Mezclar monedas | Importes no comparables | Moneda explícita y conversión documentada. |
| Rectificar más de lo permitido | Distorsión de obligaciones | Límites y vínculo con el original. |
| Permisos solo en frontend | Acceso no autorizado | Pruebas de autorización en backend. |
| Eventos duplicados o perdidos | Integraciones inconsistentes | Idempotencia, Outbox y reintentos controlados. |

Estos son riesgos de diseño que deben prevenirse; no constituyen afirmaciones de que todos estén presentes en la implementación actual.

## 9. Plan de análisis y preparación

El trabajo se organizará en entregables pequeños. El orden propuesto es:

1. **Inventario funcional existente:** documentar el ciclo actual de factura y prefactura, sin ejecutar operaciones mutantes.
2. **Mapa del modelo actual:** identificar modelos, tablas, relaciones y migraciones relacionados exclusivamente con facturación.
3. **Especificación del ciclo documental:** acordar estados, transiciones, emisión, numeración, anulación e inmutabilidad.
4. **Especificación de cálculo:** acordar conceptos, fórmulas, precisión y redondeo.
5. **Especificación de rectificativos:** definir tipos, límites, vínculos y efectos.
6. **Contrato con pagos:** documentar responsabilidades y fronteras entre factura, cobro, aplicación y anticipo; el diseño detallado de pagos se coordina con su fase específica.
7. **Especificación de seguridad y auditoría:** definir roles, permisos, motivos y eventos auditables.
8. **Diseño técnico objetivo:** proponer cambios mínimos en capas, servicios, repositorios, restricciones y eventos.
9. **Plan de pruebas:** elaborar casos positivos, negativos, límites, concurrencia, idempotencia y conciliación con datos sintéticos.
10. **Plan de implementación:** dividir cambios en entregas incrementales, con dependencias y criterios de aceptación.

## 10. Criterios de aceptación del diseño

El diseño de facturación estará suficientemente definido para planificar su implementación cuando:

- [ ] El ciclo de vida documental y sus transiciones estén aprobados.
- [ ] El tratamiento de prefacturas esté decidido.
- [ ] La emisión y numeración tengan reglas completas, incluida concurrencia.
- [ ] La inmutabilidad y anulación estén especificadas.
- [ ] Las fórmulas, impuestos, descuentos, monedas y redondeos estén definidos.
- [ ] La rectificación parcial y total tenga límites y efectos definidos.
- [ ] La separación entre cobro, aplicación y anticipo esté acordada con el diseño de pagos.
- [ ] Los saldos y conciliaciones tengan fórmulas verificables.
- [ ] Los permisos y la auditoría estén definidos.
- [ ] El modelo conceptual esté contrastado con el esquema actual.
- [ ] Los contratos de integración estén documentados o explícitamente aplazados.
- [ ] Cada requisito tenga al menos un criterio de aceptación comprobable.
- [ ] Exista un plan de pruebas aisladas con datos sintéticos.

La aprobación del diseño no equivale a que el módulo esté implementado ni validado.

## 11. Salvaguardas del trabajo

- Trabajar exclusivamente en la rama `pre-contabilidad`.
- No comparar con `dev` ni utilizar esa rama como fuente de decisiones.
- No ejecutar la suite global de pruebas.
- No importar ni arrancar la aplicación completa si puede cargar componentes fuera del alcance autorizado.
- No ejecutar migraciones ni SQL mutante contra bases reales o compartidas.
- Las pruebas de escritura y concurrencia requieren PostgreSQL temporal, aislado y verificado.
- No modificar código funcional durante esta etapa de análisis y especificación.
- No ejecutar el script de migración/ETL potencialmente destructivo.
- No investigar ni ejecutar código, modelos, tablas, rutas, procesos, datos o pruebas de RRHH, nómina, liquidaciones o personas. Se mantienen las exclusiones vigentes.
- No realizar commits, push, merge ni despliegues sin autorización expresa.

## 12. Relación con las siguientes etapas

Este documento alimenta el fortalecimiento de facturación y establece las decisiones que deben coordinarse con el rediseño de pagos. Una vez aprobado el diseño, se podrá elaborar un plan técnico de implementación incremental. Las pruebas funcionales y la aceptación deberán realizarse después, en entornos aislados y con evidencia.

## 13. Fuente y limitaciones

Fuente principal: propuesta funcional de facturación, versión 1.0, diciembre de 2026, proporcionada para el proyecto.

Este análisis organiza y evalúa esa propuesta. No sustituye el documento original, no constituye dictamen jurídico, fiscal ni contable y no certifica el estado actual del código. Toda afirmación sobre la implementación deberá verificarse en la rama `pre-contabilidad` y quedar respaldada por evidencia reproducible.
