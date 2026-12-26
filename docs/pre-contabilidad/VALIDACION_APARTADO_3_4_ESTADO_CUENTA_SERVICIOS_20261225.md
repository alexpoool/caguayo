# Validación funcional y de pruebas — apartado 3.4
## Estado de cuenta de servicios por cliente

- **Proyecto:** ERP Caguayo.
- **Rama evaluada:** `integracion/pre-contabilidad-desde-dev`.
- **Commit de referencia:** `b6b408fb` (incluye el ajuste final de las pruebas frontend).
- **Fecha:** 2026-12-25 (UTC-05:00).
- **Alcance:** estado de cuenta de servicios, vencimientos, antigüedad, pagos y movimientos monetarios de clientes.
- **Exclusiones:** RRHH, nómina, liquidaciones y personas. No se evaluaron ni se contabilizan sus pruebas o resultados.
- **Base de datos:** las pruebas PostgreSQL reportadas se ejecutaron en la base desechable `caguayo_documental_test`; este informe no autoriza operaciones sobre `caguayo_sa`.

## 1. Resultado ejecutivo

La entrega del estado de cuenta de servicios tiene una implementación funcional sustancial y una batería dirigida aprobada. La evidencia comunicada y revisada es:

| Verificación | Resultado |
|---|---:|
| Pruebas backend de la batería dirigida | 73 aprobadas |
| Fallos / errores backend | 0 / 0 |
| TypeScript — `pnpm typecheck` | Sin errores |
| Pruebas frontend de `EstadoCuentaServiciosPage` | 5 aprobadas |
| Fallos frontend | 0 |
| **Total de pruebas aprobadas** | **78** |

Las 73 pruebas backend corresponden a los archivos dirigidos de estado de cuenta, pagos, movimientos monetarios y facturación documental. Las cinco pruebas frontend cubren representación de información, filtros, validación de tramos, exportación CSV e impresión/PDF.

La ejecución frontend fue realizada en Lubuntu después de actualizar la rama hasta `b6b408fb`. Vitest mostró dos advertencias de compatibilidad futura de React Router; no son fallos. El typecheck terminó sin errores.

**Conclusión:** la batería ejecutada está aprobada. Esto no constituye certificación integral del apartado 3.4: quedan requisitos funcionales y pruebas de aceptación pendientes, detallados más abajo.

## 2. Evidencia técnica inspeccionada

Se revisaron en la rama indicada:

- `backend/src/routes/estado_cuenta_servicios.py`: endpoint GET, autenticación Bearer, validación del permiso `clientes.movimientos.ver`, filtros y traducción de errores a HTTP.
- `backend/src/services/estado_cuenta_servicios_service.py`: proyección de facturas de servicios, pagos, saldos, prefacturas convertidas, rectificaciones, vencimientos, antigüedad y movimientos.
- `frontend/src/features/terceros/ui/EstadoCuentaServiciosPage.tsx`: resumen, filtros, documentos, pagos, movimientos, CSV e impresión.
- `docs/pre-contabilidad/ESTADO_CUENTA_MOVIMIENTOS_CLIENTE.md`: reglas y alcance funcional documentados.

Las pruebas frontend ejecutadas son:
`frontend/src/features/terceros/ui/EstadoCuentaServiciosPage.test.tsx`.

La prueba de ruta backend ejecutada es:
`backend/tests/test_estado_cuenta_servicios_route.py`.

Los resultados de 73 pruebas backend proceden del informe local de ejecución comunicado por el usuario; el resultado frontend procede de la salida de terminal del 2026-12-25. No se afirma que GitHub Actions haya ejecutado o aprobado estas pruebas.

## 3. Requisitos implementados con evidencia

| Requisito | Estado | Evidencia / observación |
|---|---|---|
| Estado de cuenta limitado inicialmente a facturas de servicios | Implementado | La consulta obtiene `FacturaServicio` y su proyecto/etapa; no mezcla facturas generales de proyectos. |
| Resumen por moneda | Implementado | Facturado, cobrado, saldo pendiente y saldo vencido por moneda. |
| Documentos, pagos y movimientos en una consulta | Implementado | La respuesta devuelve documentos, pagos deduplicados y movimientos monetarios. |
| Prefactura convertida sin duplicar obligación | Implementado | La consulta toma la prefactura como obligación original y presenta la factura definitiva relacionada. |
| Estado financiero independiente del documental | Implementado | El estado financiero se deriva de importe, distribuciones y saldo; el documento vigente se muestra por separado. |
| Filtros de fechas, moneda y situación financiera | Implementado | Endpoint y pantalla transmiten estos filtros; pruebas de ruta y frontend aprobadas. |
| Fecha de corte y tramos configurables | Implementado | Límites positivos y estrictamente crecientes; validación backend y frontend. |
| Sin vencimiento automático cuando no hay fecha ni plazo | Implementado | Se clasifica como `SIN_VENCIMIENTO`; no se incluye en saldo vencido ni en tramos. |
| Precedencia de vencimiento documental y plazo copiado al emitir | Implementado | Campos en cliente/factura; la fecha concreta prevalece y el plazo se conserva como snapshot. |
| Facturas existentes sin vencimiento retroactivo | Implementado en migración | Migración aditiva; campos nuevos quedan NULL, sin backfill automático. |
| Autenticación y permiso de consulta | Probado en la ruta | Casos de token ausente/inválido y permiso insuficiente; también se comprueba que no se consulta el servicio sin permiso. |
| Exportación CSV | Implementada y probada | Incluye resumen, documentos, pagos y movimientos. |
| Impresión / guardar como PDF | Implementado y probado | Se invoca el diálogo de impresión del navegador. |
| Movimientos pendientes no alteran el saldo confirmado | Implementado | Se muestran como seguimiento; no se suman a cobros ni reducen saldos. |
| Trazabilidad documental de rectificación | Parcialmente implementada | Se expone fecha y motivo de la última rectificación consultada. |

## 4. Requisitos pendientes o con evidencia insuficiente

Los puntos siguientes no se consideran aprobados por las 78 pruebas realizadas:

### 4.1 Rectificaciones en el resumen financiero — pendiente

El resumen por moneda expone facturado, cobrado, pendiente y vencido, pero no un total rectificado independiente. En cada documento se exponen importe original, importe vigente y metadatos de la última rectificación.

**Trabajo pendiente:** definir y calcular el acumulado rectificado sin sumar dos veces documentos/versiones, y añadir pruebas de rectificación parcial, total y múltiples rectificaciones.

### 4.2 Filtro de movimientos por tipo — pendiente

La pantalla y el endpoint de consulta inspeccionados filtran por fechas, moneda, situación financiera y tramo de antigüedad. No exponen un filtro específico por tipo de movimiento.

**Trabajo pendiente:** añadir el filtro de tipo al contrato API, servicio y pantalla, y probar combinaciones con los demás filtros.

### 4.3 Detalle completo y trazabilidad de movimientos — pendiente

La respuesta backend incluye referencia, justificante, origen, destino, factura asociada, pago asociado, fechas y motivo de rechazo. Sin embargo, la tabla principal de la pantalla solo muestra fecha efectiva, tipo, concepto, importe, estado y justificante; no ofrece una vista de detalle completa equivalente para cada movimiento.

**Trabajo pendiente:** incorporar detalle expandible o una vista de movimiento que presente toda la trazabilidad, incluyendo historial de cambios, usuario, autorización y motivo cuando estén disponibles.

### 4.4 Antigüedad de movimientos pendientes — pendiente de verificar

La regla exige que los movimientos pendientes no caduquen y que los antiguos generen advertencias. La consulta devuelve fecha prevista y fecha de creación, pero la pantalla revisada no muestra una alerta de antigüedad de movimientos pendientes.

**Trabajo pendiente:** mostrar advertencia informativa basada en la antigüedad, sin caducar ni cambiar automáticamente el estado del movimiento. Añadir pruebas de movimientos antiguos y de permanencia indefinida.

### 4.5 Ciclo de vida de movimientos — aceptación integral pendiente

La documentación define creación, confirmación, rechazo, anulación y reversión, con permisos separados. La ruta de estado de cuenta revisada es de solo lectura; las cinco pruebas frontend y las seis pruebas de ruta no prueban el ciclo completo de escritura.

**Trabajo pendiente:** verificar por separado los endpoints/servicios de cada transición, autorización efectiva, motivo obligatorio, auditoría, idempotencia, conservación de origen/destino y prohibición de modificar silenciosamente movimientos confirmados. Probar que los movimientos pendientes no afectan saldos y que al confirmar se enlazan con el hecho económico definitivo sin duplicarlo.

### 4.6 Asignación efectiva de permisos — pendiente

La ruta comprueba el permiso `clientes.movimientos.ver`. La documentación indica que la migración registra los códigos, pero que la asignación a grupos se realiza mediante la administración de permisos existente.

**Trabajo pendiente:** verificar la asignación real a roles/grupos autorizados en un entorno controlado y probar usuario autorizado y no autorizado. La prueba unitaria de la dependencia no sustituye esta comprobación de configuración.

### 4.7 Filtros y coherencia de movimientos — pruebas pendientes

Debe comprobarse que los filtros de período y moneda no excluyan indebidamente movimientos pendientes cuya fecha efectiva no esté informada, y que la fecha prevista y la fecha de registro sigan disponibles para seguimiento. También debe comprobarse la coherencia de los filtros de situación financiera frente al listado de movimientos.

### 4.8 Exportación e impresión — cobertura de contenido pendiente

Las pruebas verifican la generación del CSV y la invocación de impresión. Falta una prueba de aceptación que contraste el contenido completo exportado/impreso con los filtros activos, la moneda, los tramos configurados, las rectificaciones y el detalle trazable de movimientos.

## 5. Plan de cierre recomendado

Orden de trabajo:

1. Añadir el total rectificado por moneda y pruebas para rectificaciones sucesivas, sin duplicar versiones documentales.
2. Añadir filtro de tipo de movimiento en API y frontend.
3. Incorporar vista de detalle completa de movimientos y advertencias para pendientes antiguos, sin caducidad automática.
4. Completar pruebas de creación, confirmación, rechazo, anulación y reversión; verificar autorización, motivos, auditoría e idempotencia.
5. Verificar asignación efectiva de permisos a grupos/roles.
6. Añadir pruebas de integración de filtros, exportación e impresión con movimientos pendientes y rectificaciones.
7. Ejecutar nuevamente la batería dirigida backend, typecheck y pruebas frontend después de los cambios.

## 6. Criterio de cierre

El apartado 3.4 podrá considerarse validado cuando los pendientes de la sección 4 estén implementados o resueltos mediante una decisión funcional explícita, tengan pruebas de aceptación y se obtenga una nueva ejecución sin fallos.

Hasta entonces, el estado es:

**IMPLEMENTACIÓN PARCIALMENTE VALIDADA — 78 PRUEBAS APROBADAS — CIERRE FUNCIONAL PENDIENTE.**

Este informe no cierra la Fase 1 general ni modifica sus hallazgos históricos. Tampoco amplía el alcance a RRHH, nómina, liquidaciones o personas.


## 7. Avance de correcciones posteriores a la auditoría

Se incorporó una primera tanda de cambios en la rama `integracion/pre-contabilidad-desde-dev` (ocho commits consecutivos, último: `60c733a90c15c68bd51a2400bc896726fabced23`):

- Filtro `tipo_movimiento=ENTRADA|SALIDA` en endpoint, servicio de consulta, cliente API y pantalla.
- Campo `total_rectificado` por moneda, como diferencia neta entre importe original e importe vigente; se presenta en pantalla y CSV.
- Ajuste de `PagoService._importe_servicio` para que, al consultar la prefactura original, también considere rectificaciones documentadas sobre su factura definitiva.
- Detalle ampliado de movimientos con fechas, referencias, justificantes, origen/destino, vínculos económicos y datos de responsables/confirmación/rechazo.
- Antigüedad en días de movimientos pendientes, sin caducidad automática.
- CSV ampliado con los campos disponibles del movimiento.
- Pruebas de ruta y de interfaz actualizadas para el nuevo filtro y el detalle.

**Estas modificaciones todavía no tienen una nueva ejecución de pruebas registrada.** Las 78 pruebas aprobadas mencionadas en las secciones anteriores corresponden a la versión anterior y no deben atribuirse a estos cambios.

### Pendientes que permanecen abiertos

1. El router de pagos solo expone una consulta GET de movimientos de cliente; no se encontraron operaciones de creación, confirmación, rechazo y anulación para esta entidad. No se implementaron aquí porque sus efectos económicos y reglas de transición necesitan definirse antes de escribir o revertir pagos.
2. El modelo no registra quién anuló un movimiento, cuándo ni el motivo, y no existe un historial append-only de transiciones para esta entidad.
3. Verificar asignación efectiva de permisos a grupos/roles.
4. Añadir pruebas de servicio con PostgreSQL desechable para rectificaciones sucesivas, prefactura convertida, total rectificado por moneda y filtro de tipo de movimiento.
5. Completar pruebas de aceptación del contenido exportado e impreso con rectificaciones y movimientos pendientes.
6. Ejecutar de nuevo las pruebas backend dirigidas, `pnpm typecheck` y Vitest de la pantalla.

**Estado actualizado: CAMBIOS PUBLICADOS — VALIDACIÓN PENDIENTE — CIERRE FUNCIONAL NO AUTORIZADO.**


## 8. Implementación del ciclo de vida monetario — 25/12/2026

Se publicó una implementación inicial del ciclo de vida en la rama de trabajo:

- DTO para registrar entradas y salidas con clave idempotente y validación del medio de pago.
- Registro de movimientos pendientes mediante `POST /pagos/movimientos-cliente`.
- Confirmación de entrada: crea un `Pago` real aplicado a la factura de servicio indicada.
- Confirmación de salida: crea una `DevolucionPago` real y revierte las distribuciones del pago original.
- Rechazo: exige motivo y no genera registros económicos.
- Anulación de entrada: crea una devolución de anulación del pago generado.
- Anulación de salida: crea un pago compensatorio aplicado a las mismas obligaciones y por los importes revertidos.
- Cada transición crea un evento en `movimiento_monetario_cliente_evento`; el trigger PostgreSQL impide modificar o borrar esos eventos.
- Bloqueo `FOR UPDATE` del movimiento y operaciones de pago/devolución con commit diferido para que la transición, el efecto económico y su evento queden en una única transacción.
- Endpoints de historial y permisos específicos registrados en el catálogo.

La migración nueva es `ciclo_movimientos_cliente_20261225`, descendiente de `vencimientos_facturas_servicio_20261225`. Su downgrade está bloqueado para impedir la eliminación del historial financiero.

### Límites y validación pendiente

1. La migración `ciclo_movimientos_cliente_20261225` se aplicó correctamente en la base PostgreSQL desechable creada por GitHub Actions desde cero. La base local `caguayo_documental_test` no se ha tocado.
2. La ejecución CI del commit `7b033b17868eedf4ce4912542569d15ba3cb7e0f` terminó correctamente: **81 pruebas aprobadas, 0 fallidas, 0 errores y 0 omitidas**. También finalizaron correctamente compilación Python y lint dirigido.
3. Las pruebas PostgreSQL nuevas cubren confirmación de entrada, anulación de entrada, confirmación de salida y pago compensatorio al anular una salida. Las pruebas unitarias cubren DTO, motivos obligatorios e idempotencia de transiciones repetidas.
4. La asignación de los permisos a grupos productivos no se realiza automáticamente; debe verificarse con el administrador de permisos.
5. La interfaz frontend todavía no incorpora formularios/acciones para crear, confirmar, rechazar y anular movimientos; la API ya expone esas operaciones.
6. Sigue pendiente ampliar cobertura de reintentos concurrentes y fallos intermedios de transacción. La anulación de una salida registra el pago compensatorio acordado y aplicado a las obligaciones originales; no presume que el dinero haya sido recibido físicamente por esa operación.

Este avance sustituye el pendiente anterior de ausencia de endpoints backend, pero **no equivale a validación funcional ni autoriza cierre del apartado 3.4**.

**Estado: CICLO DE VIDA BACKEND VALIDADO EN CI (81/81) — PERMISOS PRODUCTIVOS Y FRONTEND PENDIENTES — CIERRE NO AUTORIZADO.**


## 9. Interfaz del ciclo de vida monetario

Se incorporó a la pantalla de estado de cuenta de servicios el componente
`MovimientosClienteAcciones`, que consume los endpoints existentes:

- Registro pendiente de entrada o salida, con moneda, documento o pago de
  origen, importe, fechas, medio de pago, concepto y justificante.
- Clave idempotente generada en el cliente y conservada durante reintentos
  del mismo formulario.
- Confirmación y rechazo de pendientes; anulación de confirmados.
- Motivo obligatorio para rechazo y anulación.
- Consulta del historial y actualización de la consulta tras cada operación.
- Visibilidad de acciones según las funcionalidades de la sesión. La
  autorización efectiva continúa correspondiendo al backend.

Se añadieron pruebas de interfaz para permisos, registro, confirmación,
rechazo, anulación e historial. **No se ha ejecutado esta nueva batería ni
el typecheck en esta intervención.** Los 81 resultados anteriores no cubren
estos cambios.

Pendiente: ejecutar Vitest y typecheck; validar en navegador con usuarios de
prueba; comprobar asignación efectiva de permisos en un entorno controlado;
ampliar pruebas PostgreSQL de concurrencia y rollback; verificar el contenido
de exportación e impresión y repetir la batería dirigida. No se han asignado
permisos productivos ni modificado bases reales.

**Estado: INTERFAZ IMPLEMENTADA — VALIDACIÓN Y CIERRE PENDIENTES.**
