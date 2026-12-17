# Por hacer — Evolución del módulo de facturación

> **Proyecto:** Caguayo  
> **Ámbito:** Fase 2 — análisis, especificación y planificación  
> **Estado:** Pendiente de análisis y aprobación  
> **Documento de referencia:** `Propuesta_funcional_facturacion_Caguayo.pdf`, versión 1.0, diciembre de 2026  
> **Rama de trabajo:** `pre-contabilidad`

---

## 1. Propósito

Organizar las actividades necesarias para convertir la propuesta funcional de facturación en una especificación funcional y técnica suficientemente precisa, verificable y aprobada antes de iniciar su implementación.

Este documento es una lista de trabajo de la Fase 2. No representa una autorización para modificar el código, ejecutar migraciones ni cambiar bases de datos.

## 2. Criterio general de trabajo

La propuesta se considera una **base favorable con condiciones**, no un diseño definitivo. Se conservarán sus principios útiles y se completarán las reglas que todavía están abiertas.

Principios que orientarán el análisis:

- Los documentos emitidos deben conservar su integridad e historial.
- Los cobros recibidos deben distinguirse de sus aplicaciones a facturas.
- Los anticipos deben poder identificarse y controlarse por separado.
- Las correcciones deben quedar documentadas y vinculadas al documento original.
- Los saldos deben poder reconstruirse a partir de movimientos válidos.
- La numeración debe ser segura ante operaciones concurrentes.
- Los cálculos monetarios deben ser reproducibles y explícitos.
- Los permisos y controles deben aplicarse en el backend.
- Las integraciones deben utilizar contratos definidos, evitando modificaciones directas de tablas ajenas.
- La evolución debe ser incremental; no se presupone una reescritura completa.

## 3. Trabajo pendiente

### 3.1. Consolidar el diagnóstico del módulo

- [ ] Identificar las funciones y responsabilidades actuales del módulo de facturación en la rama `pre-contabilidad`.
- [ ] Inventariar los documentos, estados, operaciones y relaciones existentes.
- [ ] Identificar qué partes de la propuesta ya están cubiertas por el sistema.
- [ ] Clasificar cada diferencia como existente, incompleta, ausente, contradictoria o pendiente de evidencia.
- [ ] Separar los problemas demostrados de las hipótesis de diseño.
- [ ] Documentar las dependencias relevantes sin investigar ni incorporar componentes excluidos del alcance.
- [ ] Elaborar una matriz de brechas entre situación actual y situación objetivo.

**Resultado esperado:** diagnóstico del módulo sustentado en evidencia de la rama de trabajo.

### 3.2. Definir el ciclo de vida documental

- [ ] Definir los estados documentales y sus transiciones permitidas.
- [ ] Precisar qué operaciones se permiten mientras la factura está en borrador.
- [ ] Definir las condiciones y validaciones para emitir una factura.
- [ ] Establecer qué datos quedan congelados al emitir.
- [ ] Definir el procedimiento de anulación y sus restricciones.
- [ ] Determinar si existe reapertura excepcional y, de existir, limitarla mediante autorización, motivo y auditoría.
- [ ] Diferenciar anulación, rectificación y reverso de cobro.
- [ ] Definir cómo se conserva la relación entre factura original y documentos posteriores.

**Resultado esperado:** tabla de estados, transiciones, permisos, validaciones y efectos de cada operación.

### 3.3. Especificar cobros, aplicaciones y anticipos

- [ ] Definir el registro del cobro recibido como operación independiente.
- [ ] Definir la aplicación total o parcial de un cobro a una o varias facturas.
- [ ] Definir el tratamiento del importe recibido que todavía no se ha aplicado.
- [ ] Precisar cómo se crea, consume, consulta y devuelve un anticipo.
- [ ] Definir reversos totales y parciales sin borrar el movimiento original.
- [ ] Establecer controles para impedir aplicaciones superiores al importe disponible.
- [ ] Definir el tratamiento de cobros duplicados y operaciones repetidas.
- [ ] Definir cómo se gestionan devoluciones y diferencias entre importe recibido e importe aplicado.
- [ ] Establecer la trazabilidad entre cobro, aplicaciones, factura y anticipo.

**Resultado esperado:** reglas de negocio y ejemplos numéricos para cobros, aplicaciones, anticipos y reversos.

### 3.4. Definir el cálculo de saldos y vencimientos

- [ ] Establecer la fórmula oficial del saldo de cada factura.
- [ ] Determinar los efectos de cobros aplicados y documentos rectificativos sobre el saldo.
- [ ] Definir los estados financieros derivados: pendiente, parcialmente pagada, pagada y vencida, según corresponda.
- [ ] Definir fechas de emisión, vencimiento y condiciones de pago.
- [ ] Precisar cómo se calculan los importes vencidos y los días de atraso.
- [ ] Establecer un mecanismo de conciliación entre documentos, movimientos y saldos calculados.
- [ ] Definir cómo detectar y tratar diferencias sin alterar el historial.

**Resultado esperado:** reglas y fórmulas verificables para saldos y vencimientos.

### 3.5. Especificar notas de crédito y débito y otros rectificativos

- [ ] Definir los tipos de documentos rectificativos admitidos.
- [ ] Establecer numeración propia y vínculo obligatorio con el documento original, cuando corresponda.
- [ ] Definir motivos obligatorios y datos que deben conservarse.
- [ ] Establecer límites para rectificaciones parciales y totales.
- [ ] Definir el efecto de cada tipo de rectificación sobre importes, impuestos y saldos.
- [ ] Precisar cuándo corresponde rectificar y cuándo anular.
- [ ] Definir restricciones para evitar rectificar más importe del permitido.
- [ ] Establecer el historial completo de rectificaciones.

**Resultado esperado:** especificación de tipos, reglas, límites y efectos de los documentos rectificativos.

### 3.6. Formalizar reglas monetarias y de cálculo

- [ ] Definir precisión interna para cantidades, precios, bases e importes.
- [ ] Definir decimales permitidos por moneda.
- [ ] Establecer el método de redondeo.
- [ ] Determinar si el redondeo se realiza por línea, por concepto o al total del documento.
- [ ] Definir el orden de aplicación de descuentos, impuestos y retenciones.
- [ ] Precisar bases imponibles, exenciones y tratamientos especiales aplicables.
- [ ] Definir reglas para operaciones en monedas diferentes.
- [ ] Establecer cómo se registra y conserva el tipo de cambio utilizado, cuando proceda.
- [ ] Definir cómo se tratan las diferencias de redondeo.
- [ ] Validar las reglas fiscales y documentales con las disposiciones y políticas aplicables a la organización.

**Resultado esperado:** catálogo de reglas monetarias, fórmulas y ejemplos de cálculo aprobados.

### 3.7. Diseñar numeración y concurrencia

- [ ] Definir series documentales y su ámbito de aplicación.
- [ ] Establecer cuándo se asigna el número definitivo.
- [ ] Definir unicidad y restricciones de numeración.
- [ ] Diseñar la asignación segura ante emisiones concurrentes.
- [ ] Definir el tratamiento de intentos fallidos y números reservados.
- [ ] Establecer controles para impedir duplicidades.

**Resultado esperado:** especificación de series y numeración, incluidos escenarios concurrentes.

### 3.8. Diseñar el modelo de datos objetivo

Evaluar las entidades conceptuales propuestas, sin asumir que todas deban convertirse en tablas nuevas:

- [ ] Factura.
- [ ] ItemFactura.
- [ ] Pago o registro de cobro.
- [ ] AplicacionPago.
- [ ] AnticipoCliente o mecanismo equivalente.
- [ ] DocumentoRectificativo.
- [ ] ItemRectificativo.
- [ ] SerieDocumental.
- [ ] AuditoriaDocumental.
- [ ] EventoOutbox.
- [ ] ArchivoDocumental.

Para cada entidad:

- [ ] Comparar con las estructuras existentes.
- [ ] Definir atributos, tipos, precisión y nulabilidad.
- [ ] Definir claves, relaciones y restricciones.
- [ ] Definir índices necesarios.
- [ ] Definir reglas de conservación e integridad histórica.
- [ ] Identificar migraciones necesarias y sus dependencias.
- [ ] Evaluar riesgos de compatibilidad y reversibilidad.

**Resultado esperado:** modelo lógico y físico propuesto, acompañado de una matriz de correspondencia con el modelo existente.

### 3.9. Definir arquitectura y casos de uso

- [ ] Precisar responsabilidades de presentación, aplicación, dominio e infraestructura.
- [ ] Identificar los casos de uso necesarios: crear borrador, emitir, anular, registrar cobro, aplicar cobro, reversar, gestionar anticipos y emitir rectificativos, entre otros.
- [ ] Definir límites transaccionales y reglas de consistencia.
- [ ] Determinar dónde se necesitan repositorios y unidad de trabajo.
- [ ] Definir validaciones de dominio y errores esperados.
- [ ] Evaluar objetos de valor para importes, monedas, estados y numeración.
- [ ] Diseñar una evolución incremental compatible con el código que se decida conservar.

**Resultado esperado:** arquitectura objetivo y catálogo de casos de uso con responsabilidades y contratos.

### 3.10. Seguridad, permisos y auditoría

- [ ] Definir permisos diferenciados para crear, emitir, anular, rectificar, registrar cobros, aplicar y reversar.
- [ ] Establecer controles de autorización en el backend.
- [ ] Definir operaciones que requieren autorización adicional.
- [ ] Establecer segregación de funciones cuando sea necesaria.
- [ ] Definir los datos mínimos de auditoría: actor, fecha, operación, documento, motivo y resultado.
- [ ] Definir protección contra modificaciones o eliminaciones indebidas del historial.
- [ ] Especificar idempotencia para operaciones sensibles.
- [ ] Definir controles de concurrencia y conflictos de actualización.
- [ ] Especificar protección, acceso y conservación de archivos adjuntos.

**Resultado esperado:** matriz de permisos, controles y eventos auditables.

### 3.11. Definir contratos de integración

- [ ] Identificar qué información debe ofrecer facturación a otros módulos.
- [ ] Definir contratos de consulta y comandos permitidos.
- [ ] Definir eventos de dominio o integración necesarios.
- [ ] Evaluar eventos como FacturaEmitida, FacturaAnulada, CobroRegistrado, CobroAplicado, CobroReversado y DocumentoRectificativoEmitido.
- [ ] Definir contenido, versión, identificador y garantías de entrega de cada evento.
- [ ] Especificar el patrón Outbox si el diagnóstico confirma que es necesario.
- [ ] Definir idempotencia y tratamiento de reintentos.
- [ ] Evitar que otros módulos modifiquen directamente las tablas internas de facturación.
- [ ] Limitar esta actividad al diseño de contratos; no desarrollar ahora todos los consumidores.

**Resultado esperado:** catálogo de contratos y eventos, con reglas de publicación y consumo.

### 3.12. Reportes, consultas y conciliación

- [ ] Identificar consultas operativas necesarias.
- [ ] Definir reportes de facturación, cobros, anticipos y saldos.
- [ ] Definir criterios de filtros, fechas, monedas y estados.
- [ ] Establecer cómo se concilian los saldos con los movimientos.
- [ ] Definir indicadores y totales, con fórmulas y fuentes identificadas.
- [ ] Garantizar que los reportes no alteren los documentos ni los movimientos.

**Resultado esperado:** catálogo de reportes e indicadores con definiciones verificables.

### 3.13. Diseñar el plan de pruebas y aceptación

- [ ] Crear escenarios sintéticos para emisión, anulación y rectificación.
- [ ] Crear escenarios de cobros parciales, múltiples aplicaciones y anticipos.
- [ ] Probar reversos totales y parciales.
- [ ] Probar límites, duplicidades e idempotencia.
- [ ] Probar monedas, precisión y redondeos.
- [ ] Probar numeración concurrente.
- [ ] Probar permisos y trazabilidad.
- [ ] Probar reconstrucción y conciliación de saldos.
- [ ] Definir pruebas de migración sobre una base temporal desechable.
- [ ] Definir resultados esperados y criterios objetivos de aprobación.
- [ ] Asegurar que las pruebas no utilicen datos reales ni servicios externos reales.

**Resultado esperado:** matriz de pruebas con entradas, resultados esperados, entorno, evidencias y criterios de aceptación.

### 3.14. Elaborar el plan de implementación

- [ ] Ordenar las correcciones por prioridad y dependencia.
- [ ] Separar cambios de modelo de datos, backend, interfaz e integración.
- [ ] Identificar riesgos y posibles incompatibilidades.
- [ ] Definir entregables por etapa.
- [ ] Definir estrategia de migración, respaldo y recuperación.
- [ ] Establecer criterios para detener o revertir una etapa.
- [ ] Establecer cómo se documentará y verificará cada cambio.

**Resultado esperado:** plan incremental de implementación, todavía sin ejecutar.

## 4. Prioridades iniciales

La siguiente priorización es provisional y deberá confirmarse después de contrastar la propuesta con el diagnóstico de `pre-contabilidad`.

| Prioridad | Área | Motivo |
|---|---|---|
| P0 | Diagnóstico y reglas de saldos, cobros y anticipos | Son la base de la integridad financiera. |
| P0 | Ciclo de vida documental y numeración | Protege la validez e integridad de las facturas. |
| P0 | Reglas monetarias y rectificaciones | Evita inconsistencias en importes y documentos. |
| P1 | Modelo de datos y transacciones | Permite materializar las reglas de forma consistente. |
| P1 | Seguridad, permisos y auditoría | Protege operaciones y trazabilidad. |
| P1 | Pruebas y criterios de aceptación | Permite demostrar que el diseño funciona. |
| P2 | Contratos de integración y Outbox | Prepara la interoperabilidad sin acoplamiento indebido. |
| P2 | Reportes y analítica | Se apoya en datos y reglas previamente consolidados. |

## 5. Decisiones que requieren aprobación

No deben darse por decididos hasta documentar su justificación y obtener aprobación:

1. Estados definitivos de factura y sus transiciones.
2. Política de anulación, reapertura y rectificación.
3. Fórmula oficial del saldo.
4. Modelo de cobros, aplicaciones y anticipos.
5. Tratamiento de devoluciones y reversos parciales.
6. Monedas admitidas, tipos de cambio y redondeos.
7. Series, numeración y concurrencia.
8. Reglas fiscales y documentales aplicables.
9. Entidades nuevas frente a reutilización de estructuras existentes.
10. Permisos y autorizaciones adicionales.
11. Contratos y eventos de integración.
12. Estrategia de migración y compatibilidad.

## 6. Entregables para dar por terminada esta planificación

La preparación del módulo de facturación estará lista para pasar a implementación cuando existan y estén revisados:

- [ ] Diagnóstico del módulo sustentado en la rama `pre-contabilidad`.
- [ ] Matriz de brechas.
- [ ] Especificación funcional aprobada.
- [ ] Catálogo de estados y transiciones.
- [ ] Reglas de cálculo, saldos, cobros y anticipos.
- [ ] Especificación de rectificaciones y numeración.
- [ ] Modelo de datos objetivo y correspondencia con el actual.
- [ ] Arquitectura y casos de uso.
- [ ] Matriz de permisos y auditoría.
- [ ] Contratos de integración.
- [ ] Matriz de pruebas y criterios de aceptación.
- [ ] Plan incremental de implementación y recuperación.

## 7. Límites y salvaguardas

- El trabajo se realiza exclusivamente sobre la rama `pre-contabilidad`.
- Esta lista corresponde a análisis, especificación y planificación; no autoriza cambios funcionales.
- No se ejecutarán migraciones ni SQL mutante sobre bases reales o compartidas.
- Las pruebas que impliquen escritura, concurrencia o transacciones utilizarán exclusivamente bases temporales verificadas como desechables.
- No se utilizarán datos reales ni se enviarán comunicaciones externas.
- Se respetarán todas las exclusiones de alcance establecidas para el proyecto.
- No se ejecutará el script de migración/ETL potencialmente destructivo.
- No se harán commits, publicaciones ni merges adicionales sin la autorización correspondiente.

## 8. Registro de avance

| Fecha | Actividad | Estado | Evidencia / observaciones |
|---|---|---|---|
| 2026-12-17 | Revisión de la propuesta funcional de facturación | Análisis inicial realizado | Evaluación conversacional; pendiente contraste con el código de `pre-contabilidad`. |
| 2026-12-17 | Organización de actividades de Fase 2 | Documento creado | Esta lista constituye el punto de partida; tareas aún pendientes de ejecución y aprobación. |

---

**Regla de actualización:** cada tarea deberá pasar a completada únicamente cuando exista evidencia revisable y, cuando corresponda, una decisión aprobada. La existencia de código o de un script de prueba no constituye por sí sola evidencia de aceptación.
