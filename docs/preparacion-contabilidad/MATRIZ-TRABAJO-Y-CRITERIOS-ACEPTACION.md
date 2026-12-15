# Matriz de trabajo y criterios de aceptación previos a contabilidad

## 1. Propósito y reglas

Esta matriz convierte el diagnóstico, la auditoría y CI en trabajo verificable. No autoriza implementar todavía el módulo contable.

- Trabajar solo en `feat/modulo-contabilidad`; no modificar `dev` ni fusionar ramas.
- No relajar reglas de negocio, constraints ni asserts para conseguir CI verde.
- Cada corrección debe tener prueba que reproduzca el problema y evidencia de solución.
- No ejecutar cambios de esquema o perfilados sobre producción; usar bases efímeras o copias autorizadas.
- No marcar una tarea como verificada solo porque compile.

Estados: Pendiente, En análisis, En curso, Bloqueado y Verificado. Verificado exige commit y prueba enlazados.

## 2. Evidencia de partida

- Workflow: `CI - Preparación del módulo de contabilidad`.
- Ejecución: [Actions #10](https://github.com/alexpoool/caguayo/actions/runs/49597561798).
- Commit probado: `c021c7621e23019c9196340d289f5fcf242c8f9c`.
- Backend: 990 pruebas, 851 correctas, 135 fallidas y 4 omitidas. Migraciones, inicialización de oficina/administrador y compilación Python pasaron.
- Frontend: TypeScript, ESLint, controles UI, build y tamaño del bundle pasaron. Fallaron arquitectura, paleta, cinco pruebas unitarias, medición de carga y Playwright.
- `frontend/package.json` declara `e2e: playwright test`; E2E debe ejecutarse realmente y no omitirse silenciosamente.
- El comando `find` del workflow tiene escapes incorrectos en los paréntesis. La ejecución #10 es evidencia de ese commit, no de commits posteriores.

## 3. Matriz de trabajo

| ID | Prioridad | Problema | Trabajo necesario | Prueba exigida | Criterio de aceptación |
|---|---|---|---|---|---|
| CI-01 | P0 | Detección Playwright rompe Bash | Corregido el escapado de `find` en commit `a0976295`; falta estabilizar el entorno y las pruebas E2E | [Actions #11](https://github.com/alexpoool/caguayo/actions/runs/49601128985): `pnpm e2e` se ejecutó | Parcial: detección corregida; aceptación completa pendiente de E2E estable y verde |
| BE-01 | P0 | 135 fallos backend | Agrupar por causa y reparar fixtures, datos y contratos reales | Suite completa y resultados por prueba | Todas las pruebas aplicables pasan; skips justificados |
| BE-02 | P0 | `KeyError: 'Formal'` | Revisar catálogo/seed/fixture RRHH y expectativa | Test aislado y suite RRHH | Dato de referencia reproducible y test funcional válido |
| BE-03 | P0 | Repositorio/import de solicitud de servicio | Contrastar módulo, servicio, repositorio e imports | Tests del repositorio y consumidores | Import y contrato coherentes; sin mocks que oculten ausencia |
| BE-04 | P0 | Test de venta sin stock | Preparar stock válido en fixture; conservar validación | Casos con stock, sin stock y concurrencia | Venta sin stock rechazada; venta válida descuenta correctamente |
| BE-05 | P0 | Fixtures incumplen constraints | Corregir factories/datos de facturas, convenios, empleados y otros modelos afectados | Tests de integridad | Datos de test respetan el esquema; no se eliminan constraints |
| FE-01 | P0 | Application importa infraestructura en competencias | Crear puerto en application, adapter HTTP en infrastructure y composición correcta | `pnpm check:arch` | Dirección de dependencias correcta |
| FE-02 | P1 | Colores fuera de paleta | Sustituir hex/teal/cyan en HomeDashboardPreview, HomePage y ProyectosPage por tokens oficiales | `pnpm check:palette` | Checker pasa y se conserva contraste |
| FE-03 | P1 | Cinco tests frontend fallan | Investigar ventas, CreateButton, PageHeader y useInfiniteList; corregir código o expectativa justificada | Tests aislados y Vitest completo | Tests válidos pasan sin quitar asserts |
| FE-04 | P1 | Medición de carga falla | Inspeccionar script, entorno, métrica, baseline y salida | Ejecución repetible y log completo | Umbral justificado; no se eleva para ocultar regresiones |
| SEC-01 | P0 | Autorización económica inconsistente | Matriz de permisos por endpoint/acción y dependencia; proteger lecturas y mutaciones | API sin token, sin permiso, autorizado | 401/403 correctos y operaciones autorizadas funcionales |
| TEN-01 | P0 | Aislamiento tenant/dependencia no probado | Revisar selección de DB, contexto y filtros de lectura/escritura | Dos tenants/dependencias y usuarios cruzados | Imposible leer o alterar datos ajenos |
| DOC-01 | P0 | Pago ligado a una factura; sin anticipos | Separar movimiento de pago y aplicación a obligaciones; permitir parciales, múltiples y no aplicados | Un pago-varias facturas, varios pagos-una factura, anticipos | Aplicado + no aplicado concilia; sin sobreaplicación |
| DOC-02 | P0 | FK cascade y borrado de evidencia | Definir anulación/reversión y revisar FK/endpoints antes de migrar | Borrado/anulación y conservación histórica | Documentos confirmados no destruyen pagos; reverso conserva original, actor y motivo |
| DOC-03 | P0 | Acumulados duplicados | Fuente de verdad, atomicidad, bloqueo/concurrencia y reconciliación | Fallo transaccional y operaciones concurrentes | Saldos coinciden con movimientos/aplicaciones |
| DOC-04 | P1 | Dos modelos de facturación | Documentar diferencias y contrato común/adaptadores | Pruebas contractuales general y servicios | Origen identificable; sin doble reconocimiento |
| TRE-01 | P1 | Tesorería no demostrada | Inventariar flujos; diseñar caja/bancos, entradas, salidas, transferencias y conciliación si falta | Entradas, salidas, transferencias, saldos y conciliación | Transferencia no crea ingreso/gasto ni dinero |
| COM-01 | P1 | Ciclo compra/proveedor incompleto | Trazar orden, recepción, factura proveedor, obligación y pago; gastos no inventariables | Recepción parcial/total, devolución y pago | Compra, recepción, gasto, deuda y desembolso diferenciados |
| LIQ-01 | P1 | Liquidación confundida con desembolso | Separar devengo, aprobación, obligación, orden y pago real | Pendiente, confirmada, pagada y revertida | Confirmación no reduce banco sin evidencia de desembolso |
| INV-01 | P1 | Costos/inventario sin reglas completas | Definir movimientos, valoración y costo histórico | Entrada, salida, devolución, transferencia, ajuste | Existencias y costo reproducibles; sin duplicar salidas |
| CUR-01 | P1 | Moneda/tasa/precisión heterogéneas | Moneda funcional, tasa fechada, escala, redondeo y valores originales | Conversión y redondeo por fecha/moneda | No sumar monedas sin conversión trazable |
| MIG-01 | P0 | Bootstrap Alembic no comparado entre bases | Revisar heads/grafo; comparar base nueva, migrada y tenants | Upgrade y comparación de esquemas | Mismo esquema esperado; no marcar revisiones sin verificar efectos |
| DATA-01 | P1 | Calidad de datos reales desconocida | Perfilar nulos, huérfanos, duplicados, monedas y diferencias de importes | Reporte protegido por tenant/período | Históricos clasificados sin inventar valores |
| INT-01 | P1 | Integración idempotente no demostrada | Definir evento, clave idempotente, acuse, reintento, rechazo y reversión | Duplicado, timeout, reintento y rectificación | Un evento origen no se integra dos veces y queda trazable |
| UI-01 | P2 | Mapa frontend incompleto | Pantalla → acción → endpoint → permiso → servicio → modelo/tabla | Matriz y tests de acciones sensibles | Todas las acciones financieras identificadas |
| OPS-01 | P2 | Restauración no verificada | Probar backup/restauración en entorno controlado | Evidencia de restauración | Integridad y procedimiento documentados |

## 4. Secuencia de ejecución

1. Desbloquear CI: CI-01, BE-01 a BE-05 y FE-01 a FE-04.
2. Seguridad y persistencia: SEC-01, TEN-01, MIG-01, DOC-02 y DOC-03.
3. Ciclo financiero: DOC-01, DOC-04, TRE-01, COM-01 y LIQ-01.
4. Fuentes económicas: INV-01 y CUR-01.
5. Integración y operación: DATA-01, INT-01, UI-01 y OPS-01.
6. Ejecutar la batería completa y revisar criterios globales.

Las tareas se implementarán en cambios pequeños, con commits revisables; el orden no implica un único commit.

## 5. Criterios globales de entrada al módulo contable

- [ ] CI backend/frontend verde en el commit candidato y E2E ejecutado realmente.
- [ ] Fallos y skips justificados; no se han debilitado reglas ni constraints.
- [ ] Autenticación, permisos y aislamiento probados en endpoints económicos.
- [ ] Documentos y pagos conservan evidencia; anulaciones/reversiones probadas.
- [ ] Aplicaciones, anticipos, saldos y conciliaciones consistentes.
- [ ] Compras, servicios, liquidaciones, ventas e inventario con semántica documentada.
- [ ] Monedas, fechas, precisión y tasas con reglas verificables.
- [ ] Esquemas de base central y tenants comparados; migraciones probadas.
- [ ] Datos históricos perfilados y clasificados.
- [ ] Contrato de integración idempotente y trazable probado.
- [ ] Auditoría actualizada con evidencias y limitaciones aceptadas.

## 6. Registro de ejecuciones

| Fecha | Commit | CI | Resultado |
|---|---|---|---|
| 2026-12-15 | `c021c7621e23019c9196340d289f5fcf242c8f9c` | [#10](https://github.com/alexpoool/caguayo/actions/runs/49597561798) | Fallida: backend 851/990; frontend falló arquitectura, paleta, unit tests, medición de carga y Playwright |
| 2026-12-15 | `a0976295e6fa18c0911eb038c2f57b61029ace0f` | [#11](https://github.com/alexpoool/caguayo/actions/runs/49601128985) | Fallida: backend 851/990; frontend con 5 unit tests y 12 E2E fallidos; Playwright ya se ejecuta. Ver análisis detallado en `RESULTADOS-CI-2026-12-15.md` |

Añadir una fila por ejecución. No marcar tareas verificadas sin commit y evidencia de prueba.
