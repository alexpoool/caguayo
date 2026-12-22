# Acta de evaluación de cierre — Fase 1

**Conclusión:** la Fase 1 **continúa abierta**. Esta acta documenta el estado de la evaluación y las condiciones que faltan; no declara cierre ni aprobación de los cambios de código.

## 1. Objetivo de la evaluación

Determinar si la Fase 1 de preparación previa al módulo contable cumple las condiciones de cierre: entorno identificado, arquitectura y backend verificados, base de datos y migraciones coherentes, seguridad validada, pruebas y CI confiables, integridad económica demostrada y recuperación comprobada. También se documentan los cambios de código y pruebas pendientes de aceptación.

## 2. Alcance

- Rama `pre-contabilidad`.
- HEAD actual: `94a3b7fc573ecb26b13af0642fdc34e987b1f4e3`.
- Commit auditado con cambios de backend y pruebas: `94a3b7fc` (`fix(pre-contabilidad): aislar pruebas y corregir hallazgos fase 1`).
- Commit de código probado históricamente: `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`.
- Revisión documental y estática de los nueve archivos modificados en `94a3b7fc`, más evidencias dinámicas registradas antes del commit.
- Fecha de auditoría: 2026-12-17 (UTC-05:00).
- Entorno registrado: Android 12, Termux, `arm64-v8a`; PostgreSQL 18.2 desechable en socket Unix temporal, puerto 55432, base `caguayo_test`; Python 3.13; Git 2.54.

No se modificó código, pruebas, configuración, migraciones ni workflows durante esta auditoría. Solo se actualizaron documentos dentro de `docs/pre-contabilidad/`.

## 3. Exclusiones

- **RRHH:** excluido absolutamente; no se investigaron código, datos, tablas, pruebas, procesos, modelos ni migraciones.
- **Nómina:** excluida en todos los casos.
- **Liquidaciones y personas:** excluidas por alcance mientras no se demuestre independencia técnica y el usuario autorice expresamente su evaluación.
- **ETL de liquidaciones o personas:** excluido por depender de flujos excluidos.
- No se usaron bases reales, secretos ni credenciales.

Frontend y Android no son exclusiones de alcance: frontend quedó no ejecutado y Android bloqueado por falta de herramientas. El CI remoto quedó no ejecutado o bloqueado por falta de acceso y autorización.

## 4. Identificación del repositorio y commit

| Campo | Valor |
|---|---|
| Repositorio | ERP Caguayo / ITEMLI |
| Rama | `pre-contabilidad` |
| HEAD al iniciar la auditoría | `94a3b7fc573ecb26b13af0642fdc34e987b1f4e3` |
| HEAD documental anterior | `392eb448c40f2f690f2d31aba81098a092b0a71e` |
| Código histórico evaluado | `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665` |
| Árbol al iniciar la auditoría | Limpio, sin cambios sin confirmar ni archivos no rastreados |
| Cambios de backend en `94a3b7fc` | 9 archivos: 2 de código y 7 de pruebas; 196 inserciones y 188 eliminaciones |
| Estado de esos cambios | Pendientes de aceptación |

## 5. Estado de los ocho bloques

| Bloque | Estado | Justificación resumida |
|---|---|---|
| 1. Entorno y repositorio | Aprobado | Rama, HEAD, árbol y herramientas identificados; no se usó base real |
| 2. Arquitectura | Parcial | Inventario y tecnologías inspeccionados; faltan dependencias cruzadas y contraste documental completo |
| 3. Backend | Parcial, cambios pendientes de aceptación | 127 passed aislados; H-007, H-008, H-009, H-011, H-012 y H-013 corregidos en prueba o aislado; app completa bloqueada; H-016 confirmado |
| 4. Base de datos y migraciones | Parcial | PostgreSQL desechable y muestra de cinco tablas; deriva confirmada en `pago.monto`; H-006 parcial; H-010 bloqueado |
| 5. Seguridad | Parcial, riesgo crítico | Router de pagos sin autenticación en aislamiento; matriz de autorización y prueba contra app completa pendientes |
| 6. Pruebas y CI/CD | Parcial | Hook global eliminado (pendiente de aceptación); 127 passed aislados; suite global bloqueada; frontend no ejecutado; Android bloqueado; CI remoto no ejecutado |
| 7. Integridad económica | Parcial | Pagos e inventario/saldos en PostgreSQL desechable; resto de ECO pendiente |
| 8. Integración y recuperación | Parcial | Respaldo/restauración de una tabla sintética; sin restauración integral, fallos de consumidor ni idempotencia de integración |

## 6. Hallazgos críticos y altos

- **Crítico — H-001, autenticación de pagos:** las rutas del router de pagos no declaran autenticación. La prueba con aplicación FastAPI mínima confirmó que las tres alcanzaron el manejador sin token. No se probó acceso anónimo contra la aplicación completa, por lo que no se afirma comportamiento en producción.
- **Alto — H-002, método y entorno de pruebas:** la suite histórica usó un hook global que operaba tablas fuera de alcance. El hook fue eliminado en el commit auditable `94a3b7fc`, pendiente de aceptación; la selección aislada nueva ejecutó 127 passed sin él. La suite global sigue bloqueada por imports fuera de alcance.
- **Alto — H-003, destino de pruebas:** dos pruebas de registro codifican base, host y puerto por defecto, y usan conexión directa. Es riesgo de configuración y operación; no se realizó conexión a una base real en esta auditoría.
- **Alto — H-004, deriva de esquema:** en muestra de cinco tablas incluidas, metadata dejó `pago.monto` como `numeric` sin escala frente a `numeric(15,2)` de la migración, y no creó triggers. Es muestra, no auditoría completa.
- **Alto — H-016, integridad de pagos:** evidencia sintética confirmó sobrepago concurrente, aceptación de moneda distinta y factura anulada, duplicado, borrado físico y fallo de atomicidad. No se probó por HTTP ni en producción.
- **Alto — H-014, estabilidad del entorno:** pérdida histórica del postmaster en suite completa; la selección aislada usó PostgreSQL desechable sin incidente, pero falta línea base completa.
- **Riesgo potencial — H-017:** el registro acepta `base_datos` y resuelve conexión dinámica sin lista permitida localizada. Es riesgo inferido por inspección estática; no hay vulnerabilidad confirmada ni prueba de explotación.

## 7. Estado de la integridad económica

- **Pagos:** parcialmente evaluados con script sintético en PostgreSQL 18.2 desechable. Parcial y total aceptados; sobrepago, cero y negativo rechazados. Confirmados: sobrepago concurrente (dos pagos de 600.00 sobre factura de 1000.00; suma 1200.00, `pago_actual=600.00`), moneda distinta aceptada, pago sobre factura `ANULADA` aceptado, duplicado con misma referencia aceptado, borrado físico y fallo de segundo `commit` con pago persistido sin actualizar factura.
- **Inventario y saldos:** muestra sintética consistente; stock 7.00 con entradas 10.00 y salidas 3.00; saldos 10.00→7.00; confirmación fuera de orden reconstruyó 4.00→14.00→11.00; cancelación dejó 4.00→14.00.
- **Resto de ECO:** facturación completa, compras, tesorería, conciliación y redondeo integral siguen pendientes.

La prueba sintética no garantiza comportamiento en producción.

## 8. Estado de seguridad

- Router de pagos sin autenticación local en aislamiento: H-001 abierto y crítico.
- Matriz de tokens inválidos, expirados, permisos, aislamiento entre entidades y operaciones sensibles: no ejecutada.
- Pruebas de endpoint `PATCH /api/v1/anexos/1` en router aislado devolvieron 405 por método no implementado; expectativa ajustada en prueba.
- Secretos: no se imprimieron; falta escáner completo.
- CORS y configuración: revisión parcial estática.
- No se afirma acceso anónimo en producción sin prueba contra la aplicación completa.

## 9. Estado de base de datos

- PostgreSQL 18.2 desechable; conexión validada sin credenciales divulgadas.
- Muestra de cinco tablas: `pago.monto` sin precisión/escala frente a `numeric(15,2)` migrada; `item_anexo.vendido` con default `0.00`; ausencia de triggers en las cinco tablas muestreadas.
- H-006 sigue parcial: no se reejecutó inserción directa de `convenio`, `factura` y `proyectos_servicio` sin campos de estado.
- Inventario completo de constraints, checks, índices, auditoría temporal y huérfanos pendiente.
- H-010 bloqueado: las pruebas de cabeza de migraciones esperan una cabeza distinta y el grafo contiene revisiones fuera de alcance; no se reprodujeron identificadores excluidos.
- H-004 sigue abierto; se requiere comparar la cadena incluida y definir política de arranque entre metadata y migraciones.

## 10. Estado de pruebas y CI

- **Histórico:** 45 archivos y 558 casos (513 aprobadas, 43 fallidas, 2 omitidas). Es observación histórica contaminada por el hook global, no estadística válida.
- **Selección aislada nueva:** 127 passed en 14 archivos sin cliente (100 en 11 archivos + 27 en 3 archivos); H-009: 7 passed en arnés aislado; regresión de preview: rojo inicial y luego 1 passed.
- **Clasificación:** selección aislada y H-009 son ejecuciones reales en entorno aislado; router de pagos es prueba con FastAPI mínima; ECO es evidencia sintética en PostgreSQL desechable; esquema es muestra; históricos no son evidencia limpia.
- **Suite global:** bloqueada por imports fuera de alcance en la aplicación y no sustituida por la selección aislada.
- **Frontend:** no ejecutado; no es exclusión de alcance.
- **Android:** bloqueado por Java, Gradle y SDK ausentes; limitación técnica.
- **CI remoto:** no ejecutado o bloqueado por falta de acceso y autorización a GitHub Actions.
- **Cobertura y repetibilidad:** no medidas; solo se repitió la regresión de preview.
- **Correcciones de pruebas pendientes de aceptación:** `conftest.py`, `test_auth_endpoints.py`, `test_clientes_crud.py`, `test_dto_model_contract.py`, `test_reporte_buscar_productos_item_anexo.py`, `test_solicitudes_total_header.py` y `test_venta_efectivo_correcciones.py`.

## 11. Estado de integración y recuperación

- Respaldo/restauración parcial: `pg_dump` de una tabla sintética (1369 bytes) y restauración en base separada con 3 filas y suma 30.75.
- No se restauró la base completa ni se probó recuperación integral.
- Integración, orden de eventos, fallos de consumidor, duplicados e idempotencia de mensajería/outbox: pendientes; las unitarias de mensajería no sustituyen la prueba de integración.

## 12. Cambios de código pendientes de aceptación

Los nueve archivos de `94a3b7fc` están en el historial de la rama, pero no han sido aceptados por el responsable:

| Archivo | Cambio | Clasificación |
|---|---|---|
| `backend/src/routes/reportes_router.py` | Agrega `total_entradas` y `total_salidas` al preview de movimientos | Código funcional; regresión rojo→verde en aislado |
| `backend/src/services/cliente_service.py` | Cambia mensaje a `"proyectos de servicio"` | Código funcional de contrato textual; verificación estática/aislada |
| `backend/tests/conftest.py` | Elimina hook global que operaba tablas fuera de alcance | Prueba; mitigación de H-002 |
| `backend/tests/test_auth_endpoints.py` | Ajusta expectativa de `PATCH /anexos/1` de 401 a 405 | Prueba; router aislado 405 |
| `backend/tests/test_clientes_crud.py` | Ajusta mensaje y límite de `10000` a `1000` | Prueba; alineada con contrato decidido |
| `backend/tests/test_dto_model_contract.py` | Elimina expectativa `Decimal` para `TipoMovimiento.factor` | Prueba; verificación estática |
| `backend/tests/test_reporte_buscar_productos_item_anexo.py` | Actualiza firma, fixture SQLite, `Movimiento` y datos | Prueba; 7 passed en arnés aislado |
| `backend/tests/test_solicitudes_total_header.py` | Corrige import a `proyecto_servicio_repo` | Prueba; verificación estática y `py_compile` |
| `backend/tests/test_venta_efectivo_correcciones.py` | Añade siembra sintética de stock, IDs dinámicos y limpieza | Prueba; solo `py_compile`, sin ejecución HTTP |

La auditoría detallada de cada archivo está en la sección 5.10 de `RESULTADOS_DE_LA_PRUEBA_FASE_1.md`. Aceptar o rechazar estos cambios corresponde al responsable.

## 13. Pruebas pendientes y bloqueadas

| Elemento | Estado | Motivo o condición |
|---|---|---|
| Prueba HTTP negativa de pagos contra app completa | Bloqueada | `main.py`, `routes/api.py`, `models/__init__.py` y `reportes_service.py` importan módulos fuera de alcance |
| Suite global de pytest | Bloqueada | Imports fuera de alcance; el hook global ya fue eliminado en `94a3b7fc`, pendiente de aceptación |
| H-010 y pruebas de cabeza de migraciones | Bloqueadas | Dependen del grafo con revisiones fuera de alcance |
| MIG-03, MIG-05 a MIG-07 | No ejecutadas / bloqueadas | Requieren base temporal completa y estrategia de aislamiento |
| H-006 y DB-04 a DB-06, DB-08 a DB-10 | Parciales o no ejecutadas | Falta ampliar muestra y auditoría de defaults, constraints, temporalidad y huérfanos |
| Frontend | No ejecutado | Sin corrida; limitación operativa, no exclusión de alcance |
| Android | Bloqueado | Java, Gradle y SDK ausentes |
| CI remoto | No ejecutado / bloqueado | Sin acceso ni autorización a GitHub Actions |
| Resto de ECO e INT | Pendientes | Sin evidencia de facturación completa, compras, tesorería, conciliación, recuperación integral ni idempotencia |
| H-015 | Parcial | Avances en pagos, inventario, H-009 y respaldo de tabla; resto ausente |

## 14. Riesgos residuales

- Pagos sin autenticación local en el router y sin prueba contra la aplicación completa.
- Integridad económica de pagos afectada por concurrencia, moneda/estado no validados, duplicados, borrado físico y atomicidad rota.
- Deriva de esquema entre metadata y migraciones en muestra; riesgo de saldos y reportes inconsistentes.
- Pruebas de registro con destino codificado que podrían apuntar a una base real sin aislamiento.
- Suite global y migraciones sin línea base limpia; cobertura y repetibilidad no medidas.
- Riesgo potencial H-017 en selección dinámica de base en registro; requiere validación.
- Frontend, Android, CI remoto y resto de ECO/INT sin evidencia.
- Interpretar los totales históricos 558/307/251 como estadística válida llevaría a un cierre falso.

## 15. Condiciones necesarias para cerrar la Fase 1

1. Aceptar o rechazar formalmente los cambios de `94a3b7fc` tras revisar el diff.
2. Aislar los imports fuera de alcance y ejecutar la suite incluida completa y la prueba HTTP negativa de pagos contra la aplicación completa.
3. Corregir H-016 y añadir pruebas de regresión de concurrencia, moneda/estado, duplicados, borrado y atomicidad.
4. Completar la verificación del esquema incluido (defaults, constraints, triggers, tipos) y decidir la política para H-004 y H-010.
5. Completar la matriz ECO e INT con datos sintéticos y entorno de recuperación integral.
6. Obtener evidencia ejecutada de frontend, Android y CI remoto, o documentar excepciones aprobadas formalmente.
7. Repetir la selección limpia y contar con estadística válida y verificable; no usar los totales históricos como cierre.
8. Mantener RRHH, nómina y, hasta demostrar independencia y obtener autorización, liquidaciones y personas fuera del alcance.

## 16. Recomendación técnica

No declarar cerrada la Fase 1 y no iniciar el desarrollo del módulo contable. El avance es parcial y existen hallazgos críticos y altos abiertos. La siguiente acción es que el responsable revise y decida sobre los cambios pendientes de `94a3b7fc`; después, aislar los imports bloqueantes para obtener una corrida completa limpia y corregir la integridad de pagos y la deriva de esquema.
