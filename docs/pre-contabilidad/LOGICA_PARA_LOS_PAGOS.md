# Lógica para los pagos

- **Estado:** especificación funcional en elaboración.
- **Rama de referencia:** `pre-contabilidad`.
- **Fecha de elaboración:** 2026-12-17.
- **Alcance:** pagos separados para facturas generales y facturas de servicios, aplicaciones dentro de cada ámbito, pagos indebidos, devoluciones, anulaciones y trazabilidad financiera.
- **Estado de implementación:** no implementado por este documento.

Este documento recoge las decisiones aprobadas y las propuestas pendientes de aprobación. La sección 10.7 contiene una actualización posterior que prevalece sobre cualquier regla anterior incompatible, especialmente las relativas a pagos comunes entre tipos de factura y anticipos. No autoriza por sí mismo cambios en código, base de datos ni migraciones.

## 1. Objetivo

Gestionar por separado los pagos correspondientes a facturas generales y a facturas de servicios. Cada pago debe quedar aplicado dentro de su propio ámbito, sin compartir una recepción de dinero entre ambos tipos de facturación. El sistema debe conservar la trazabilidad completa del dinero recibido, aplicado y devuelto al cliente. No se permiten anticipos ni importes disponibles para aplicaciones futuras.

## 2. Conceptos

- **Pago recibido:** entrada de dinero procedente de un cliente.
- **Aplicación:** parte de un pago que se asigna al saldo de una factura.
- **Importe no aplicado / anticipo:** parte del dinero recibido que todavía no se ha asignado a facturas.
- **Devolución al cliente:** salida de dinero de la empresa hacia el cliente, por ejemplo como consecuencia de la anulación de un pago.
- **Traza o historial financiero del cliente:** registro cronológico de movimientos de dinero relacionados con el cliente, con sus referencias y datos de origen.

No se permite mantener dinero recibido sin aplicar a una factura. La prefactura es un documento previo y no constituye un anticipo ni un pago.

## 3. Reglas aprobadas

### 3.1. Cliente

1. Cada pago pertenece a un único cliente.
2. Un pago puede distribuirse entre una o varias facturas, siempre que todas pertenezcan al mismo cliente y sean del mismo tipo: generales o de servicios.
3. Todas las facturas de una aplicación múltiple deben pertenecer al cliente titular del pago y al mismo ámbito de facturación del pago.
4. El servidor debe validar la pertenencia de cada factura al cliente; no basta con validarlo en la interfaz.
5. Si se cambia el cliente durante la preparación de una operación, deben descartarse las facturas seleccionadas previamente.
6. No se permite aplicar un pago a facturas de clientes diferentes.

### 3.2. Moneda

1. Un pago solo puede aplicarse a facturas cuya moneda sea exactamente la misma.
2. No se permiten conversiones ni aplicaciones entre monedas diferentes en esta versión.
3. La conversión monetaria queda fuera del alcance actual y podrá estudiarse en una versión futura.
4. El pago, sus aplicaciones y el saldo no aplicado deben conservar su moneda.

### 3.3. Importe y distribución

1. El importe recibido debe ser estrictamente mayor que cero.
2. Cada importe aplicado debe ser estrictamente mayor que cero.
3. No se admiten importes negativos.
4. La suma de las aplicaciones no puede superar el importe recibido.
5. La aplicación a una factura no puede superar el saldo pendiente de esa factura.
6. Un pago puede aplicarse a una o varias facturas del mismo cliente y del mismo tipo de facturación (generales o servicios); nunca puede combinar ambos tipos.
7. Una factura puede recibir aplicaciones de varios pagos, siempre que cada pago cumpla las reglas de cliente, tipo y moneda.
8. Se permiten pagos parciales.
9. Las validaciones deben ejecutarse en el servidor y dentro de una operación transaccional segura.
10. El importe recibido debe quedar aplicado a las facturas que correspondan o, si existe un exceso, el exceso debe tramitarse como pago indebido y devolverse. No puede conservarse dinero no aplicado como anticipo o saldo para operaciones futuras.

**Invariante del pago vigente:**

`importe_recibido = total_aplicado + importe_indebido_pendiente_de_devolver + importe_indebido_ya_devuelto`

Todos los importes deben estar expresados en la misma moneda. La definición operativa de esta igualdad deberá distinguir el importe válido aplicado del exceso sujeto a devolución.

### 3.4. Facturas elegibles

Se adopta la siguiente regla:

- Solo se puede aplicar dinero a facturas emitidas, activas, no anuladas y con saldo pendiente positivo.
- Las prefacturas no son elegibles.
- Una factura pagada no admite nuevas aplicaciones.
- Una factura anulada no admite aplicaciones.
- El sistema debe comprobar estas condiciones al registrar cada aplicación, incluso si la factura fue seleccionada previamente.

### 3.5. Pagos parciales y estado de la factura

El saldo de una factura debe poder reconstruirse a partir de sus aplicaciones válidas y de los ajustes legítimos que se definan para la factura.

Estados de pago propuestos para la factura:

- **Pendiente:** no tiene importe aplicado.
- **Parcialmente pagada:** tiene importe aplicado y conserva saldo pendiente.
- **Pagada:** el saldo pendiente es cero.
- **Anulada:** estado documental que impide nuevas aplicaciones, según las reglas del ciclo de vida de facturas.

El estado anulado no debe confundirse con un estado de pago. Una factura anulada debe conservar su historial y sus movimientos relacionados; no se debe borrar su historia financiera.

La definición exacta de redondeos y tolerancias monetarias deberá ser coherente con la precisión admitida por la moneda y se concretará en la especificación monetaria general.

### 3.6. Dinero no aplicado y anticipos

1. Se permite que el importe recibido sea superior a la suma de los saldos pendientes de las facturas seleccionadas.
2. La diferencia permanece registrada como importe no aplicado del cliente.
3. Ese importe constituye un anticipo o saldo disponible del cliente.
4. El anticipo no se considera una factura pagada.
5. La aplicación posterior de un anticipo a una factura no genera un nuevo ingreso de dinero.
6. El anticipo solo podrá aplicarse a facturas del mismo cliente y de la misma moneda.
7. La política comercial para tratar el anticipo con el cliente queda pendiente de definición. No se decide aquí si se devuelve, se conserva, se compensa o se gestiona de otra manera.
8. El pago puede registrarse aunque todavía no se haya seleccionado ninguna factura o no se aplique importe alguno. En ese caso, el importe recibido se conserva como importe no aplicado/anticipo y queda reflejado en la traza bancaria del cliente.
9. La recepción del dinero se registra una sola vez al registrar el pago. La posterior aplicación total o parcial del anticipo no genera una nueva entrada bancaria ni un nuevo ingreso.

### 3.7. Anulación de pagos y devolución al cliente

1. Un pago registrado no se elimina físicamente.
2. La anulación se realiza mediante una acción explícita disponible para los usuarios autorizados.
3. La anulación estará protegida por la funcionalidad `pagos_anular`, asignada a los grupos autorizados. La autorización para anular será independiente de la autorización para registrar o gestionar materialmente las devoluciones.
4. Para anular un pago es imprescindible introducir la razón de la anulación. El campo será obligatorio y no podrá quedar vacío.
5. La acción de anulación debe generar también un movimiento de pago/devolución al cliente.
6. La devolución debe registrarse tanto en el historial financiero del cliente como en el registro de pagos/movimientos.
7. El movimiento de devolución debe estar vinculado al pago original y a la anulación que lo originó.
8. Deben registrarse el importe, moneda, fecha indicada por el usuario, método o medio, referencia cuando exista, observaciones, usuario responsable y razón de la anulación.
9. Las aplicaciones del pago anulado deben revertirse de forma trazable y los saldos de las facturas deben quedar correctamente restablecidos.
10. No se permite anular dos veces el mismo pago.
11. La anulación y sus efectos financieros deben realizarse de forma atómica: o se registran todos los movimientos y reversiones correspondientes, o no se registra ninguno.
12. La devolución debe quedar identificada como salida de dinero hacia el cliente, no como un nuevo pago recibido.
13. **Al anular un pago se revierten todas sus aplicaciones**, no solo una parte. Los saldos pendientes de todas las facturas afectadas deben restablecerse por los importes revertidos.
14. **La devolución que se registra por la anulación corresponde al importe total originalmente recibido**, incluyendo tanto lo que se había aplicado a facturas como lo que permanecía sin aplicar (anticipo).
15. La anulación, la reversión de todas las aplicaciones y el registro de la devolución total deben formar una única operación atómica. Si falla cualquiera de sus partes, no debe quedar aplicada parcialmente.
16. La devolución total debe quedar vinculada al pago original y a la anulación. No se crearán varias devoluciones independientes para representar cada aplicación revertida.

**Estado material de la devolución:** si el dinero todavía no se ha entregado al cliente, la devolución queda registrada como pendiente de ejecución. Solo se marcará como ejecutada cuando exista confirmación de que la salida de dinero se realizó materialmente. Registrar la anulación o la obligación de devolver no equivale a afirmar que el cliente ya recibió el dinero.

**Ejecución parcial de la devolución (regla aprobada):**

1. Una devolución por anulación se registra por el importe total que corresponde devolver, aunque el dinero se entregue al cliente en varias operaciones.
2. Se permite registrar una o varias entregas parciales vinculadas a esa única devolución.
3. Cada entrega debe conservar, como mínimo, importe, moneda, fecha de ejecución introducida por el usuario, fecha/hora técnica, medio o método, referencia si existe, observaciones y usuario responsable.
4. El total acumulado de las entregas ejecutadas no puede superar el importe total de la devolución.
5. **El usuario administra el estado de cada intento de entrega** e indica expresamente si se ejecutó correctamente. El sistema no debe dar por realizada una devolución solo porque se haya registrado o planificado una entrega, ni inferir automáticamente su éxito mediante una integración externa.
6. Una entrega marcada por el usuario como ejecutada correctamente se contabiliza en el total efectivamente devuelto. Una entrega marcada como fallida no incrementa ese total y conserva su registro como intento fallido.
7. El usuario administra también el estado general de la devolución: **Pendiente**, **Parcialmente ejecutada** o **Ejecutada**. El sistema debe validar que el estado indicado sea coherente con las entregas confirmadas y los importes: no puede quedar **Ejecutada** si el importe confirmado es inferior al total, ni **Pendiente** si ya existe una entrega confirmada. Si hay contradicción, debe impedir el cambio y explicar la diferencia.
8. El saldo pendiente de devolución se calcula como el importe total menos la suma de las entregas que el usuario confirmó como ejecutadas correctamente.
9. Cada intento de entrega debe registrarse de forma atómica y no podrá duplicarse por reintentos. Un nuevo intento se registra como una nueva entrega, sin borrar ni sobrescribir el intento anterior.
10. No se crearán devoluciones independientes por cada entrega parcial: todas las entregas pertenecen a la devolución total originada por la anulación del pago.

### 3.8. Concurrencia y transacciones

1. Debe impedirse que dos operaciones simultáneas apliquen más dinero que el saldo disponible de una factura.
2. Las validaciones de saldo, la creación del pago, sus aplicaciones y la actualización de los saldos derivados deben quedar protegidas por una transacción atómica.
3. Si una parte de la operación falla, toda la operación debe revertirse.
4. El diseño debe utilizar mecanismos adecuados de PostgreSQL para evitar condiciones de carrera, por ejemplo bloqueos de filas o actualizaciones condicionales y restricciones apropiadas.
5. No se confiará en una validación previa realizada únicamente por la interfaz o por una consulta sin protección transaccional.

### 3.9. Fechas

1. La fecha de recepción del pago la introduce el usuario.
2. La fecha de cada aplicación la introduce el usuario.
3. La fecha de la devolución al cliente la introduce el usuario.
4. El sistema debe conservar además la fecha y hora técnica en que cada registro fue creado y, cuando corresponda, modificado. Esta marca técnica sirve para auditoría y no sustituye la fecha de negocio introducida por el usuario.
5. La validación de fechas permitidas y la posibilidad de registrar movimientos con fecha anterior o futura quedan pendientes de una regla general.

### 3.10. Datos del pago

Como mínimo, el registro de pago debe conservar:

- Identificador único.
- Cliente.
- Fecha de recepción introducida por el usuario.
- Importe recibido.
- Moneda.
- Tipo o método de pago.
- **Referencia de pago obligatoria**, introducida por el usuario y única globalmente.
- Observaciones.
- Usuario que registra la operación.
- Fecha y hora técnica de registro.
- Estado.
- Total aplicado, importe recibido y, cuando exista exceso, importe indebido pendiente y devuelto, con consistencia verificable.
- Tipo de facturación al que pertenece el pago: general o servicios.

### 3.11. Datos de cada aplicación

Cada aplicación debe conservar:

- Identificador único.
- Ámbito/tipo de facturación (general o servicios), coherente con el pago y la factura.
- Pago de origen.
- Factura de destino.
- Cliente al que corresponde.
- Importe aplicado.
- Moneda.
- Fecha de aplicación introducida por el usuario.
- Usuario responsable.
- Estado.
- Referencia a la reversión, si se revierte.

### 3.12. Historial financiero del cliente (traza)

Se incorporará un historial financiero por cliente que registre cronológicamente los movimientos de dinero relacionados con él. Debe contemplar, como mínimo:

- Pagos recibidos del cliente.
- Aplicaciones de pagos a facturas.
- Importes que permanecen como anticipos/saldos no aplicados.
- Aplicaciones posteriores de anticipos.
- Devoluciones o pagos realizados al cliente.
- Anulaciones y reversiones relacionadas.

Cada movimiento debe conservar los datos necesarios para identificarlo y auditarlo:

- Identificador del movimiento.
- Cliente.
- Tipo y sentido del movimiento (entrada o salida).
- Importe y moneda.
- Fecha de negocio introducida por el usuario.
- Fecha y hora técnica de registro.
- Usuario responsable.
- Concepto o descripción.
- Referencia al pago, aplicación, factura, devolución o anulación que lo originó.
- Estado del movimiento.
- Razón y observaciones cuando correspondan.

El historial debe permitir reconstruir el saldo disponible del cliente por moneda, sin mezclar monedas. Los movimientos originales no deben desaparecer al realizar una corrección: se deben registrar movimientos compensatorios o reversos relacionados.

Debe evitarse contabilizar dos veces el mismo hecho económico: por ejemplo, la recepción del pago se registra como entrada una sola vez; sus aplicaciones son asignaciones internas de ese importe, no nuevos ingresos.

**Presentación aprobada en la traza bancaria:**

- Los pagos recibidos se mostrarán como entradas individuales, con su referencia, fecha, importe, moneda y método.
- El saldo disponible como anticipo/importe no aplicado se mostrará por separado y calculado por moneda a partir de los movimientos. No se registrará como una segunda entrada de dinero.
- Las aplicaciones se mostrarán como movimientos diferenciados que explican cómo se distribuye el dinero recibido, sin contabilizarlas como nuevas entradas.

## 4. Propuestas para prevenir pagos duplicados

No existe un único criterio infalible para detectar duplicados. Una referencia bancaria puede faltar, repetirse o ser distinta para una misma operación. Se propone combinar varias medidas:

### 4.1. Referencia de pago obligatoria y única globalmente (aprobado)

1. Todo registro de pago debe incluir una **referencia de pago obligatoria**, introducida por el usuario.
2. La referencia debe ser única en todo el sistema: no puede repetirse aunque cambien el cliente, la moneda, el método o cualquier otro dato del pago.
3. Si ya existe un pago con esa referencia, el nuevo registro se bloquea obligatoriamente. No se permite autorizar manualmente la repetición.
4. La unicidad se conserva durante toda la vida del registro. Anular un pago, registrar una devolución o corregirlo no libera su referencia ni permite reutilizarla.
5. La referencia no puede modificarse directamente después de registrar el pago. Cualquier procedimiento excepcional de corrección que se defina deberá conservar la referencia original y su trazabilidad, sin hacerla reutilizable.
6. El backend debe comprobar la referencia y PostgreSQL debe garantizar la unicidad mediante una restricción apropiada. La protección debe soportar registros simultáneos; una consulta previa por sí sola no es suficiente.
7. La comparación debe aplicar la normalización aprobada que se especifica a continuación.


**Normalización aprobada de la referencia de pago:**

1. Rechazar referencias vacías o compuestas únicamente por espacios.
2. Eliminar los espacios al principio y al final.
3. Convertir las letras a mayúsculas antes de comparar y almacenar la representación normalizada.
4. Conservar los caracteres internos, incluidos espacios, guiones, barras, puntos y otros caracteres especiales. No eliminarlos ni sustituirlos automáticamente.
5. Guardar la referencia original introducida por el usuario y su representación normalizada.
6. Aplicar exactamente la misma normalización al registrar, consultar y comprobar la unicidad.
7. Garantizar la unicidad global sobre la representación normalizada mediante una restricción de PostgreSQL, además de la validación en backend.

Ejemplos: `" trf-001 "`, `"Trf-001"` y `"TRF-001"` producen la misma representación normalizada `"TRF-001"` y no pueden registrarse como referencias distintas. En cambio, `"TRF/001"` y `"TRF-001"` se consideran referencias diferentes, porque los caracteres internos se conservan.
La referencia de pago es un identificador de negocio introducido por el usuario. No debe confundirse con la clave técnica de idempotencia, que protege los reintentos de una misma solicitud.

### 4.2. Advertencia por coincidencia de datos

Antes de guardar, advertir si existe un pago con combinación coincidente o muy similar de:

- Cliente.
- Importe.
- Moneda.
- Fecha de recepción.
- Tipo o método de pago.
- Referencia externa, si existe.

Esta coincidencia debe generar una advertencia y permitir al usuario revisar el registro anterior. No debe bloquear automáticamente todos los casos, porque dos pagos legítimos pueden compartir importe y fecha.

### 4.3. Idempotencia de la operación

Cada solicitud de registro debe llevar una clave de idempotencia única generada para esa operación. Si una misma solicitud se reintenta por pérdida de conexión o doble pulsación, el servidor debe devolver el resultado de la operación original en lugar de crear otro pago.

Esta protección es especialmente importante en aplicaciones móviles o conexiones inestables.

### 4.4. Confirmación ante coincidencias

Si se detecta una posible coincidencia, mostrar los datos no sensibles del movimiento anterior y solicitar confirmación o revisión. **Regla aprobada:** cualquier usuario que tenga asignada la funcionalidad `pagos_registrar` puede decidir continuar con el registro de un pago marcado como posible duplicado, siempre que introduzca una justificación obligatoria. No se requiere una funcionalidad adicional ni un grupo especial para esta excepción. La decisión, justificación, usuario, fecha/hora técnica y pago coincidente deben quedar registrados.

Esta autorización solo permite continuar ante coincidencias probables o posibles. No permite saltarse los bloqueos técnicos: una clave de idempotencia ya procesada ni una referencia de pago que ya exista pueden duplicarse mediante confirmación manual. La referencia de pago repetida siempre provoca un bloqueo obligatorio.

### 4.5. Registro de intentos

Registrar los intentos rechazados por duplicidad técnica o las confirmaciones de posibles duplicados, sin crear movimientos financieros adicionales.

### 4.6. Política propuesta para prevenir duplicados

Se recomienda adoptar los siguientes controles complementarios:

1. **Idempotencia obligatoria en el registro:** cada intento lógico de crear un pago debe llevar una clave de idempotencia única. La clave se guarda con el resultado de la operación. Si llega otra solicitud con la misma clave, el servidor devuelve el pago ya creado y no vuelve a registrar el importe. La misma clave no puede reutilizarse con datos diferentes; en ese caso se rechaza la solicitud.
2. **Referencia de pago obligatoria y única globalmente (aprobado):** cada pago debe llevar una referencia introducida por el usuario. La referencia no puede repetirse en ningún otro pago del sistema, sin excepciones por cliente, moneda, método, proveedor o estado. La unicidad debe garantizarse en backend y PostgreSQL, incluso ante concurrencia. La referencia permanece reservada después de la anulación y no se puede editar directamente ni reutilizar.
3. **Detección de coincidencias probables:** antes de confirmar, buscar pagos del mismo cliente con igual moneda e importe y fechas cercanas; comparar también método y referencia. La ventana temporal debe ser configurable y definirse durante el diseño. La coincidencia es una alerta, no una prueba concluyente.
4. **Revisión humana (aprobado):** mostrar al usuario una advertencia con los datos necesarios del posible pago coincidente, sin revelar información de otros clientes. Cualquier usuario con la funcionalidad `pagos_registrar` podrá cancelar el registro o continuar. Para continuar deberá introducir una justificación obligatoria. La decisión, la justificación, el usuario, la fecha/hora técnica y la coincidencia detectada quedarán auditados. Esta facultad no permite omitir bloqueos por idempotencia o por referencias externas cuya unicidad esté garantizada.
5. **Protección contra doble pulsación y reintentos:** deshabilitar temporalmente la confirmación mientras se procesa la solicitud en la interfaz, sin depender de ello como control de integridad; la protección definitiva será la idempotencia del servidor.
6. **Auditoría:** conservar los eventos de coincidencia detectada, decisión tomada, usuario, fecha/hora técnica y justificación cuando se autorice continuar. Los intentos idempotentes repetidos deben quedar identificables sin crear movimientos financieros adicionales.
7. **Ámbito de búsqueda:** comprobar duplicados entre los pagos del cliente y no solo entre las aplicaciones de una factura. Un pago puede distribuirse entre varias facturas, por lo que la detección no debe depender de una factura concreta.
8. **No borrar para corregir:** si un duplicado se confirma después del registro, se resolverá mediante el procedimiento de anulación/reverso aprobado, nunca eliminando el registro ni alterando silenciosamente su importe.

**Criterio aprobado:** bloquear obligatoriamente la repetición de una clave de idempotencia ya procesada y de cualquier referencia de pago ya registrada. La referencia de pago es obligatoria y única globalmente, y no puede reutilizarse ni siquiera después de anular el pago. Para coincidencias heurísticas basadas en cliente, importe, moneda, fecha y método, emitir advertencia. Cualquier usuario con `pagos_registrar` podrá continuar si aporta una justificación obligatoria, que quedará auditada. La excepción nunca permite repetir una referencia.


## 5. Propuestas adicionales para completar la lógica

Las siguientes medidas se proponen para aprobación:

1. **Autorización mediante funcionalidades y grupos (aprobado):** reutilizar el mecanismo de autorización existente en Caguayo. Incorporar al catálogo oficial las funcionalidades `pagos_consultar`, `pagos_registrar`, `pagos_aplicar_anticipos`, `pagos_anular` y `pagos_devoluciones`. Asignarlas a grupos mediante la administración existente; no crear un sistema paralelo de permisos individuales. La consulta, el registro, la aplicación de anticipos, la anulación y la gestión de devoluciones son autorizaciones independientes. El frontend podrá adaptar la visibilidad de las acciones, pero el backend debe comprobar la funcionalidad requerida en cada endpoint y rechazar las operaciones no autorizadas. No se concederán permisos financieros implícitamente por el nombre del grupo; deben estar asignados expresamente. Las operaciones deben registrar al usuario autenticado responsable.
2. **Separación entre anulación y devolución material:** mantener estados distintos para la solicitud/registro de anulación y para la devolución efectivamente ejecutada.
3. **Saldo por moneda:** mostrar y calcular anticipos y saldos del cliente por moneda, nunca mediante una suma entre monedas diferentes.
4. **Integridad de aplicaciones:** impedir que una aplicación pertenezca a un pago de un cliente y a una factura de otro, incluso ante llamadas directas a la API.
5. **Corrección de datos de un pago registrado (aprobado):** ningún dato propio del pago se editará directamente después de registrarlo. Si se detecta un error en cualquier dato —cliente, importe, moneda, fecha de recepción, tipo o método, referencia, observaciones u otro campo del registro— se aplicará siempre este procedimiento: (a) anular el pago original indicando obligatoriamente el motivo; (b) revertir todas sus aplicaciones conforme al procedimiento de anulación ya definido; (c) registrar la devolución total correspondiente al importe originalmente recibido, incluido cualquier importe no aplicado, en la moneda original; y (d) registrar un pago nuevo e independiente con todos los datos correctos y una referencia de pago nueva, obligatoria y única. El pago original y el nuevo conservarán sus respectivos registros y trazabilidad; no se reasignará ni editará el original. La referencia del pago anulado permanece reservada y no puede reutilizarse. Este procedimiento se limita a los datos del registro del pago; no define la corrección de errores propios de las aplicaciones, que queda fuera del alcance de esta especificación.
6. **Conciliación:** ofrecer consultas que comparen importe recibido, aplicaciones, saldo no aplicado y devoluciones, identificando diferencias.
7. **Comprobantes y adjuntos:** estudiar la conservación de comprobantes de transferencia o recibos, con permisos y trazabilidad.
8. **Cierre de períodos:** definir si los usuarios pueden registrar pagos o devoluciones con fecha de negocio perteneciente a períodos cerrados.
9. **Búsqueda del historial:** permitir consultar movimientos por cliente, período, moneda, tipo, factura, referencia y estado.
10. **Auditoría de cambios:** conservar quién realizó cada acción y cuándo, incluyendo anulaciones, reversiones y cambios de estado.

## 6. Decisiones pendientes

| Tema | Estado |
|---|---|
| Política comercial de anticipos frente al cliente | Pendiente |
| Permisos y condiciones para anular pagos | Aprobado: funcionalidad independiente `pagos_anular`, asignada mediante grupos; separada de la gestión material de devoluciones |
| Estados de la devolución (pendiente, parcialmente ejecutada, ejecutada) y resultado de cada intento | Aprobado: el usuario informa el estado y confirma si cada entrega fue exitosa; los intentos fallidos se conservan sin sumarse al total devuelto |
| Política de bloqueo/excepción para posibles duplicados | Aprobado: referencia de pago obligatoria y única globalmente, sin reutilización tras anulación; bloqueo de duplicados técnicos; ante coincidencias heurísticas, cualquier usuario con `pagos_registrar` puede continuar con justificación obligatoria y auditoría |
| Reglas de fechas anteriores/futuras y períodos cerrados | Pendiente |
| Precisión, redondeo y tolerancias por moneda | Pendiente de especificación monetaria |
| Normalización de la referencia de pago | Aprobado: recortar espacios exteriores, convertir a mayúsculas, conservar caracteres internos y aplicar unicidad global sobre el valor normalizado |
| Autorizaciones de pagos | Aprobado: funcionalidades independientes `pagos_consultar`, `pagos_registrar`, `pagos_aplicar_anticipos`, `pagos_anular` y `pagos_devoluciones`, asignadas a grupos y verificadas en backend |
| Adjuntos y comprobantes | Propuesta pendiente |
| Consultas y conciliación | Propuesta pendiente |
| Política de edición/corrección después del registro | Aprobado: ningún dato del pago se edita directamente; se anula el original, se revierten sus aplicaciones, se registra la devolución total y se crea un pago nuevo con referencia nueva y única. La corrección de aplicaciones queda fuera de alcance |

## 7. Ejemplo integral

Un cliente tiene dos facturas activas en CUP:

- Factura A: saldo pendiente de 1 000 CUP.
- Factura B: saldo pendiente de 500 CUP.

El cliente realiza un pago de 2 000 CUP.

El sistema registra una sola entrada de dinero de 2 000 CUP y permite estas aplicaciones:

- 1 000 CUP a la factura A.
- 500 CUP a la factura B.
- 500 CUP permanecen como anticipo no aplicado del cliente.

El historial financiero del cliente muestra la entrada de 2 000 CUP, las dos aplicaciones y el saldo disponible de 500 CUP. Las aplicaciones no se cuentan como nuevas entradas de dinero.

Si posteriormente se aplican 300 CUP del anticipo a otra factura elegible del mismo cliente y en CUP, el anticipo disponible pasa a 200 CUP. No se registra otro pago recibido.

Si el pago original se anula, el sistema no lo borra. Debe exigir una razón, revertir todas las aplicaciones (1 000 CUP y 500 CUP), restablecer los saldos de ambas facturas y registrar una única devolución por los 2 000 CUP completos, incluidos los 500 CUP que permanecían como anticipo. La devolución queda vinculada al pago original. Si el dinero aún no se entregó, su estado será pendiente; solo pasará a ejecutada cuando se confirme la devolución material.

## 8. Límites y orden de trabajo

- Esta especificación no autoriza todavía la implementación.
- No se deben ejecutar migraciones ni operaciones mutantes contra bases de datos reales o compartidas durante el diagnóstico.
- Antes de implementar, contrastar estas reglas con el modelo actual de pagos y facturas de la rama `pre-contabilidad`.
- Diseñar el modelo de pagos, aplicaciones, devoluciones e historial del cliente antes de modificar servicios o rutas.
- Definir restricciones de base de datos y estrategia transaccional antes de programar.
- Preparar pruebas con datos sintéticos en PostgreSQL desechable y aislado.
- Mantener fuera del alcance RRHH, nómina, liquidaciones y personas, así como cualquier archivo o flujo que dependa de esos componentes.

## 9. Historial de decisiones

- **2026-12-17:** aprobada la distribución de un pago entre varias facturas del mismo cliente, siempre que todas sean del mismo tipo de facturación y moneda; se prohíbe mezclar facturas generales y de servicios en un mismo pago.
- **2026-12-17:** aprobada la restricción de misma moneda entre pago y factura; conversión aplazada a futuras versiones.
- **2026-12-17:** aprobados los pagos parciales y la reconstrucción de saldos mediante aplicaciones válidas.
- **2026-12-17:** aprobado conservar el importe sobrante como anticipo no aplicado; su tratamiento comercial queda pendiente.
- **2026-12-17:** aprobada la regla de facturas elegibles: emitidas, activas, no anuladas y con saldo pendiente; prefacturas excluidas.
- **2026-12-17:** aprobado que los pagos registrados no se eliminen físicamente y que su anulación exija razón y genere un movimiento de devolución al cliente.
- **2026-12-17:** aprobada la regla de anulación total: revertir todas las aplicaciones del pago y registrar una devolución por el importe total recibido, incluyendo el anticipo no aplicado. La devolución queda pendiente hasta confirmar su ejecución material.
- **2026-12-17:** aprobada la ejecución parcial de una devolución total mediante varias entregas vinculadas a un único registro; se controlan los importes ejecutados y pendientes, con estados pendiente, parcialmente ejecutada y ejecutada.
- **2026-12-17:** aprobado que el usuario gestione los estados de la devolución e indique expresamente si cada intento de entrega se ejecutó correctamente; los intentos fallidos se conservan y no se contabilizan como dinero devuelto.
- **2026-12-17:** aprobada la necesidad de proteger las operaciones frente a concurrencia mediante transacciones atómicas.
- **2026-12-17:** aprobada la incorporación de un historial financiero por cliente con entradas, aplicaciones, anticipos y salidas.
- **2026-12-17:** acordado que las fechas de negocio las introduce el usuario, conservando además marcas técnicas de auditoría.
- **2026-12-17:** aprobada la prohibición de editar directamente el importe, cliente o moneda de un pago registrado; los errores se resolverán mediante un procedimiento de corrección auditable que conserve el registro original.
- **2026-12-17:** aprobada la autorización de pagos mediante funcionalidades independientes asignadas a grupos, reutilizando el mecanismo existente de Caguayo: `pagos_consultar`, `pagos_registrar`, `pagos_aplicar_anticipos`, `pagos_anular` y `pagos_devoluciones`. El backend verificará los permisos y la autorización para anular será independiente de la gestión material de devoluciones.
- **2026-12-17:** aprobada la detección automática de posibles pagos duplicados. La referencia de pago es obligatoria, la introduce el usuario, es única globalmente y no puede reutilizarse incluso después de anular el pago; su repetición se bloquea sin excepción manual. Ante coincidencias heurísticas por otros datos, cualquier usuario con `pagos_registrar` puede continuar con justificación obligatoria y auditoría.
- **2026-12-17:** aprobada la normalización de la referencia de pago: rechazar valores vacíos, recortar espacios exteriores, convertir letras a mayúsculas, conservar los caracteres internos sin eliminarlos ni sustituirlos, guardar el valor original y el normalizado, y garantizar la unicidad global sobre el normalizado.
- **2026-12-17:** aprobado que un pago pueda registrarse sin aplicaciones a facturas; el importe no aplicado queda reflejado como anticipo en la traza bancaria del cliente y su aplicación posterior no genera una nueva entrada de dinero.
- **2026-12-17:** aprobada la presentación separada en la traza bancaria de los pagos recibidos, el saldo disponible como anticipo por moneda y las aplicaciones, que se muestran como asignaciones del dinero recibido y no como nuevas entradas.
- **2026-12-17:** aprobado que cualquier error en cualquier dato de un pago ya registrado se corrija anulando el pago original, revirtiendo sus aplicaciones, registrando la devolución total en la moneda original y creando un nuevo pago independiente con una referencia nueva y única. No se editará ni reasignará el registro original; la corrección de aplicaciones queda fuera del alcance.

- **2026-12-17:** aprobada una ventana inicial de tres días para advertencias heurísticas de posibles pagos duplicados: comparar pagos del mismo cliente, moneda e importe, considerando también el método de pago. La coincidencia genera advertencia y revisión humana, no bloqueo automático; continuar requiere justificación obligatoria por un usuario con `pagos_registrar` y queda auditado.


## 10. Decisiones aprobadas: precisión, fechas, métodos de pago y auditoría

Esta sección complementa y prevalece sobre cualquier propuesta o estado pendiente anterior que contradiga estas decisiones.

### 10.1. Precisión monetaria (aprobada)

1. Todos los importes del módulo de pagos se manejarán con exactamente dos cifras decimales.
2. La regla alcanza pagos recibidos, aplicaciones, anticipos/importes no aplicados, devoluciones, entregas parciales, saldos y movimientos de la traza bancaria.
3. En PostgreSQL se utilizarán tipos decimales exactos, como `NUMERIC`, evitando `FLOAT` y `REAL` para importes financieros.
4. Las operaciones deberán validar y conservar la precisión de dos decimales. No se introducen tolerancias adicionales en esta decisión.

### 10.2. Fechas de negocio y períodos (aprobado)

1. Se distingue la fecha de negocio introducida por el usuario de la fecha/hora técnica generada automáticamente por el servidor.
2. Se permiten fechas de negocio anteriores a la fecha actual siempre que correspondan a un período contable abierto.
3. No se permite registrar un pago con fecha de recepción futura.
4. Se bloquean las operaciones cuya fecha de negocio pertenezca a un período contable cerrado.
5. La regla de períodos cerrados se aplica a las fechas de recepción de pagos, aplicaciones y devoluciones.
6. La fecha/hora técnica de creación y los eventos posteriores se conservan automáticamente y no se sustituyen por la fecha de negocio.
7. Una operación registrada hoy con fecha de negocio anterior conserva ambas fechas, de modo que se puede conocer cuándo ocurrió económicamente y cuándo fue introducida en el sistema.
8. No se establece en esta decisión un procedimiento de excepción para operar dentro de períodos cerrados.

### 10.3. Método de pago: reutilización del sistema actual (aprobado)

1. No se creará por ahora un catálogo nuevo de métodos de pago ni se incorporarán nuevos valores por decisión de esta especificación.
2. Se conservará el mecanismo que utiliza actualmente Caguayo: el campo `tipo_pago` de texto, con el valor predeterminado `TRANSFERENCIA`.
3. La implementación del nuevo modelo de pagos deberá mantener compatibilidad con los valores y usos existentes, sin inventar ni imponer un catálogo distinto.
4. El método de pago se mantiene como dato separado de la moneda, la referencia del pago y la cuenta bancaria relacionada.
5. Cualquier cambio futuro del catálogo o de los valores admitidos requerirá una decisión funcional específica.

### 10.4. Auditoría contable y trazabilidad (aprobado)

Se adopta la recomendación de mantener un historial de auditoría separado de los datos operativos del pago. La auditoría debe permitir reconstruir quién hizo qué, cuándo, sobre qué operación, con qué datos y con qué resultado.

**A. Datos mínimos del evento de auditoría**

Cada evento debe conservar, como mínimo:

- Identificador único del evento.
- Identificador y tipo de la entidad afectada (pago, devolución, entrega de devolución u otro registro perteneciente al alcance de pagos).
- Tipo de evento/acción realizada.
- Usuario autenticado responsable; cuando corresponda, actor técnico claramente identificado.
- Fecha y hora técnica generada por el servidor.
- Fecha de negocio de la operación, cuando exista.
- Datos anteriores y posteriores relevantes para comprender el cambio, evitando duplicar innecesariamente información sensible.
- Motivo, razón u observación obligatoria cuando la regla de negocio lo exija.
- Resultado de la operación: completada, rechazada o fallida.
- Referencias a las operaciones relacionadas (pago original, anulación, devolución, entrega, referencia duplicada o intento relacionado).
- Identificador de correlación/idempotencia cuando sea necesario para reconstruir una solicitud y sus reintentos.

**B. Eventos que deben auditarse**

Como mínimo:

- Registro de un pago y resultado de la operación.
- Rechazo por referencia de pago ya existente.
- Detección de posible duplicado y datos de la coincidencia identificada.
- Decisión de cancelar o continuar ante una posible coincidencia; si continúa, guardar la justificación obligatoria.
- Intentos repetidos de una solicitud idempotente y respuesta asociada, sin crear entradas financieras duplicadas.
- Anulación del pago, razón, usuario y resultado.
- Registro de la devolución total vinculada a la anulación.
- Creación de cada entrega/intentona de devolución y su resultado (exitosa o fallida), conservando los intentos fallidos.
- Cambios del estado general de la devolución y validaciones de coherencia.
- Cambios de estado del pago y demás acciones que alteren su ciclo de vida.
- Acciones de consulta o exportación solo cuando una obligación de control o seguridad lo requiera; no se impone aquí una auditoría indiscriminada de cada lectura.

**C. Integridad y protección del historial**

1. Los eventos de auditoría no se borran ni se sobrescriben como consecuencia de una corrección del pago.
2. La aplicación no ofrecerá operaciones ordinarias para modificar o eliminar eventos históricos.
3. Las correcciones se reflejarán mediante nuevos eventos y operaciones compensatorias relacionadas, conservando el registro original.
4. Los eventos se generarán dentro de la misma transacción que la operación financiera cuando formen parte de su resultado atómico. Si falla la operación, no debe quedar un evento que afirme falsamente que se completó.
5. Los intentos rechazados o fallidos que deban auditarse se conservarán con resultado explícito, sin crear movimientos financieros que no ocurrieron.
6. Se registrará siempre el usuario responsable a partir de la identidad autenticada del backend; no se confiará en un identificador de usuario enviado libremente por el cliente.
7. La consulta del historial estará protegida por permisos y deberá permitir reconstruir cronológicamente la historia de cada pago y sus operaciones relacionadas.
8. Los comprobantes y documentos justificativos, cuando se incorporen, se vincularán mediante identificadores y metadatos; la auditoría registrará su incorporación o cambio sin guardar el contenido binario dentro del evento.
9. El acceso a datos de auditoría y su retención deberán respetar las políticas de seguridad, protección de información y conservación documental de la organización.

**D. Separación de responsabilidades de datos**

- **Pago:** conserva los datos operativos actuales del registro y su estado vigente.
- **Evento de auditoría:** conserva la secuencia histórica e inmutable de acciones y resultados.
- **Traza bancaria del cliente:** conserva los movimientos financieros y sus relaciones, permitiendo reconstruir entradas, aplicaciones, anticipos y salidas.
- **Comprobantes/evidencias:** se almacenan como documentos vinculados, con sus propios controles de acceso y metadatos.

La auditoría no sustituye la traza bancaria: la primera explica las acciones y responsabilidades; la segunda representa los movimientos financieros. Tampoco se deben contar eventos de auditoría como movimientos monetarios.

**E. Límites**

Estas decisiones especifican la información y los controles que deberá soportar el diseño. No autorizan todavía cambios en código, migraciones ni escrituras en bases de datos reales o compartidas. La implementación deberá diseñarse y probarse en un entorno PostgreSQL desechable y aislado conforme a las restricciones generales del proyecto.

### 10.5. Actualización del estado de decisiones

Quedan aprobados:
- Precisión monetaria de dos decimales para todos los importes del módulo.
- Fechas anteriores permitidas solo en períodos abiertos.
- Prohibición de fecha futura para la recepción de pagos.
- Bloqueo de operaciones con fecha perteneciente a períodos cerrados.
- Conservación separada de fecha de negocio y fecha/hora técnica.
- Continuidad del campo/mecanismo actual `tipo_pago`, sin crear un catálogo nuevo.
- Auditoría separada, cronológica, protegida y vinculada a las operaciones, con los datos y eventos descritos en esta sección.


### 10.6. Ventana temporal para posibles pagos duplicados (aprobada)

1. Se establece una **ventana inicial de tres días** para la detección heurística de posibles pagos duplicados.
2. La comparación se realizará entre pagos del **mismo cliente**, con el **mismo importe** y la **misma moneda**, considerando también el **método de pago** (`tipo_pago`).
3. La ventana se calculará tomando como referencia la fecha de recepción del pago introducida por el usuario. Se considerarán coincidencias dentro de un intervalo de tres días respecto a esa fecha.
4. Una coincidencia con estos criterios generará una **advertencia de posible duplicado** para que el usuario revise el movimiento anterior. No será un bloqueo automático.
5. Cualquier usuario con la funcionalidad `pagos_registrar` podrá continuar después de revisar la advertencia, siempre que introduzca una justificación obligatoria. La decisión, justificación, usuario, fecha/hora técnica y pago coincidente deberán quedar registrados en la auditoría.
6. Esta regla heurística no permite repetir una referencia de pago normalizada ni una clave de idempotencia ya procesada: esos casos continúan siendo bloqueos técnicos obligatorios, sin excepción manual.
7. Los tres días constituyen el valor inicial aprobado. La ventana podrá revisarse mediante una decisión funcional posterior, sin alterar los bloqueos de referencia e idempotencia.


### 10.7. Separación de pagos por tipo de factura y tratamiento del pago indebido (aprobado; prevalece sobre reglas anteriores)

Esta decisión actualiza y sustituye cualquier regla anterior incompatible de este documento.

**A. Separación entre facturas generales y facturas de servicios**

1. Las facturas generales y las facturas de servicios se gestionan por separado a efectos de pagos.
2. Debe existir un mecanismo de pago propio para las facturas generales y otro para las facturas de servicios. No se comparte una recepción de dinero entre ambos ámbitos.
3. Un pago registrado en el ámbito de facturas generales solo puede aplicarse a facturas generales.
4. Un pago registrado en el ámbito de facturas de servicios solo puede aplicarse a facturas de servicios.
5. Se prohíbe distribuir un mismo pago entre facturas generales y facturas de servicios, aunque pertenezcan al mismo cliente y tengan la misma moneda.
6. Se mantienen las reglas de cliente y moneda dentro de cada ámbito: el pago debe corresponder al cliente de la factura y utilizar exactamente la misma moneda. No se permiten conversiones.
7. Esta separación funcional no determina todavía si se implementarán tablas, servicios o componentes de código independientes o compartidos. Esa decisión técnica queda pendiente del diseño.

**B. Prohibición de anticipos e importes no aplicados**

1. No se permiten anticipos de clientes en el módulo de pagos.
2. No se puede registrar una recepción de dinero sin una factura correspondiente a la que se aplique.
3. No puede quedar un saldo positivo del pago disponible para aplicaciones futuras.
4. La prefactura es un documento previo del proceso de facturación; no es un pago, un anticipo ni un saldo disponible. Su tratamiento y eventual paso a factura deben respetar el flujo documental correspondiente.
5. Las reglas anteriores de este documento que describen anticipos, importes no aplicados, aplicaciones futuras o saldos disponibles quedan sin efecto.

**C. Exceso recibido: pago indebido**

1. Si el dinero recibido supera el importe que corresponde pagar por la factura, el excedente constituye un pago indebido. No se registra ni conserva como anticipo.
2. El excedente debe devolverse al cliente. La devolución puede ser parcial respecto del pago recibido: se devuelve únicamente la cantidad cobrada en exceso y se conserva como pago válido la cantidad que correspondía a la factura.
3. También puede realizarse una devolución total del dinero recibido. En ese caso se devuelve el importe completo y se revierten las aplicaciones asociadas, de modo que el documento recupere el saldo que corresponda.
4. La devolución parcial por pago indebido y la devolución total deben quedar vinculadas al pago original y conservar importe, moneda, fecha de negocio, fecha/hora técnica, medio o método, referencia cuando exista, observaciones, usuario responsable y motivo.
5. La devolución no se registra como un nuevo pago recibido. Es una salida de dinero hacia el cliente.
6. La devolución parcial no debe confundirse con la anulación total del pago por error en sus datos. Si se corrige cualquier dato propio del pago registrado, continúa aplicándose el procedimiento ya aprobado: anular el pago original, revertir todas sus aplicaciones, devolver el importe total recibido y registrar un pago nuevo con referencia nueva y única.
7. Se conservan las reglas aprobadas para devoluciones: registro no eliminable, razón/motivo obligatorio cuando corresponda, autorización mediante permisos, auditoría, vínculo al pago de origen, ejecución en una o varias entregas parciales, conservación de intentos fallidos y estados Pendiente, Parcialmente ejecutada y Ejecutada con validación de coherencia.
8. El sistema debe impedir que el total de las entregas confirmadas de una devolución supere el importe de esa devolución. Una entrega fallida no se suma al importe devuelto.

**D. Reglas anteriores que quedan sustituidas**

Quedan expresamente sin efecto las reglas anteriores que permitían:
- Aplicar un mismo pago a varias facturas de tipos distintos.
- Registrar pagos sin factura o sin aplicación.
- Mantener anticipos o importes no aplicados.
- Aplicar anticipos posteriormente.
- Mostrar anticipos/saldos disponibles y sus aplicaciones futuras en la traza bancaria.
- Devolver obligatoriamente el importe total recibido cada vez que exista un exceso de cobro, cuando el caso sea un pago indebido parcial y se conserve como válido el importe correcto.

Se mantienen las reglas compatibles ya aprobadas: referencia obligatoria y única dentro de cada base de datos individual, normalización de referencia, importes con dos decimales, fechas de negocio y técnicas, métodos de pago actuales, idempotencia, detección heurística de duplicados, permisos, auditoría, transacciones atómicas y prohibición de eliminar físicamente pagos. La regla de corrección de datos del pago sigue exigiendo anulación y devolución total del pago original.


### 10.8. Distribución de un pago entre varias facturas del mismo ámbito (aprobado)

Esta decisión concreta la cardinalidad de los pagos dentro de la separación establecida en la sección 10.7 y prevalece sobre cualquier interpretación anterior incompatible.

1. Un único pago puede cubrir una o varias facturas.
2. Todas las facturas cubiertas por ese pago deben pertenecer al mismo cliente.
3. Todas deben ser del mismo tipo de facturación: exclusivamente facturas generales o exclusivamente facturas de servicios.
4. Todas deben utilizar la misma moneda del pago. No se permiten conversiones ni mezcla de monedas.
5. Un pago general puede distribuirse entre varias facturas generales del mismo cliente; un pago de servicios puede distribuirse entre varias facturas de servicios del mismo cliente.
6. Está prohibido incluir facturas generales y de servicios en una misma distribución, aunque sean del mismo cliente y moneda. Para cubrir ambos ámbitos deben registrarse pagos independientes, cada uno en su circuito.
7. Cada aplicación debe identificar de forma inequívoca el pago y la factura de destino, y conservar el importe, moneda, fecha de negocio, usuario y trazabilidad correspondientes.
8. La validación de cliente, tipo de factura, moneda, elegibilidad y saldo pendiente se realizará en backend para cada factura y dentro de una transacción atómica. Si una aplicación de la distribución falla, la operación completa debe revertirse.
9. La separación funcional de los circuitos debe mantenerse en el diseño de datos y en las relaciones de aplicación. La solución técnica concreta (tablas de aplicaciones independientes u otra estructura con integridad referencial equivalente) queda pendiente del diseño; no se autoriza una relación polimórfica que permita asociar incorrectamente pagos y facturas de ámbitos distintos.
10. Se mantienen los límites aprobados: cada aplicación debe ser positiva y no superar el saldo de su factura; la suma aplicada no puede superar la parte válida del importe recibido. Cualquier exceso se trata como pago indebido conforme a la sección 10.7, no como anticipo ni saldo disponible.

### 10.9. Devoluciones parciales, anulación y registro de entregas (decisión aprobada; sustituye las reglas incompatibles de 10.7.C.7-8)

1. Un pago registrado nunca se elimina físicamente. Toda devolución conserva el vínculo con el pago original y la razón obligatoria.
2. Se distinguen dos operaciones: devolución parcial y anulación completa. La anulación revierte la totalidad del importe del pago que todavía no haya sido devuelto; no se puede anular dos veces.
3. Al registrar una devolución parcial, el usuario selecciona las aplicaciones/facturas afectadas y el importe que se revierte de cada aplicación. La suma de las reversiones debe coincidir exactamente con el importe de la devolución.
4. Ninguna reversión puede superar el importe de la aplicación original que todavía no haya sido revertido. El backend bloquea el pago y las aplicaciones durante la operación y ejecuta todas las reversiones en una única transacción.
5. Las aplicaciones originales no se eliminan ni se modifican. Cada reversión se conserva como un registro independiente, vinculado a la devolución y a la aplicación original. El saldo pagado de cada factura se reduce por el importe revertido correspondiente.
6. La anulación completa debe revertir todas las aplicaciones que todavía permanezcan vigentes y devolver el importe pendiente completo del pago.
7. Registrar una devolución crea la obligación de devolver el importe indicado. La devolución puede tener una o varias entregas parciales.
8. Registrar una entrega significa que el dinero ya fue devuelto correctamente al cliente. No existe una confirmación posterior, estado de intento fallido ni registro de intentos fallidos. Cada entrega registrada se suma inmediatamente al importe efectivamente devuelto.
9. El estado de la devolución se calcula automáticamente a partir de las entregas:
   - PENDIENTE: no existe ninguna entrega.
   - PARCIALMENTE_EJECUTADA: existen entregas, pero queda importe pendiente.
   - EJECUTADA: las entregas cubren exactamente el importe total de la devolución.
10. El importe pendiente es el total de la devolución menos la suma de sus entregas. El sistema impide registrar una entrega superior a ese saldo.
11. Los registros de devolución y sus entregas deben aparecer en la página general de pagos como movimientos vinculados al pago original. Se muestran importe, razón, fecha y estado, y se puede consultar el detalle completo.
12. En el historial de pagos de cada factura aparecen las devoluciones que afectan a esa factura. El importe mostrado en ese historial es únicamente el revertido de esa factura, aunque la devolución afecte a varias facturas. Se identifica el pago original, la razón, la fecha, el estado y las entregas.
13. Las acciones de distribución, devolución parcial y anulación se gestionan desde la vista detalle del pago. En la lista general, seleccionar un pago abre su detalle.
14. No se permite borrar ni modificar silenciosamente una devolución o entrega ya registrada. Cualquier corrección posterior debe conservar el registro original y dejar una traza de auditoría.


## Estado técnico de la idempotencia de pagos y distribuciones

La implementación en `pre-contabilidad` aplica las siguientes reglas:

1. El frontend genera una clave UUID por cada operación lógica de registro y conserva esa clave mientras el formulario permanece abierto, incluidos los reintentos tras un error de comunicación. Al limpiar el formulario para iniciar una operación nueva, genera otra clave.
2. El backend busca primero la clave de idempotencia antes de comprobar nuevamente los saldos. Si encuentra un pago creado por el mismo usuario y todos los datos del encabezado y de sus distribuciones coinciden, devuelve el pago existente sin repetir movimientos ni actualizar otra vez los saldos.
3. Si la clave ya existe, pero el usuario o cualquier dato del pago/distribución difiere, la solicitud se rechaza con HTTP 409. La clave no puede reutilizarse para modificar una operación.
4. Las claves de las distribuciones se derivan de la clave del pago y del identificador estable de la obligación cobrable (`clave_pago:id_factura_cobro`). No dependen del orden en que el frontend envíe las facturas.
5. La creación del pago y todas sus distribuciones continúa siendo una única transacción. Las restricciones únicas existentes en PostgreSQL para `pago.clave_idempotencia` y `distribucion_pago.clave_idempotencia` protegen también frente a solicitudes simultáneas.
6. Los endpoints de registro general y registro desde una factura utilizan el mismo comportamiento. El endpoint desde factura no debe rechazar un reintento por saldo agotado antes de consultar la clave: el primer intento pudo haber aplicado ya ese saldo.
7. La referencia normalizada conserva su unicidad independiente. Una clave nueva no permite repetir una referencia de pago ya utilizada.

Las distribuciones no tienen actualmente un endpoint independiente: se crean atómicamente junto con el pago. Por tanto, su idempotencia queda subordinada a la clave de la operación de pago, con una clave derivada individual para cada factura cobrable.

Esta mejora utiliza las restricciones de unicidad ya existentes y no requiere una migración de base de datos.
