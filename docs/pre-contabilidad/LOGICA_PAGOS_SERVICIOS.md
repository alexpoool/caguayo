# Lógica de pagos de servicios

- **Estado:** especificación funcional y plan de trabajo en elaboración.
- **Rama de referencia:** `pre-contabilidad`.
- **Fecha de elaboración:** 2026-12-17.
- **Ámbito:** exclusivamente pagos de facturas de servicios.
- **Documento base:** `docs/pre-contabilidad/LOGICA_PARA_LOS_PAGOS.md`.
- **Estado de implementación:** este documento no implica que las reglas estén implementadas ni autoriza por sí solo cambios funcionales, migraciones o escrituras en bases de datos.

Este documento toma como base las reglas, decisiones y propuestas del documento general de pagos y las adapta al circuito de servicios. En caso de contradicción, prevalecen las decisiones específicas de este documento para pagos de servicios. Los pagos de facturas generales quedan fuera del trabajo funcional y técnico descrito aquí, salvo las consideraciones mínimas necesarias para mantener la separación entre ambos circuitos y la unicidad global de referencias dentro de una misma base de datos.

Las reglas se identifican como **aprobadas**, **pendientes de definición**, **hallazgos estáticos** o **acciones planificadas**. Una observación del código o del esquema no se considera automáticamente una regla de negocio aprobada.

---

## 1. Objetivo y alcance

Definir, investigar, diseñar y preparar la evolución del circuito de pagos de servicios de Caguayo para que permita:

1. Registrar pagos asociados obligatoriamente a facturas de servicios emitidas y elegibles.
2. Distribuir un único pago entre una o varias facturas de servicios del mismo cliente y de la misma moneda.
3. Gestionar pagos parciales y reconstruir los saldos pendientes de cada factura.
4. Detectar pagos indebidos cuando el importe recibido supere el importe que corresponde pagar y devolver el exceso.
5. Anular pagos conservando su historia y revirtiendo todas sus aplicaciones cuando corresponda.
6. Gestionar devoluciones totales o parciales y sus entregas, incluidos los intentos fallidos.
7. Mantener referencias únicas, idempotencia, control de duplicados, permisos, auditoría y traza financiera.
8. Proteger las operaciones ante concurrencia y fallos parciales mediante transacciones atómicas.
9. Separar el circuito de servicios del circuito de pagos generales.

### 1.1. Incluido

- Facturas de servicios.
- Registro de pagos de servicios.
- Aplicaciones de pagos a una o varias facturas de servicios.
- Pagos parciales.
- Saldos y estados de pago de facturas de servicios.
- Pagos indebidos y devoluciones.
- Anulación y corrección de pagos registrados.
- Referencias, normalización, unicidad e idempotencia.
- Detección de posibles duplicados.
- Traza financiera del cliente relacionada con pagos de servicios.
- Permisos, auditoría y comprobantes relacionados con estas operaciones.
- Investigación del modelo actual, backend, frontend, persistencia y pruebas, siempre que puedan aislarse de componentes excluidos.

### 1.2. Fuera de alcance

- Pagos de facturas generales como circuito funcional.
- Unificar pagos generales y pagos de servicios en un único flujo de negocio.
- Anticipos, saldos no aplicados o dinero disponible para futuras facturas.
- Aplicaciones entre facturas de servicios y facturas generales.
- Conversión entre monedas.
- Corrección manual de aplicaciones individuales ya registradas, salvo la reversión integral que forma parte de la anulación del pago.
- Cambios en RRHH, nómina, liquidaciones o personas.
- Investigar, importar, ejecutar o modificar archivos que mezclen pagos de servicios con RRHH, liquidaciones o personas.
- Migrar o depurar datos históricos como parte de este plan, salvo autorización expresa posterior.
- Integraciones bancarias automáticas o confirmaciones externas de devolución no aprobadas.

---

## 2. Conceptos del circuito de servicios

- **Factura de servicios:** documento emitido dentro del circuito de servicios que contiene un importe exigible al cliente.
- **Prefactura:** documento previo a la factura. No constituye pago, anticipo ni saldo disponible.
- **Pago de servicios:** recepción de dinero vinculada a una o varias facturas de servicios.
- **Aplicación:** asignación de una parte del importe recibido a una factura de servicios concreta.
- **Pago parcial:** pago cuya aplicación cubre solo una parte del saldo pendiente de una factura o de varias facturas.
- **Pago indebido:** importe recibido que excede el total que corresponde pagar por las facturas a las que se aplica.
- **Devolución:** salida de dinero de la empresa hacia el cliente, por pago indebido o por anulación.
- **Entrega de devolución:** intento u operación concreta mediante la cual se entrega al cliente una parte o la totalidad de una devolución.
- **Traza financiera del cliente:** historial cronológico de entradas, aplicaciones, devoluciones y reversiones relacionadas con pagos de servicios.
- **Auditoría:** historial de acciones, responsables, fechas y resultados. No equivale a un movimiento monetario.

No se permite mantener dinero recibido sin aplicar a una factura de servicios. Si el importe excede la deuda válida, la diferencia debe tratarse como pago indebido y devolverse. No puede conservarse como anticipo.

---

## 3. Reglas funcionales aprobadas

### 3.1. Separación del circuito de servicios

1. Los pagos de servicios se gestionan mediante un circuito propio, separado del circuito de pagos generales.
2. Un pago de servicios solo puede aplicarse a facturas de servicios.
3. Está prohibido distribuir un mismo pago entre facturas de servicios y facturas generales.
4. Para pagar facturas de ambos ámbitos deben registrarse operaciones independientes en cada circuito.
5. La separación funcional debe reflejarse en las relaciones de datos, validaciones, servicios, rutas y pantallas.
6. La solución técnica concreta todavía debe diseñarse. No se debe asumir que la separación exige duplicar indiscriminadamente toda la infraestructura, ni que permite compartir relaciones de pago y factura sin restricciones.
7. Cualquier componente compartido deberá recibir el ámbito de forma explícita y validar que no se mezclen los tipos de factura.

### 3.2. Cliente

1. Cada pago de servicios pertenece a un único cliente.
2. Un pago puede distribuirse entre una o varias facturas de servicios, siempre que todas pertenezcan al mismo cliente.
3. Todas las facturas seleccionadas deben corresponder al cliente titular del pago.
4. El backend debe validar la pertenencia de cada factura al cliente; no basta con validarlo en la interfaz.
5. Si cambia el cliente durante la preparación de una operación, deben descartarse las facturas seleccionadas previamente.
6. No se permite aplicar un pago a facturas de clientes diferentes.
7. La ruta técnica para determinar el cliente de cada factura de servicios debe investigarse. No se asumirá que siempre puede obtenerse mediante una etapa, porque el esquema observado permite que `factura_servicio.id_etapa` sea nulo.
8. La imposibilidad de resolver inequívocamente el cliente debe bloquear la aplicación hasta que exista una relación de negocio fiable; no se debe inferir el cliente por datos ambiguos.

### 3.3. Moneda

1. Un pago solo puede aplicarse a facturas de servicios cuya moneda sea exactamente la misma que la del pago.
2. No se permiten conversiones ni aplicaciones entre monedas diferentes en esta versión.
3. La conversión monetaria queda fuera del alcance actual y podrá estudiarse en una versión futura.
4. El pago, sus aplicaciones, las devoluciones y las entregas de devolución deben conservar la moneda de origen.
5. La nulabilidad actual de `id_moneda` en el esquema de pagos de servicios es un hallazgo que deberá resolverse en el diseño; no se considera aceptable para una operación nueva si impide identificar la moneda de forma inequívoca.

### 3.4. Importe y distribución

1. El importe recibido debe ser estrictamente mayor que cero.
2. Cada aplicación debe ser estrictamente mayor que cero.
3. No se admiten importes negativos.
4. Cada aplicación individual no puede superar el saldo pendiente de su factura.
5. La suma de las aplicaciones no puede superar el importe recibido.
6. Un pago de servicios puede aplicarse a una o varias facturas de servicios del mismo cliente y de la misma moneda.
7. Una factura puede recibir aplicaciones de varios pagos, siempre que cada pago cumpla las reglas de cliente, ámbito y moneda.
8. Se permiten pagos parciales.
9. Las validaciones deben ejecutarse en backend y dentro de una operación transaccional segura.
10. El importe recibido debe quedar aplicado a las facturas correspondientes. Si existe un exceso, se registra como pago indebido y se devuelve; no puede conservarse dinero no aplicado como anticipo o saldo futuro.
11. La distribución debe identificar inequívocamente el pago, cada factura destino y el importe aplicado a cada una.
12. Si una aplicación de la distribución falla, la operación completa debe revertirse.

**Invariante económico del pago de servicios:**

`importe_recibido = total_aplicado_válido + importe_indebido_pendiente_de_devolver + importe_indebido_ya_devuelto`

Todos los importes deben expresarse en la misma moneda. La implementación deberá definir cómo se representa el importe indebido y cómo se evita que el mismo exceso sea devuelto más de una vez.

### 3.5. Facturas elegibles

Solo se puede aplicar dinero a facturas de servicios que cumplan todas estas condiciones:

- Estén emitidas.
- Estén activas.
- No estén anuladas.
- Tengan saldo pendiente positivo.
- Pertenecen al cliente del pago.
- Utilicen la misma moneda del pago.
- Pertenecen al circuito de servicios.

Las prefacturas no son elegibles. Una factura pagada no admite nuevas aplicaciones. Una factura anulada no admite aplicaciones. El backend debe comprobar estas condiciones al registrar cada aplicación, aunque la factura haya sido seleccionada previamente en la interfaz.

El significado exacto de los estados actuales de `factura_servicio` y sus transiciones deberá confirmarse durante la investigación del backend y del flujo de facturación. No se debe equiparar automáticamente el estado documental de la factura con su estado de pago.

### 3.6. Pagos parciales y estado de la factura

El saldo de cada factura de servicios debe poder reconstruirse a partir de sus aplicaciones válidas y de los ajustes legítimos definidos para la factura.

Estados de pago propuestos:

- **Pendiente:** no tiene importe aplicado.
- **Parcialmente pagada:** tiene importe aplicado y conserva saldo pendiente.
- **Pagada:** el saldo pendiente es cero.
- **Anulada:** estado documental que impide nuevas aplicaciones, conforme al ciclo de vida de la factura.

El estado anulado no debe confundirse con un estado de pago. Una factura anulada debe conservar su historial y sus movimientos relacionados.

La definición exacta de redondeos y tolerancias monetarias deberá respetar la precisión aprobada de dos decimales. No se introducen tolerancias adicionales por esta especificación.

### 3.7. Prohibición de anticipos y tratamiento de prefacturas

1. No se permiten anticipos de clientes en el circuito de pagos de servicios.
2. No se puede registrar una recepción de dinero sin una factura de servicios correspondiente a la que se aplique.
3. No puede quedar un saldo positivo del pago disponible para aplicaciones futuras.
4. La prefactura es un documento previo del proceso de facturación; no es un pago, un anticipo ni un saldo disponible.
5. Las reglas anteriores que permitían anticipos, importes no aplicados o aplicaciones futuras quedan sin efecto.
6. La existencia de un campo actual llamado `monto_disponible` no autoriza a mantener esa semántica. Su eliminación, sustitución o reinterpretación debe decidirse en el diseño, sin ejecutar todavía migraciones.

### 3.8. Pago indebido y devolución

1. Si el dinero recibido supera el importe que corresponde pagar por las facturas de servicios a las que se aplica, el excedente constituye un pago indebido.
2. El excedente no se registra ni conserva como anticipo.
3. La devolución puede ser parcial respecto del pago recibido: se devuelve únicamente la cantidad cobrada en exceso y se conserva como pago válido la cantidad que correspondía a las facturas.
4. También puede realizarse una devolución total del dinero recibido. En ese caso se devuelve el importe completo y se revierten las aplicaciones asociadas.
5. La devolución parcial por pago indebido y la devolución total deben quedar vinculadas al pago original y conservar importe, moneda, fecha de negocio, fecha/hora técnica, medio o método, referencia cuando exista, observaciones, usuario responsable y motivo.
6. La devolución no se registra como un nuevo pago recibido. Es una salida de dinero hacia el cliente.
7. La devolución parcial por exceso no debe confundirse con la anulación total del pago por error en sus datos.
8. El sistema debe impedir que el total de las entregas confirmadas de una devolución supere el importe de esa devolución.
9. Una entrega fallida no se suma al importe devuelto.
10. El procedimiento para representar una devolución parcial del exceso y, además, una eventual devolución total posterior del mismo pago debe diseñarse sin duplicar importes ni permitir devoluciones acumuladas superiores al dinero recibido. Esta combinación requiere especificación técnica antes de implementarse.

### 3.9. Anulación y corrección de un pago

1. Un pago registrado no se elimina físicamente.
2. La anulación se realiza mediante una acción explícita disponible para usuarios autorizados.
3. Para anular un pago es imprescindible introducir una razón obligatoria y no vacía.
4. No se permite anular dos veces el mismo pago.
5. Al anular un pago se revierten todas sus aplicaciones, no solo una parte.
6. Los saldos pendientes de todas las facturas afectadas deben restablecerse por los importes revertidos.
7. La devolución por anulación corresponde al importe total originalmente recibido. Si ya hubo devoluciones parciales del pago indebido, el diseño debe calcular el saldo efectivamente pendiente de devolver para no duplicar salidas; este caso debe quedar resuelto antes de implementar.
8. La anulación, la reversión de todas las aplicaciones y el registro de la obligación de devolución deben formar una operación atómica. Si falla cualquiera de sus partes, no debe quedar aplicada parcialmente.
9. La devolución debe quedar vinculada al pago original y a la anulación. No se crearán devoluciones independientes por cada aplicación revertida.
10. La devolución se identifica como salida de dinero hacia el cliente, no como nuevo pago recibido.

**Corrección de cualquier dato propio del pago (aprobada):**

No se editará directamente ningún dato del pago después de registrarlo. Si existe un error en cualquier dato propio del pago —cliente, importe, moneda, fecha de recepción, tipo/método, referencia, observaciones u otro— se debe:

1. Anular el pago original con motivo obligatorio.
2. Revertir todas sus aplicaciones.
3. Registrar la devolución total que corresponda por el importe recibido, conservando la trazabilidad de cualquier devolución ya ejecutada.
4. Crear un pago nuevo e independiente con los datos correctos y una referencia nueva y única.
5. Conservar el pago original, sus aplicaciones, anulación, devoluciones y eventos de auditoría. No reasignar ni editar el registro original.

La corrección de aplicaciones individuales queda fuera del alcance. La referencia original no se libera después de la anulación.

### 3.10. Ejecución de devoluciones

1. Registrar una devolución u obligación de devolver no significa que el dinero ya se haya entregado al cliente.
2. Una devolución puede ejecutarse mediante una o varias entregas parciales vinculadas a un único registro de devolución.
3. Cada entrega conserva, como mínimo, importe, moneda, fecha de ejecución introducida por el usuario, fecha/hora técnica, medio o método, referencia si existe, observaciones y usuario responsable.
4. El total acumulado de entregas confirmadas no puede superar el importe total de la devolución.
5. El usuario administra el estado de cada intento e indica expresamente si se ejecutó correctamente.
6. El sistema no debe inferir el éxito mediante una integración externa ni considerar ejecutada una entrega por el mero hecho de registrarla.
7. Una entrega confirmada como exitosa se contabiliza en el total devuelto. Una entrega fallida no incrementa ese total y conserva su registro como intento fallido.
8. Un nuevo intento se registra como una nueva entrega, sin borrar ni sobrescribir el intento anterior.
9. El usuario administra el estado general de la devolución: **Pendiente**, **Parcialmente ejecutada** o **Ejecutada**.
10. El sistema valida la coherencia: no puede quedar **Ejecutada** si el importe confirmado es inferior al total; no puede quedar **Pendiente** si ya existe una entrega confirmada.
11. El saldo pendiente se calcula como el importe total de la devolución menos la suma de entregas confirmadas como exitosas.
12. Los intentos de entrega deben ser idempotentes para impedir duplicaciones por reintentos técnicos.

### 3.11. Fechas de negocio y períodos contables

1. La fecha de recepción del pago la introduce el usuario.
2. La fecha de cada aplicación la introduce el usuario.
3. La fecha de la devolución y la fecha de cada entrega las introduce el usuario.
4. El sistema conserva además la fecha/hora técnica de creación y modificación, generada automáticamente.
5. Se permiten fechas de negocio anteriores a la fecha actual siempre que correspondan a un período contable abierto.
6. No se permite registrar un pago con fecha de recepción futura.
7. Se bloquean las operaciones cuya fecha de negocio pertenezca a un período contable cerrado.
8. La regla de períodos cerrados se aplica a la recepción de pagos, aplicaciones y devoluciones.
9. No se establece un procedimiento de excepción para operar dentro de períodos cerrados.
10. No se debe extender automáticamente la prohibición de fecha futura de recepción a las aplicaciones o entregas; el alcance de esa prohibición adicional no ha sido aprobado.

### 3.12. Precisión monetaria

1. Todos los importes se manejarán con exactamente dos cifras decimales.
2. La regla alcanza pagos recibidos, aplicaciones, devoluciones, entregas parciales, saldos y movimientos de la traza financiera.
3. En PostgreSQL se utilizarán tipos decimales exactos, como `NUMERIC`, evitando `FLOAT` y `REAL` para importes financieros.
4. No se introducen tolerancias adicionales.
5. Los cálculos y validaciones deben impedir que los redondeos generen importes aplicados o devueltos superiores a los permitidos.

### 3.13. Datos mínimos del pago y de las aplicaciones

**Pago de servicios:**

- Identificador único.
- Cliente.
- Fecha de recepción introducida por el usuario.
- Importe recibido.
- Moneda.
- Tipo/método de pago, conforme a la decisión que resulte aplicable al circuito de servicios.
- Referencia de pago obligatoria y única.
- Observaciones.
- Usuario autenticado que registra la operación.
- Fecha/hora técnica de registro.
- Estado.
- Ámbito de facturación identificado inequívocamente como servicios.
- Total aplicado válido e importe indebido pendiente/devuelto, con consistencia verificable.
- Clave de idempotencia o referencia técnica equivalente.

**Cada aplicación:**

- Identificador único.
- Pago de origen.
- Factura de servicios de destino.
- Cliente.
- Importe aplicado.
- Moneda.
- Fecha de aplicación introducida por el usuario.
- Usuario responsable.
- Estado.
- Fecha/hora técnica.
- Referencia a la reversión, si se revierte.

La estructura definitiva se decidirá en el diseño. Los campos anteriores expresan información que debe poder conservarse, no una decisión anticipada sobre nombres de columnas o tablas.

### 3.14. Método o medio de pago y campo actual `doc_traza`

En el circuito general se aprobó conservar el mecanismo actual `tipo_pago`, con valor predeterminado `TRANSFERENCIA`, sin crear por ahora un catálogo nuevo. Sin embargo, el esquema inspeccionado del circuito de servicios contiene un campo `doc_traza` y no se ha demostrado que represente el mismo concepto.

Por tanto:

1. No se debe asumir que `doc_traza` equivale a `tipo_pago`.
2. No se debe imponer automáticamente al circuito de servicios el campo ni los valores del circuito general.
3. Se debe investigar el significado funcional de `doc_traza`, su uso en pantallas, backend, reportes y datos.
4. Se debe decidir si representa referencia documental, comprobante, método de pago u otro dato.
5. La decisión sobre el método/medio de pago de servicios queda pendiente hasta completar esa investigación.

### 3.15. Referencia de pago: obligatoriedad, normalización y unicidad

1. Todo pago nuevo debe incluir una referencia introducida por el usuario.
2. La referencia es obligatoria y única globalmente dentro de cada base de datos individual, independientemente del cliente, moneda, método o circuito.
3. Si la referencia ya existe en esa base de datos, el nuevo registro se bloquea sin excepción manual.
4. La referencia no se libera al anular ni devolver un pago.
5. La referencia no se modifica directamente después de registrar el pago.
6. La comparación debe aplicar esta normalización:
   - Rechazar referencias vacías o compuestas solo por espacios.
   - Eliminar espacios al principio y al final.
   - Convertir las letras a mayúsculas.
   - Conservar caracteres internos, incluidos espacios, guiones, barras, puntos y caracteres especiales.
   - Guardar tanto el valor original como el normalizado.
   - Aplicar la misma regla al registrar, consultar y comprobar unicidad.
7. PostgreSQL debe garantizar la unicidad de forma concurrente; una consulta previa en backend no es suficiente.
8. La unicidad es por base de datos individual, no entre bases de datos distintas.
9. Como los circuitos generales y de servicios deben mantener unicidad conjunta dentro de una misma base, dos restricciones independientes sobre dos tablas diferentes no bastan. El diseño debe investigar una estructura compartida de reserva/registro de referencias o una alternativa que garantice la unicidad cruzada sin unificar los registros de pago.
10. No se deben inspeccionar ni modificar los pagos generales para resolver esta cuestión en esta etapa. Solo se documenta el requisito de interoperabilidad futura entre circuitos.
11. No forma parte de este plan normalizar ni revisar referencias de registros históricos.

Ejemplos: `" trf-001 "`, `"Trf-001"` y `"TRF-001"` producen la misma representación `"TRF-001"`. En cambio, `"TRF/001"` y `"TRF-001"` son referencias diferentes.

La referencia de negocio no debe confundirse con la clave técnica de idempotencia.

### 3.16. Detección de posibles pagos duplicados

Se combinan bloqueos técnicos y advertencias heurísticas:

**Bloqueos obligatorios:**

- Clave de idempotencia ya procesada: se devuelve el resultado original si la solicitud es idéntica; si la misma clave se reutiliza con un contenido diferente, se rechaza.
- Referencia normalizada ya existente en la base de datos: se bloquea sin excepción manual.

**Advertencia heurística aprobada:**

1. Ventana inicial de tres días respecto a la fecha de recepción introducida por el usuario.
2. Comparar pagos del mismo cliente, mismo importe y misma moneda, considerando también el método de pago.
3. La coincidencia genera advertencia, no bloqueo automático.
4. Cualquier usuario con permiso de registrar pagos puede continuar después de revisar la advertencia e introducir una justificación obligatoria.
5. La coincidencia, la decisión, la justificación, el usuario y la fecha/hora técnica deben quedar auditados.
6. La ventana de tres días es un valor inicial revisable mediante decisión funcional posterior.

La búsqueda de posibles duplicados se realiza por cliente y pagos, no por factura.

### 3.17. Traza financiera del cliente

Se incorporará o adaptará un historial financiero por cliente que registre cronológicamente los movimientos relacionados con pagos de servicios.

Debe contemplar:

- Pagos recibidos individualmente.
- Aplicaciones de cada pago a facturas de servicios.
- Devoluciones por pago indebido.
- Devoluciones por anulación.
- Entregas parciales y fallidas.
- Reversiones y movimientos compensatorios.

Cada movimiento debe conservar identificador, cliente, tipo y sentido, importe, moneda, fecha de negocio, fecha/hora técnica, usuario responsable, concepto, referencia al pago/aplicación/factura/devolución/anulación y estado.

Reglas de presentación aprobadas:

- Los pagos recibidos se muestran como entradas individuales con referencia, fecha, importe, moneda y método/medio una vez aclarado el significado del dato de servicios.
- Las aplicaciones se muestran como asignaciones del dinero recibido, no como nuevas entradas.
- Las devoluciones se muestran como salidas.
- No se muestran anticipos ni saldos no aplicados, porque no están permitidos.
- Se ofrecen filtros por período de fechas y moneda.
- No se contempla exportación a Excel en esta definición.
- La traza no debe contabilizar dos veces un mismo hecho económico.
- Los movimientos originales no desaparecen por una corrección; se registran reversiones o compensaciones relacionadas.

### 3.18. Permisos

Se reutilizará el mecanismo existente de funcionalidades asignadas a grupos. El backend debe comprobar los permisos; la interfaz solo controla visibilidad y experiencia de usuario.

Funcionalidades aprobadas en la especificación general:

- `pagos_consultar`
- `pagos_registrar`
- `pagos_anular`
- `pagos_devoluciones`

La funcionalidad antigua `pagos_aplicar_anticipos` queda obsoleta para este alcance, porque no existen anticipos. Se deberá diseñar su retirada o sustitución por un permiso específico de aplicaciones de pagos a facturas, sin ejecutar el cambio hasta aprobar el catálogo final.

Reglas:

1. Los permisos se asignan a grupos, no individualmente a usuarios.
2. No se conceden permisos implícitos por el nombre del grupo.
3. El backend valida la autorización en cada operación.
4. Anular un pago y gestionar materialmente las devoluciones son permisos independientes.
5. El usuario responsable se obtiene de la identidad autenticada del backend, no de un identificador libre enviado por el cliente.
6. La consulta de auditoría e historial estará protegida por permisos adecuados.
7. El permiso final para aplicar pagos a facturas de servicios debe quedar definido antes de implementar.

### 3.19. Auditoría contable y trazabilidad

Se mantendrá un historial de auditoría separado de los datos operativos y de la traza financiera.

**Datos mínimos de cada evento:**

- Identificador único del evento.
- Entidad afectada y tipo (pago de servicios, aplicación, devolución o entrega).
- Acción realizada.
- Usuario autenticado responsable o actor técnico claramente identificado.
- Fecha/hora técnica del servidor.
- Fecha de negocio, cuando aplique.
- Datos anteriores y posteriores relevantes.
- Motivo o razón obligatoria cuando corresponda.
- Resultado: completada, rechazada o fallida.
- Referencias a operaciones relacionadas.
- Identificador de correlación/idempotencia cuando corresponda.

**Eventos que deben auditarse:**

- Registro de pago y resultado.
- Rechazo por referencia ya existente.
- Detección de posible duplicado y decisión de continuar o cancelar.
- Justificación de continuación ante coincidencia heurística.
- Reintentos idempotentes sin duplicar entradas financieras.
- Anulación del pago y razón.
- Reversión de aplicaciones.
- Registro de devolución por pago indebido o anulación.
- Creación de entregas e intentos fallidos.
- Cambios de estado de devoluciones.
- Cambios de estado del pago y otras acciones que alteren su ciclo de vida.

**Protección del historial:**

1. Los eventos no se borran ni sobrescriben mediante operaciones ordinarias.
2. Las correcciones se reflejan con nuevos eventos y movimientos compensatorios.
3. Los eventos que forman parte del resultado financiero se escriben en la misma transacción que la operación.
4. Los intentos rechazados o fallidos se conservan con resultado explícito, sin crear movimientos financieros inexistentes.
5. No se confía en un identificador de usuario enviado libremente por el cliente.
6. La consulta del historial está protegida por permisos.
7. Los comprobantes se vinculan mediante identificadores y metadatos; no se almacena su contenido binario dentro del evento de auditoría.
8. La retención y acceso respetan las políticas de seguridad y conservación documental.

**Separación de responsabilidades:**

- **Pago:** datos operativos y estado vigente.
- **Aplicación:** asignación del importe del pago a una factura.
- **Auditoría:** secuencia histórica de acciones y resultados.
- **Traza financiera:** movimientos de dinero y asignaciones.
- **Comprobantes:** documentos vinculados con controles propios.

La auditoría no sustituye la traza financiera, ni sus eventos se cuentan como movimientos monetarios.

---

## 4. Investigación del sistema actual

Esta sección separa los hechos estáticos observados de los aspectos todavía no comprobados. No se deben convertir hallazgos parciales en conclusiones sobre el comportamiento completo del backend.

### 4.1. Hallazgos estáticos ya observados

**Esquema de base de datos**

En `backend/schema.sql`, en el fragmento inspeccionado alrededor de las líneas 990–1075, se observaron estas estructuras:

- `factura_servicio`:
  - `id_factura_servicio` como identificador principal.
  - `id_etapa` nullable.
  - `id_certificacion` nullable.
  - Datos de alcance, código de factura, moneda, fecha, descripción, importe, pagado, observaciones, cuenta de factura, usuario, estado y tipo.
  - `importe` y `pagado` usan `NUMERIC(38,2)`.
- `pago_factura_servicio`:
  - `id_pago_factura_servicio` como identificador principal.
  - `id_factura_servicio` nullable.
  - `monto` y `monto_disponible` como `NUMERIC(38,2)`.
  - `id_moneda` nullable.
  - `fecha` nullable.
  - `doc_traza` como `VARCHAR(100)`, nullable.
  - Relaciones de clave foránea observadas hacia factura de servicios y moneda.

Estos datos describen el esquema observado, no certifican las restricciones completas ni el comportamiento de las operaciones.

**Interfaz**

Se revisaron:

- `frontend/src/app/container/proyectos/PagosFacturaServicioPageContainer.tsx`
- `frontend/src/features/proyectos/ui/PagosFacturaServicioPage.tsx`

Hallazgos estáticos:

1. La pantalla parte de una factura específica.
2. La interfaz observada representa una relación directa de pago con una factura.
3. No se observó en esa pantalla una distribución de un mismo pago entre varias facturas.
4. La interfaz contempla la eliminación física de un pago.
5. Se muestran/usan datos relacionados con `monto_disponible`.
6. `doc_traza` e `id_moneda` aparecen como datos que pueden ser nulos en el esquema.

Estos hallazgos deben contrastarse con el backend y el resto de las pantallas antes de definir el cambio exacto.

### 4.2. Archivos que no deben inspeccionarse ni ejecutarse

Se identificaron archivos centrales del circuito de servicios que están mezclados con lógica de RRHH, liquidaciones o personas:

- `backend/src/dto/servicio_dto.py`
- `backend/src/routes/servicios.py`
- `backend/src/services/servicio_service.py`
- `backend/src/models/servicio.py`
- Migración `add_servicios_tables.py`

No deben abrirse, importarse ni ejecutarse para completar el diagnóstico. Tampoco se deben ejecutar pruebas que los importen indirectamente. La exclusión se mantiene aunque estos archivos contengan lógica de pagos que sería útil revisar.

### 4.3. Investigación pendiente

Antes de diseñar la solución deben investigarse, únicamente mediante archivos y rutas que puedan demostrarse independientes de componentes excluidos:

1. Puntos de entrada reales para registrar, consultar y eliminar pagos de servicios.
2. Relación completa entre factura de servicios, cliente y documentos de origen, sin depender de archivos mixtos.
3. Validaciones de importe, moneda, estado y saldo.
4. Actualización de `factura_servicio.pagado` y significado de `monto_disponible`.
5. Persistencia y transacciones: orden de escrituras, confirmación/rollback y consistencia ante errores.
6. Manejo de excepciones y respuestas HTTP.
7. Autenticación y autorización efectiva de cada operación, sin inspeccionar middleware o módulos excluidos.
8. Uso funcional de `doc_traza`.
9. Consultas de historial y reportes de pagos de servicios.
10. Restricciones, índices, claves foráneas y nulabilidad de las tablas implicadas.
11. Pruebas existentes que puedan ejecutarse de forma aislada y segura.
12. Dependencias indirectas de cada módulo candidato a inspección.

Si un punto solo puede investigarse abriendo o ejecutando un archivo mixto, debe quedar marcado como bloqueado hasta que exista una estrategia segura de aislamiento aprobada. No se debe eludir la restricción.

### 4.4. Estado de conocimiento

| Área | Estado | Observación |
|---|---|---|
| Esquema básico de factura/pago de servicios | Parcialmente observado | Solo fragmento estático de `schema.sql`. |
| Interfaz de pagos de servicios | Parcialmente observada | Se revisaron dos componentes de pantalla. |
| Distribución entre varias facturas | No observada en la pantalla revisada | Requisito nuevo aprobado; backend pendiente. |
| Validaciones backend | Pendiente/bloqueada | Archivos centrales están mezclados con componentes excluidos. |
| Transacciones y concurrencia | Pendiente/bloqueada | No se puede concluir el comportamiento actual. |
| Relación factura-cliente | Pendiente | `id_etapa` es nullable; no asumir ruta única. |
| Método/medio de pago | Pendiente | Significado de `doc_traza` no aclarado. |
| Permisos efectivos | Pendiente | No certificar rutas sin inspección segura del control de acceso. |
| Devoluciones | Pendiente | Debe investigarse si existe estructura reutilizable e independiente. |
| Pruebas dinámicas | Pendiente | No ejecutar suite global ni pruebas con dependencias excluidas. |

---

## 5. Diseño objetivo que se debe preparar

El diseño debe resolver, como mínimo, los siguientes componentes. Esta sección es una lista de trabajo de diseño, no una decisión anticipada de nombres o tablas.

### 5.1. Modelo de pagos de servicios

- Identificar la entidad de pago de servicios y sus datos obligatorios.
- Determinar cómo se identifica inequívocamente el cliente.
- Definir el estado del pago y las transiciones permitidas.
- Eliminar la semántica de anticipos/saldos disponibles.
- Asegurar que moneda y referencia sean obligatorias.
- Conservar fecha de negocio y fecha/hora técnica.

### 5.2. Relación pago–facturas de servicios

- Diseñar una relación que permita un pago con varias facturas.
- Permitir que una factura reciba varios pagos.
- Registrar cada importe aplicado de forma independiente.
- Mantener integridad referencial específica del circuito de servicios.
- Evitar asociaciones con facturas generales.
- Resolver el cliente y moneda de cada factura de manera verificable.
- Garantizar que el conjunto de aplicaciones se registre de forma atómica.

### 5.3. Pago indebido y devoluciones

- Representar el importe válido aplicado y el exceso sujeto a devolución.
- Permitir devolución parcial del exceso.
- Permitir devolución total.
- Diferenciar devolución por pago indebido de devolución por anulación.
- Diseñar entregas parciales, estados y conservación de intentos fallidos.
- Impedir que las devoluciones acumuladas superen el importe que corresponde devolver.
- Resolver correctamente la interacción entre una devolución parcial ya realizada y una anulación posterior.

### 5.4. Referencias e idempotencia

- Garantizar unicidad de referencia normalizada dentro de la base de datos.
- Investigar la estructura compartida que permita unicidad entre circuitos sin unificar sus pagos.
- Diseñar almacenamiento de clave de idempotencia, resultado y huella del contenido de la solicitud.
- Definir la respuesta ante reintentos idénticos y reutilización con contenido diferente.
- Añadir protección concurrente mediante restricciones de base de datos.

### 5.5. Traza financiera y auditoría

- Separar movimientos financieros de eventos de auditoría.
- Relacionar pagos, aplicaciones, devoluciones y reversiones.
- Evitar doble contabilización.
- Conservar el historial original y los intentos fallidos.
- Proteger consultas y documentos adjuntos.

### 5.6. Permisos y experiencia de usuario

- Definir permisos finales para consultar, registrar, aplicar, anular y gestionar devoluciones.
- Validar permisos en backend.
- Diseñar una pantalla para seleccionar varias facturas de servicios del mismo cliente y moneda.
- Mostrar saldo pendiente por factura y total de distribución.
- Impedir selecciones incompatibles.
- Informar de advertencias de posibles duplicados y exigir justificación cuando se continúe.
- Eliminar acciones de borrado físico y controles relacionados con anticipos.
- Diferenciar el registro de la devolución de la confirmación material de cada entrega.

---

## 6. Plan de acciones por etapas

Las etapas deben completarse en orden. No se inicia una etapa que dependa de una investigación bloqueada sin resolver primero esa limitación.

### Etapa 1. Cerrar el diagnóstico seguro

**Acciones:**

1. Elaborar inventario de los archivos del circuito de pagos de servicios.
2. Clasificar cada archivo como independiente, mixto/excluido o pendiente de demostrar.
3. Identificar puntos de entrada y dependencias sin importar la aplicación completa.
4. Inspeccionar solo fragmentos independientes y necesarios del esquema.
5. Investigar el vínculo factura–cliente sin abrir archivos excluidos.
6. Determinar qué información puede verificarse estáticamente y qué queda bloqueado.
7. Documentar cada hallazgo con ruta y evidencia.

**Criterio de salida:** diagnóstico suficiente para describir el circuito actual sin inspeccionar ni ejecutar componentes de RRHH, nómina, liquidaciones o personas. Si no puede alcanzarse, registrar los bloqueos concretos y proponer un aislamiento separado para aprobación.

### Etapa 2. Completar la especificación funcional

**Acciones:**

1. Confirmar el flujo de registro de un pago de servicios.
2. Definir cómo se seleccionan y distribuyen importes entre varias facturas.
3. Formalizar el cálculo de saldos y estados.
4. Especificar pago indebido y devolución parcial/total.
5. Resolver interacción entre devolución parcial y anulación posterior.
6. Definir el ciclo de vida de devoluciones y entregas.
7. Aclarar el significado de `doc_traza` y el dato de método/medio.
8. Definir el permiso específico de aplicación.
9. Resolver reglas de fecha para entregas de devolución, sin extender decisiones no aprobadas.
10. Validar los criterios de aceptación con el usuario.

**Criterio de salida:** no quedan contradicciones entre reglas aprobadas; los asuntos que requieran decisión del usuario están identificados y no se resuelven por suposición.

### Etapa 3. Diseño de datos

**Acciones:**

1. Diseñar entidades y relaciones de pago de servicios y aplicaciones.
2. Diseñar devoluciones y entregas.
3. Definir restricciones de moneda, importes, referencias y estados.
4. Definir cómo se calcula y protege el saldo.
5. Diseñar registro compartido de referencias normalizadas para garantizar unicidad por base de datos entre circuitos.
6. Definir auditoría e historial financiero.
7. Evaluar cómo sustituir `monto_disponible` y resolver nulabilidades.
8. Documentar migraciones propuestas sin ejecutarlas.

**Criterio de salida:** modelo lógico y físico propuesto, restricciones e invariantes documentados, revisión de integridad referencial y compatibilidad futura con el circuito general.

### Etapa 4. Diseño de backend

**Acciones:**

1. Definir servicios de aplicación y repositorios independientes de archivos excluidos.
2. Definir contratos de rutas y DTO específicos.
3. Diseñar validación de cliente, factura, moneda, saldo y ámbito.
4. Diseñar transacciones atómicas para registro y distribución.
5. Diseñar anulación, reversión y devoluciones.
6. Integrar idempotencia y referencias únicas.
7. Diseñar permisos backend.
8. Definir eventos de auditoría y traza financiera.
9. Definir errores de negocio y respuestas de API.

**Criterio de salida:** especificación de contratos y secuencias transaccionales revisada, sin dependencia funcional de módulos excluidos.

### Etapa 5. Diseño de frontend

**Acciones:**

1. Diseñar registro de pago de servicios con selección de una o varias facturas.
2. Filtrar facturas por cliente, ámbito, moneda, estado y saldo.
3. Mostrar importes individuales, total aplicado y cualquier exceso.
4. Bloquear anticipos y selección de facturas generales.
5. Diseñar consulta de pagos y detalle de aplicaciones.
6. Diseñar flujo de anulación.
7. Diseñar gestión de devoluciones y entregas parciales.
8. Mostrar intentos fallidos y saldo pendiente de devolución.
9. Integrar controles de permisos y advertencias de duplicados.

**Criterio de salida:** flujos y estados de interfaz definidos y coherentes con las reglas del backend.

### Etapa 6. Implementación controlada

Solo después de aprobar el diseño y autorizar expresamente la implementación.

**Acciones previstas:**

1. Crear migraciones específicas y revisadas para el circuito de servicios.
2. Implementar modelo de pagos y aplicaciones.
3. Implementar servicios y repositorios.
4. Implementar rutas y DTO.
5. Implementar permisos.
6. Implementar referencias, idempotencia y detección de duplicados.
7. Implementar devoluciones y auditoría.
8. Implementar interfaz y traza financiera.
9. Mantener fuera los archivos y componentes excluidos.
10. No modificar pagos generales salvo el mecanismo mínimo de unicidad compartida que se apruebe expresamente.

**Criterio de salida:** funcionalidades implementadas conforme al diseño, revisión de cambios y pruebas aisladas satisfactorias.

### Etapa 7. Pruebas y validación

**Acciones:**

- Pruebas unitarias de reglas de negocio.
- Pruebas de integración con PostgreSQL desechable y aislado.
- Pruebas de distribución a varias facturas.
- Pruebas de pagos parciales.
- Pruebas de cliente, moneda y ámbito incorrectos.
- Pruebas de factura anulada, pagada o sin saldo.
- Pruebas de pago indebido y devolución parcial/total.
- Pruebas de anulación y reversión completa.
- Pruebas de entregas parciales, fallidas y reintentos.
- Pruebas de unicidad de referencia y concurrencia.
- Pruebas de idempotencia.
- Pruebas de períodos contables.
- Pruebas de permisos backend.
- Pruebas de auditoría y reconstrucción de traza.
- Pruebas de regresión limitadas a módulos independientes del alcance.

**Criterio de salida:** resultados documentados y reproducibles. No ejecutar suite global de pytest ni pruebas que importen componentes excluidos. No utilizar bases de datos reales o compartidas para pruebas mutantes.

### Etapa 8. Revisión y preparación de despliegue

**Acciones:**

1. Revisar migraciones y plan de reversión.
2. Revisar integridad, permisos, auditoría y seguridad.
3. Revisar compatibilidad de referencias con el circuito general.
4. Documentar riesgos y limitaciones restantes.
5. Preparar un plan de despliegue separado de la ejecución.
6. No ejecutar despliegues ni migraciones sin autorización expresa.

**Criterio de salida:** revisión aprobada y plan de despliegue documentado. La aprobación del documento no equivale a autorización de despliegue.

---

## 7. Criterios generales de aceptación

El circuito de pagos de servicios podrá considerarse funcionalmente aceptado cuando se demuestre que:

1. No permite registrar pagos sin factura de servicios asociada.
2. Un pago puede cubrir una o varias facturas de servicios del mismo cliente y moneda.
3. No permite mezclar clientes, monedas ni facturas generales.
4. Cada aplicación es positiva y no supera el saldo pendiente de su factura.
5. La suma aplicada no supera el importe recibido válido.
6. Los pagos parciales y saldos se calculan correctamente.
7. No existen anticipos ni saldos disponibles para aplicaciones futuras.
8. El exceso recibido se identifica como pago indebido y se devuelve.
9. La devolución parcial conserva el importe válido aplicado.
10. La devolución total y la anulación revierten las aplicaciones según las reglas aprobadas.
11. Las devoluciones parciales, entregas y fallos conservan historial y no duplican dinero.
12. Las referencias son obligatorias, normalizadas y únicas dentro de la base de datos, también frente al otro circuito.
13. Los reintentos idempotentes no duplican pagos ni entregas.
14. Las coincidencias heurísticas generan advertencias y justificación auditable.
15. Los importes usan precisión exacta de dos decimales.
16. Las fechas de negocio respetan períodos contables y se conservan separadas de las marcas técnicas.
17. Los permisos se validan en backend.
18. La auditoría y la traza financiera son separadas y reconstruibles.
19. Las operaciones críticas son atómicas y seguras ante concurrencia.
20. Las pruebas se ejecutan en entornos aislados, sin datos reales ni componentes excluidos.

---

## 8. Restricciones de trabajo y seguridad del proyecto

1. Trabajar exclusivamente en la rama `pre-contabilidad`.
2. No comparar con la rama `dev` ni utilizar referencias de esa rama.
3. No inspeccionar, importar, ejecutar ni modificar archivos de RRHH, nómina, liquidaciones o personas.
4. No inspeccionar archivos mixtos que contengan esos componentes, aunque también contengan lógica de pagos.
5. No ejecutar la aplicación completa si su carga importa módulos excluidos.
6. No ejecutar la suite global de pytest.
7. No modificar código funcional, pruebas existentes, configuración, migraciones, workflows o despliegues durante la fase de diagnóstico y diseño.
8. Los scripts nuevos de auditoría estática podrán ubicarse en rutas nuevas y controladas, si son necesarios y seguros.
9. No ejecutar migraciones ni SQL mutante contra bases de datos reales o compartidas.
10. Las pruebas de escritura, transacciones, pagos y concurrencia se realizarán únicamente en PostgreSQL desechable, creado y verificado por un runner aislado.
11. No utilizar datos reales ni exponer secretos.
12. No enviar comunicaciones reales.
13. No borrar, resetear ni sobrescribir cambios locales del usuario.
14. No realizar commits, push o merge sin autorización expresa.
15. La documentación y el diseño no autorizan implementación funcional.
16. Nunca ejecutar `scripts/ejecucion_migracion_etl.py`: conecta a la base `caguayo_sa`, elimina el esquema `public` y recrea estructuras y datos mediante migraciones e ETL.

---

## 9. Decisiones pendientes y riesgos

Los siguientes puntos no deben resolverse por suposición:

1. **Relación factura–cliente:** identificar una ruta fiable para todas las facturas de servicios, incluidas las que no tengan `id_etapa`.
2. **Significado de `doc_traza`:** determinar si es referencia, comprobante, método/medio u otro dato.
3. **Método/medio de pago de servicios:** definirlo después de investigar el uso actual.
4. **Modelo de aplicaciones:** decidir la estructura que soporte una relación de pago con varias facturas de servicios.
5. **`monto_disponible`:** determinar cómo retirarlo o sustituirlo sin conservar anticipos.
6. **`factura_servicio.pagado`:** determinar si es dato derivado, acumulado materializado o valor mantenido por lógica existente.
7. **Estados documentales:** precisar estados válidos y transiciones de factura de servicios.
8. **Pago indebido:** definir la representación de exceso pendiente, devuelto y el caso de devolución parcial seguida de anulación.
9. **Devoluciones:** confirmar si hay estructuras reutilizables independientes y definir su relación con pagos de servicios.
10. **Permisos:** definir el nombre final del permiso de aplicación y retirar la semántica obsoleta de anticipos.
11. **Unicidad de referencias:** diseñar el mecanismo compartido entre circuitos sin investigar ni modificar ahora el circuito general.
12. **Auditoría y traza:** identificar estructuras actuales reutilizables sin depender de archivos excluidos.
13. **Pruebas:** identificar pruebas aislables y definir un entorno PostgreSQL desechable.
14. **Aislamiento del backend:** determinar si es posible extraer la lógica de pagos de servicios de los archivos mixtos mediante una tarea técnica independiente. No se realizará esa extracción sin autorización expresa.

---

## 10. Historial de decisiones

- **2026-12-17:** se establece que el trabajo funcional actual se concentra primero en pagos de servicios; los pagos generales se abordarán por separado.
- **2026-12-17:** aprobada la separación de pagos de facturas generales y facturas de servicios. No se comparte una recepción de dinero entre ambos circuitos.
- **2026-12-17:** aprobada la prohibición de anticipos, pagos sin factura y saldos no aplicados. La prefactura es un documento previo, no un anticipo.
- **2026-12-17:** aprobado que un exceso de dinero recibido constituye pago indebido y debe devolverse, parcial o totalmente, manteniendo las reglas de devolución y trazabilidad.
- **2026-12-17:** aprobado que un pago pueda cubrir varias facturas siempre que sean del mismo cliente y del mismo tipo de factura.
- **2026-12-17:** aplicado al circuito de servicios el requisito de misma moneda y prohibición de conversiones.
- **2026-12-17:** aprobados los pagos parciales y la reconstrucción de saldos mediante aplicaciones válidas.
- **2026-12-17:** aprobada la elegibilidad limitada a facturas emitidas, activas, no anuladas y con saldo pendiente; las prefacturas quedan excluidas.
- **2026-12-17:** aprobado que los pagos registrados no se eliminen físicamente y que la anulación exija razón y conserve el historial.
- **2026-12-17:** aprobada la reversión de todas las aplicaciones al anular un pago y la devolución total que corresponda, con ejecución material controlada mediante entregas.
- **2026-12-17:** aprobadas las entregas parciales de devoluciones, los estados Pendiente, Parcialmente ejecutada y Ejecutada, y la conservación de intentos fallidos.
- **2026-12-17:** aprobada la protección de operaciones concurrentes mediante transacciones atómicas.
- **2026-12-17:** aprobada la traza financiera del cliente, con pagos recibidos individualmente, aplicaciones como asignaciones y devoluciones como salidas. Se aprobaron filtros por período y moneda; no exportación a Excel.
- **2026-12-17:** aprobadas fechas de negocio introducidas por el usuario, fechas anteriores solo en períodos abiertos, prohibición de fecha futura para recepción del pago y bloqueo de operaciones en períodos cerrados.
- **2026-12-17:** aprobada la precisión monetaria de dos decimales y el uso de tipos decimales exactos como `NUMERIC`.
- **2026-12-17:** aprobada la referencia de pago obligatoria, normalizada y única globalmente dentro de cada base de datos individual; no se libera al anular y no se normalizan referencias históricas.
- **2026-12-17:** aprobada una ventana inicial de tres días para advertencias heurísticas de posibles duplicados por cliente, importe, moneda y método; se permite continuar con justificación obligatoria y auditoría.
- **2026-12-17:** aprobada la idempotencia para impedir que los reintentos creen pagos duplicados.
- **2026-12-17:** aprobada la auditoría separada, protegida, cronológica y vinculada a operaciones financieras.
- **2026-12-17:** se constató estáticamente que el esquema actual contiene `factura_servicio` y `pago_factura_servicio`, con campos nullable y `monto_disponible`; este hallazgo requiere diseño, no constituye autorización de migración.
- **2026-12-17:** se constató que la pantalla revisada parte de una factura específica, no muestra distribución múltiple y permite eliminación física; requiere rediseño conforme a las reglas aprobadas.
- **2026-12-17:** se identificaron archivos centrales de servicios mezclados con RRHH/liquidaciones/personas. Se excluyen de inspección y ejecución; las validaciones backend y transacciones permanecen sin verificar.

---

## 11. Estado del documento y control de cambios

Este documento es la referencia específica para investigar, definir y planificar los pagos de servicios. Debe actualizarse conforme se resuelvan los puntos pendientes y se aprueben nuevas decisiones.

Cada actualización debe:

- Indicar si el contenido es una regla aprobada, un hallazgo, una propuesta o una tarea.
- Conservar el historial de decisiones.
- No convertir una hipótesis técnica en una regla funcional.
- No eliminar decisiones anteriores sin explicar cuál las sustituye.
- Mantener separados los pagos de servicios y los pagos generales.
- Respetar las restricciones de seguridad y exclusión del proyecto.

**Próximo paso recomendado:** completar la Etapa 1 del plan, avanzando únicamente con investigación estática segura y registrando de forma explícita los puntos bloqueados por archivos mixtos.
