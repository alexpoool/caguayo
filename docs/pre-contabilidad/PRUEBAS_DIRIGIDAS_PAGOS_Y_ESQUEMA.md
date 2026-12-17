# Pruebas dirigidas de pagos y esquema — Fase 1

**Estado:** protocolo pendiente de ejecución por OpenCode.  
**Rama prevista:** `pre-contabilidad`.  
**Alcance:** investigación técnica y pruebas aisladas; no autoriza cambios funcionales.  
**Documento de resultados:** `docs/pre-contabilidad/RESULTADOS_DE_LA_PRUEBA_FASE_1.md`.  
**Acta:** actualizar el estado y los pendientes en `docs/pre-contabilidad/CIERRE_FASE_1.md`, sin declarar cerrada la fase.

---

## 1. Objetivo

Obtener evidencia reproducible y suficiente para decidir cómo corregir los riesgos abiertos de integridad de pagos y la posible deriva entre los modelos SQLModel y las migraciones Alembic.

Esta batería amplía y verifica de forma independiente los hallazgos sintéticos ya documentados en H-016 y H-004. No se debe asumir que aquellos resultados son correctos sin reproducirlos.

La batería debe responder:

1. ¿Las rutas de pagos están protegidas por autenticación y autorización cuando se carga la aplicación completa?
2. ¿Se impiden sobrepagos, incluidos los concurrentes?
3. ¿Se valida la moneda y el estado de la factura antes de aceptar un pago?
4. ¿Existe idempotencia o protección contra referencias duplicadas?
5. ¿Las operaciones de crear, actualizar y eliminar pagos mantienen atomicidad y trazabilidad?
6. ¿Los tipos, precisión, escala, restricciones, índices, valores por defecto y demás objetos del esquema coinciden entre modelos y migraciones?
7. ¿Puede reconstruirse el estado financiero de una factura a partir de sus pagos sin inconsistencias?

## 2. Salvaguardas obligatorias

### 2.1 Prohibición de cambios

OpenCode debe trabajar en modo auditoría. No debe modificar:

- Código de producción.
- Archivos de pruebas existentes ni crear/modificar pruebas automatizadas dentro de `backend/tests`.
- Modelos, DTO, servicios, rutas, repositorios o configuración.
- Migraciones, esquema o datos de bases de datos persistentes.
- Workflows, dependencias o archivos de despliegue.

No debe corregir hallazgos durante esta ejecución. Debe documentarlos y proponer la corrección por separado.

No realizar commits, push, merges, despliegues ni operaciones Git destructivas.

### 2.2 Bases de datos

- Usar exclusivamente una base PostgreSQL desechable, creada para esta batería y claramente identificada.
- Antes de conectar, demostrar y registrar el host, puerto, nombre de base y usuario (sin mostrar contraseñas ni cadenas de conexión completas).
- Rechazar la ejecución si el destino no puede demostrarse como desechable.
- No usar bases de desarrollo compartidas, pruebas compartidas ni producción.
- No ejecutar migraciones contra una base persistente.
- No ejecutar `SQLModel.metadata.create_all` contra una base compartida.
- No ejecutar pruebas que puedan alcanzar una base por defecto, una URL codificada o un servicio local no identificado.
- Después de cada escenario, comprobar que los datos sintéticos quedaron aislados y eliminar únicamente la base desechable creada para esta batería.

### 2.3 Exclusión absoluta de RRHH

RRHH queda completamente fuera del alcance. No inspeccionar ni ejecutar código, tablas, modelos, rutas, pruebas, migraciones, datos, fixtures, hooks o procesos de RRHH. No usar datos personales, laborales, nóminas ni expedientes.

Liquidaciones y personas también quedan fuera hasta demostrar su independencia y recibir autorización expresa. Si una dependencia impide aislar esta batería, detener la prueba y documentar el bloqueo sin investigar el componente excluido.

No ejecutar la suite global ni hooks/conftest que puedan operar sobre tablas fuera del alcance. Inspeccionar primero el mecanismo de arranque de pruebas y utilizar selección aislada. Si no puede garantizarse el aislamiento, no ejecutar.

### 2.4 Datos y comunicaciones

Usar únicamente datos sintéticos. No enviar notificaciones, correos, mensajes ni solicitudes de pago reales. No usar credenciales reales en los informes. Redactar tokens, secretos, URLs con credenciales y datos sensibles.

## 3. Preparación y evidencia inicial

Antes de las pruebas, registrar:

- Fecha y hora con zona horaria.
- SHA de HEAD, rama y estado de trabajo.
- Versión de Python, PostgreSQL, SQLAlchemy, SQLModel, Alembic y pytest.
- Sistema operativo y limitaciones relevantes.
- Archivos y funciones exactas inspeccionadas.
- Tablas y migraciones incluidas, justificando por qué pertenecen al flujo de pagos o al esquema económico incluido.
- Identificación de la base desechable y evidencia de que no es persistente.
- Comandos exactos ejecutados y código de salida.

No incluir módulos, tablas ni nombres internos de RRHH en el inventario o informe.

## 4. Batería A — seguridad de las rutas de pagos

### A-01. Inventario de rutas

Identificar las rutas reales del router de pagos y su método HTTP. Revisar dependencias de autenticación/autorización, middleware y verificaciones dentro de los manejadores.

Como mínimo, verificar las operaciones equivalentes a:

- Crear pago.
- Consultar pagos de una factura.
- Eliminar/anular pago.

Registrar ruta, método, mecanismo de protección y archivo/línea. No concluir que una ruta es pública únicamente porque no tenga un `Depends` visible: revisar también dependencias del router, middleware y validaciones internas.

### A-02. Prueba HTTP sin credenciales

Cargar la aplicación completa en un entorno aislado, sin módulos ni datos fuera del alcance. Para cada ruta:

- Enviar petición sin token.
- Enviar token inválido.
- Enviar token válido de usuario sin permiso, si existe ese perfil.
- Enviar token válido con permiso, si puede crearse de forma sintética.

**Resultado deseado:** las operaciones protegidas rechazan solicitudes anónimas y usuarios sin autorización con el código y contrato de seguridad definido por el sistema. No se debe aceptar una respuesta 2xx para una operación no autorizada.

Si la aplicación completa no puede cargarse sin tocar componentes excluidos, detener A-02. No sustituirla por una app mínima y presentar el resultado como validación integral. Puede conservarse una prueba aislada como evidencia auxiliar, claramente etiquetada.

## 5. Batería B — integridad de pagos

Usar facturas y pagos sintéticos. Registrar el estado inicial y final de cada escenario. Verificar tanto la respuesta del servicio/API como las filas persistidas y el saldo calculado.

### B-01. Pago parcial y pago total

1. Crear factura sintética de 1000.00 en una moneda definida.
2. Registrar pago parcial de 400.00.
3. Verificar total pagado 400.00 y saldo 600.00.
4. Registrar pago de 600.00.
5. Verificar total pagado 1000.00 y saldo cero.

**Resultado deseado:** los importes y saldos coinciden exactamente, con precisión monetaria de dos decimales.

### B-02. Sobrepago secuencial

Intentar registrar 0.01 por encima del saldo pendiente.

**Resultado deseado:** rechazo transaccional; no se crea un pago parcial ni se altera el saldo de factura.

### B-03. Importes inválidos

Probar cero, negativo, más de dos decimales y valores límite razonables.

**Resultado deseado:** se aplican las reglas de validación monetaria definidas. No aceptar silenciosamente importes inválidos ni redondeos no documentados. Registrar si la regla de dos decimales y ROUND_HALF_UP se cumple o si existe una política distinta.

### B-04. Sobrepago concurrente

1. Crear factura de 1000.00.
2. Preparar dos transacciones concurrentes independientes, cada una intentando pagar 600.00.
3. Sincronizar ambas para que compitan sobre el mismo saldo.
4. Ejecutar repetidamente con concurrencia controlada.
5. Consultar pagos persistidos y saldo final.

**Resultado deseado:** como máximo se acepta un pago de 600.00; el total pagado nunca supera 1000.00. La operación debe protegerse mediante mecanismo transaccional adecuado, no solo mediante una lectura previa del saldo.

Registrar número de repeticiones, estrategia de sincronización, aislamiento de transacción, bloqueos utilizados y resultado de cada ejecución. No declarar resuelto el problema con una sola ejecución.

### B-05. Moneda incompatible

Intentar pagar una factura con una moneda distinta a la moneda de la factura/operación.

**Resultado deseado:** rechazo, salvo que exista una conversión explícita, autorizada y trazable que forme parte del dominio. Si hay conversión, registrar tasa, fecha, origen y moneda de liquidación.

### B-06. Factura anulada o no pagable

Intentar pagar facturas sintéticas en estados anulada, cancelada, borrador y cualquier otro estado que el dominio considere no pagable.

**Resultado deseado:** solo se aceptan pagos para estados que la regla de negocio autorice explícitamente. Registrar la matriz estado/resultado y la regla que la respalda.

### B-07. Referencia duplicada e idempotencia

Enviar dos veces la misma operación con la misma referencia externa/clave de idempotencia. Repetir también una petición idéntica simulando timeout del cliente y reintento.

**Resultado deseado:** un único efecto económico. La repetición debe devolver el resultado previo o un conflicto controlado; nunca duplicar el importe.

Si el sistema no dispone de referencia única ni clave de idempotencia, documentarlo como riesgo de diseño. No inventar una clave ni modificar el esquema.

### B-08. Atomicidad al crear un pago

Provocar fallos controlados en puntos de persistencia mediante mocks/inyección de fallos en un entorno aislado:

- Antes de persistir el pago.
- Después de persistir el pago, antes de actualizar el saldo de factura.
- Durante el commit.
- Durante cualquier registro de auditoría asociado.

**Resultado deseado:** la operación completa se confirma o se revierte como una unidad. Nunca debe quedar pago persistido con saldo de factura desactualizado, ni saldo actualizado sin pago correspondiente.

Diferenciar claramente una excepción simulada en el código de una caída real de PostgreSQL. No afirmar que se probó una caída real si no ocurrió.

### B-09. Borrado, anulación y reversión

Inspeccionar la semántica de eliminación de pagos. Probar sobre datos sintéticos qué ocurre con un pago confirmado.

**Resultado deseado:** los hechos económicos confirmados no desaparecen sin rastro. Si se permite corregir, debe existir una operación de anulación/reversión trazable con motivo, actor y fecha, y el saldo debe reconstruirse correctamente.

No modificar el comportamiento. Si el diseño actual elimina físicamente, documentar el efecto y el riesgo.

### B-10. Reconstrucción del saldo

Crear una secuencia sintética de pagos válidos, anulaciones/reversiones y rechazos. Comparar:

- Suma de pagos efectivos.
- Saldo almacenado en factura.
- Saldo calculado independientemente desde los movimientos persistidos.

**Resultado deseado:** los tres valores coinciden conforme a la regla de negocio, sin contar pagos anulados/revertidos como efectivos.

### B-11. Auditoría y trazabilidad

Comprobar qué información queda registrada al crear, modificar, anular o revertir pagos: actor, fecha, referencia, importe, moneda, estado, motivo y vínculo con la factura.

**Resultado deseado:** toda modificación relevante puede atribuirse y reconstruirse. No exigir campos que el dominio no contemple sin marcarlo como decisión funcional pendiente.

## 6. Batería C — esquema y migraciones

### C-01. Inventario incluido

Identificar las tablas estrictamente necesarias para pagos, facturas y relaciones económicas directamente implicadas. No ampliar el inventario a módulos excluidos.

Para cada tabla registrar modelo, archivo, tabla física y migración que la crea o modifica.

### C-02. Comparación de tipos y nulabilidad

Comparar SQLModel/SQLAlchemy metadata con el esquema materializado por las migraciones en PostgreSQL desechable:

- Tipo SQL.
- Longitud.
- Precisión y escala.
- Nullable.
- Clave primaria.
- Claves foráneas.
- Restricciones CHECK y UNIQUE.

**Resultado deseado:** coincidencia o diferencias explicadas y justificadas. Para importes monetarios, verificar explícitamente precisión y escala; no asumir que `NUMERIC` sin precisión equivale a `NUMERIC(15,2)`.

### C-03. Valores por defecto y generación de IDs

Comparar defaults Python, server defaults, secuencias/identity y comportamiento efectivo de inserción.

**Resultado deseado:** los valores generados en ejecución coinciden con lo declarado por el modelo y la migración.

### C-04. Índices y unicidad

Comparar índices y restricciones únicas definidos en modelos/migraciones con los existentes en PostgreSQL. Comprobar especialmente las columnas que podrían necesitar unicidad para referencias de pago o idempotencia.

**Resultado deseado:** las garantías de integridad relevantes están respaldadas por restricciones de base de datos cuando corresponda, no solo por validaciones en Python.

### C-05. Triggers y mecanismos de integridad

Inventariar triggers y funciones asociadas exclusivamente a las tablas incluidas. Registrar si existen o no y si el diseño depende de ellos.

No crear triggers ni alterar objetos.

### C-06. Reproducibilidad de migraciones

En una base desechable nueva:

1. Inspeccionar el grafo de revisiones y sus heads sin ejecutar nada sobre una base persistente.
2. Determinar si las migraciones de las tablas incluidas pueden aplicarse de forma aislada sin cargar ni tocar módulos excluidos.
3. Si es seguro, ejecutar upgrade únicamente en la base desechable.
4. Comparar el esquema resultante con el esperado por los modelos.
5. Registrar downgrade solo como inspección o prueba en otra base desechable, y únicamente si no implica ejecutar código fuera del alcance.

Si el grafo de migraciones requiere módulos excluidos, no intentar saltarlos ni modificarlos. Marcar C-06 como bloqueada por dependencia fuera de alcance, sin revelar detalles internos de esos módulos.

### C-07. Integridad referencial

Verificar que las relaciones de pagos y facturas incluidas tienen claves foráneas y reglas ON DELETE/UPDATE coherentes con la conservación de hechos económicos.

**Resultado deseado:** no se permiten huérfanos ni eliminaciones en cascada que borren hechos económicos confirmados sin una regla explícita y auditable.

## 7. Batería D — prueba integrada y consistencia

### D-01. Flujo completo aislado

Si A-02 puede ejecutarse de forma segura, realizar el flujo HTTP completo con identidad sintética autorizada:

1. Crear factura sintética.
2. Registrar pago parcial.
3. Consultar factura y pagos.
4. Registrar pago restante.
5. Reintentar una operación con la misma referencia.
6. Intentar pago incompatible o sobrepago.
7. Anular/revertir conforme al comportamiento existente.
8. Consultar historial y saldo final.

**Resultado deseado:** API, servicio y base de datos presentan el mismo estado económico y conservan trazabilidad.

Si no se puede ejecutar contra la aplicación completa de forma aislada, marcar D-01 bloqueada; no sustituirla por una simulación parcial.

## 8. Clasificación obligatoria de cada prueba

Usar exclusivamente una de estas categorías:

- **APROBADA:** ejecutada con entorno y datos válidos; resultado coincide con el esperado.
- **FALLIDA:** ejecutada y el resultado contradice el esperado.
- **PARCIAL:** solo se pudo verificar una parte del escenario.
- **BLOQUEADA:** no se ejecutó por una limitación técnica o dependencia que impide aislarla.
- **NO EJECUTADA:** no se intentó ejecutar.
- **FUERA DE ALCANCE:** solo para RRHH y los elementos expresamente excluidos; no investigar ni describirlos.

No clasificar como aprobada una prueba estática cuando se exige ejecución dinámica. No sumar pruebas bloqueadas/no ejecutadas como aprobadas.

## 9. Plantilla obligatoria de evidencia por prueba

Para cada ID registrar:

| Campo | Contenido |
|---|---|
| ID | A-01, B-01, C-01, etc. |
| Estado | Una de las seis categorías permitidas |
| Objetivo | Qué propiedad se verifica |
| Alcance técnico | Rutas, funciones, tablas y archivos incluidos |
| Entorno | SO, versiones, base desechable y configuración no sensible |
| Preparación | Datos sintéticos y estado inicial |
| Comando/procedimiento | Comando exacto o pasos reproducibles |
| Resultado esperado | Criterio definido en este protocolo |
| Resultado observado | Respuesta HTTP, filas, saldos, esquema o excepción |
| Evidencia | Salida relevante, consulta SQL de verificación y referencia a logs sanitizados |
| Repeticiones | Número de ejecuciones y consistencia |
| Hallazgo | ID de hallazgo relacionado o nuevo |
| Limitaciones | Qué no demuestra la prueba |
| Conclusión | Riesgo confirmado, descartado o pendiente |

No copiar secretos ni logs completos que contengan datos sensibles.

## 10. Destino y estructura del informe

OpenCode debe incorporar los resultados en:

`docs/pre-contabilidad/RESULTADOS_DE_LA_PRUEBA_FASE_1.md`

Crear dentro del documento una sección nueva titulada:

`## Pruebas dirigidas de pagos y esquema — ejecución posterior`

Incluir:

1. Fecha, SHA y entorno.
2. Salvaguardas y prueba de aislamiento.
3. Resumen ejecutivo por batería A, B, C y D.
4. Tabla de resultados por ID.
5. Evidencias reproducibles y consultas relevantes, sin secretos.
6. Hallazgos nuevos o confirmados, con severidad y evidencia.
7. Comparación con H-016 y H-004 previos: confirmado, no reproducido, contradicho o inconcluso.
8. Limitaciones y pruebas bloqueadas.
9. Recomendaciones técnicas separadas de los cambios que requerirían autorización.

Actualizar `README.md` y `CIERRE_FASE_1.md` únicamente si cambia el estado documental. No eliminar ni reescribir resultados históricos: conservarlos identificados como históricos y añadir la nueva ejecución por separado.

## 11. Criterios para detenerse

Detener inmediatamente la prueba afectada si:

- El destino de base de datos no se puede demostrar como desechable.
- Se detecta una conexión a base persistente o producción.
- Se necesita inspeccionar o ejecutar un componente de RRHH, nómina, liquidaciones o personas excluido.
- Un hook, fixture o conftest puede ejecutar operaciones fuera del alcance.
- Se requiere cambiar código, migraciones, configuración o datos persistentes para continuar.
- El aislamiento de la aplicación completa no puede demostrarse.

Documentar el bloqueo y continuar solo con pruebas independientes que sigan siendo seguras.

## 12. Criterios de salida de esta batería

La batería se considera documentada cuando:

- Cada prueba tiene estado y evidencia, incluso si está bloqueada o no ejecutada.
- Los riesgos de pagos se han reproducido o se ha explicado por qué no pudieron reproducirse.
- La comparación de esquema identifica las diferencias exactas de las tablas incluidas.
- Las limitaciones entre prueba aislada y aplicación completa están explícitas.
- No se modificó código, pruebas, configuración, migraciones ni datos persistentes.
- RRHH y los demás elementos excluidos no fueron inspeccionados ni ejecutados.
- El informe no declara cerrada la Fase 1.

**Importante:** completar esta batería no cierra por sí solo la Fase 1. Los hallazgos deben ser evaluados y las correcciones, si se autorizan, se harán en una tarea posterior independiente.
