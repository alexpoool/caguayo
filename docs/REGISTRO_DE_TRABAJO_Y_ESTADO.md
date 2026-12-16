# Registro de trabajo y estado — Caguayo

## 2026-11-30 — Normalización numérica a dos decimales

### Criterio acordado
- Los campos numéricos de negocio se almacenan y presentan con dos decimales.
- Se conservan enteros técnicos, identificadores y claves foráneas.
- El redondeo acordado es `ROUND_HALF_UP`.
- Las cantidades de inventario, compras y ventas también se redondean obligatoriamente a dos decimales.

### Cambios incluidos en esta revisión
- Añadida utilidad backend para cuantizar valores con `Decimal` a dos decimales.
- Añadida prueba unitaria de redondeo.
- Añadida migración Alembic para normalizar columnas numéricas de negocio del esquema PostgreSQL, excluyendo PK, FK y campos técnicos.
- Normalizados modelos de compras, ventas, inventario y RRHH seleccionados.
- Actualizados DTO de compras, ventas y RRHH para cantidades/horas decimales.
- Actualizadas utilidades frontend para redondear y presentar dos decimales por defecto.
- Actualizadas pruebas de formato decimal.
- Ficha de Costo queda completamente fuera de la política; conserva sus coeficientes y precisiones originales.

### Excepciones técnicas preservadas
`puerto`, `status_code`, `ano_fiscal`, `orden`, `numero_etapa`, `sucursal`, claves primarias, claves foráneas, `tipo_movimiento.factor`, `calificaciones.valor` (catálogo discreto 5/10/100) y todas las tablas `ficha_*`.

### Riesgos y pasos pendientes de validación
- La migración debe ejecutarse solo después de un respaldo verificado de PostgreSQL.
- El downgrade automático no es seguro porque el redondeo y las cantidades fraccionarias pueden perder información previa.
- Se requiere ejecutar la suite backend/frontend y revisar las consultas/servicios que aún operen con cantidades enteras.
- Se requiere contrastar el inventario dinámico de la migración con el esquema desplegado antes de aplicarla en producción.
- No se ha ejecutado esta migración contra una base de datos real en esta sesión.

### Estado
Cambios preparados en la rama `dev`. No se debe considerar validado el despliegue hasta completar las pruebas automatizadas y la comprobación de datos en una copia de la base real.

### Análisis y correcciones posteriores (2026-11-30)
- Corregido un import circular: los DTO importaban `src.utils.decimal`, lo que ejecutaba `src.utils.__init__` y arrastraba auth → servicios → repositorios → `src.dto`. La utilidad vive ahora en `src/core/rounding.py`; `src/utils/decimal.py` solo reexporta por compatibilidad.
- Corregida la migración: su `down_revision` apuntaba a dos revisiones que no eran cabeza y creaba una cuarta cabeza. Ahora fusiona `renumerar_codigos_etl`, `rename_comision_gestion` y `add_liquidacion_referencias`; `alembic heads` devuelve una sola cabeza.
- Alineados los DTO que aún declaraban `int` campos que el modelo ya guarda como `Decimal`: movimientos, contratos (ítems de factura y venta efectiva), convenios (ítems de anexo y devoluciones), ofertas de tienda y productos en liquidación.
- Añadido redondeo faltante en `RrhhEmpleadoUpdate` y rechazo explícito de `NaN`/infinito en la utilidad de redondeo.
- Añadida validación `0..100` a `AnexoBase.comision`, que ya exigía su prueba.
- Nuevas pruebas: import en frío de `src.dto`, contrato DTO↔modelo, redondeo y serialización JSON por DTO, y una sola cabeza de Alembic.

Resultado local: 123 pruebas unitarias en verde (incluye `test_dto_validations` y `test_dj08_dto`). Las pruebas de integración no se ejecutaron: PostgreSQL no estaba levantado en la máquina. Las pruebas frontend pasan salvo `useInfiniteList.test.tsx`, que falla también en aislamiento y no está relacionada con este cambio.

### Pendiente de decisión
- La decisión pendiente se resolvió: se excluye todo el módulo de Ficha de Costo, incluidas `ficha_costo`, `ficha_insumo`, `ficha_mano_obra`, `ficha_tarifa` y futuras tablas con prefijo `ficha_`.
- `downgrade` sigue siendo intencionalmente manual (restaurar respaldo).
- Validar la migración contra una copia de PostgreSQL antes de desplegar; la sesión no tiene acceso a la base de datos real.


## Segunda revisión — política numérica definitiva (2026-11-30)

### Decisiones confirmadas
- Los importes, precios, salarios, pagos, saldos y cantidades de inventario/compras/ventas se almacenan con dos decimales.
- El redondeo de entradas es decimal `ROUND_HALF_UP`; no se usa `FLOAT` binario para importes.
- Las cantidades fraccionarias también se limitan a dos decimales (opción A confirmada).
- Ficha de Costo se excluye completamente. Se restauraron los valores originales de sus coeficientes y la precisión original de sus modelos.
- También se excluye `ficha_tarifa`, porque sus tarifas horarias pertenecen al cálculo de Ficha de Costo.

### Correcciones incorporadas
- La migración ya no convierte todos los enteros no identificadores. Solo permite columnas INTEGER de cantidad enumeradas explícitamente; otros enteros técnicos/discretos permanecen enteros.
- Se excluyen explícitamente todas las tablas cuyo nombre comienza por `ficha_`, cubriendo las cuatro tablas conocidas y futuras tablas auxiliares del módulo.
- `calificaciones.valor` y `tipo_movimiento.factor` quedan protegidos como valores discretos.
- Se añadió una política reutilizable y pruebas unitarias para la selección de columnas de la migración.
- Se actualizó el esquema SQL para representar las columnas de negocio conocidas a dos decimales y conservar las precisiones de las tablas `ficha_*`.

### Validación pendiente
- Las pruebas nuevas de política numérica y la suite completa deben ejecutarse en el entorno del proyecto.
- La migración no se ha ejecutado contra PostgreSQL en esta sesión. Antes de aplicarla se requiere respaldo verificado y ensayo sobre una copia real.
- `backend/schema.sql` es un snapshot; para garantizar paridad total con el estado de todos los modelos debe regenerarse desde SQLModel en el entorno de desarrollo y compararse con las migraciones.
- No se afirma que las pruebas previas (123 unitarias y frontend con una excepción ajena) validen estos cambios nuevos.


## 2026-12-01 — Corrección de presentación decimal por módulos

### Criterio aplicado
- Se uniformó la presentación de cantidades comerciales, existencias, precios, importes y saldos a dos decimales en las pantallas y documentos de Compras, Ventas, Inventario, Reportes y Proyectos.
- Se mantuvieron los cálculos internos con Decimal/valores originales; los cambios de interfaz se limitaron al formato de presentación.
- Se habilitó la entrada de cantidades fraccionarias con paso de 0.01 en formularios comerciales de anexos, liquidaciones, ventas y movimientos de inventario, sustituyendo parseos enteros por decimales donde correspondía.
- Se mantuvo la exclusión total de Ficha de Costo; no se modificaron sus modelos, DTO, cálculos, migraciones ni componentes.

### Archivos frontend actualizados
- Compras: creación y consulta de liquidaciones, productos en liquidación y anexos.
- Ventas: ventas en efectivo, selector de productos, facturas, ofertas y sus detalles/documentos.
- Inventario: movimientos, recepciones, formularios de movimiento/ajuste y listado de productos.
- Reportes: movimientos por dependencia y por producto.
- Proyectos: tareas por etapa y documento de factura.

### Validación
- Cambios registrados en esta revisión de la rama `dev`.
- Pendiente ejecutar los chequeos TypeScript/lint y las suites frontend/backend en un entorno con dependencias instaladas; no se considera validado por CI hasta que esos procesos finalicen.


## 2026-12-03 — Corrección en migración ETL: cálculo en liquidaciones

### Reglas financieras confirmadas
- `liquidacion.importe` y `persona_liquidacion.importe` conservan el importe bruto de `artista_liquidacion.importe`.
- `comision_gestion_importe` / `importe_agencia` se calculan sobre el importe bruto: `importe * porcientocaguayo / 100`.
- `tributario_monto` se calcula sobre `devengado`: `devengado * tributario / 100`.
- `comision_bancaria` se transforma de porcentaje legado a importe monetario sobre el bruto: `importe * comision_bancaria_porcentaje / 100`.
- Los porcentajes del dump se mantienen como porcentajes en sus campos de porcentaje. Los importes derivados se redondean a dos decimales con ROUND_HALF_UP.
- `neto_pagar` se conserva como dato monetario independiente y no se sustituye por el bruto.

### Saldo de proyectos
- La Fase O ya calcula el saldo inicial con la suma de `neto_pagar`.
- La Fase P ahora guarda el bruto en `persona_liquidacion.importe` y mantiene el neto en `neto_pagar`.
- El repositorio de servicios descuenta `neto_pagar` de `persona_etapa.por_cobrar`; el verificador ETL comprueba el mismo invariante.
- No se altera la fórmula financiera general del servicio; únicamente la base utilizada para calcular el total liquidado que reduce el saldo.

### Validación
- Se añadieron/actualizaron pruebas unitarias de conversión porcentual y separación entre bruto y neto.
- No se ejecutó una base PostgreSQL ni el volcado comercial en esta sesión; las pruebas que dependen de `dumps/comercial.sql` requieren ese archivo.
- No se creó pull request. El trabajo queda en la rama de corrección para revisión posterior.


## 2026-12-15 — Plan maestro de preparación para el módulo de contabilidad

### Documentación incorporada
- Se creó `docs/pre-contabilidad/README.md` como índice de la etapa.
- Se creó `docs/pre-contabilidad/PLAN_MAESTRO_PRECONTABILIDAD.md` con el alcance, diagnóstico requerido, áreas funcionales, arquitectura, regulación, pruebas, fases y criterios de salida antes de desarrollar contabilidad.
- El plan integra la propuesta funcional de facturación y el análisis previo del sistema, distinguiendo los hallazgos preliminares de los aspectos que todavía deben comprobarse en una auditoría completa.

### Alcance de esta revisión
- Solo se modificó documentación.
- No se modificaron modelos, migraciones, servicios, API, frontend, mobile ni datos.
- No se declara completada la auditoría ni se certifica el cumplimiento normativo.
- La ejecución del plan comienza por el diagnóstico verificable del estado actual y la recopilación de decisiones de negocio pendientes.

### Estado
Documentación inicial creada en la rama `pre-contabilidad`. Pendiente revisar el plan, completar el diagnóstico técnico y registrar evidencias, responsables, decisiones y resultados de cada fase.


## 2026-12-15 — Diagnóstico inicial de preparación contable

- Se inspeccionó estáticamente la rama `pre-contabilidad` (commit `d7b39753a0d2ae80b428bf313326ef63d18157e9`): instrucciones, árbol de 1 485 rutas, backend, frontend, mobile, modelos, servicios, rutas, migraciones, pruebas y workflows.
- Se creó `docs/pre-contabilidad/DIAGNOSTICO_INICIAL.md` con hallazgos confirmados por código, riesgos inferidos, aspectos pendientes y plan de verificación.
- Hallazgos prioritarios: endpoints de pagos sin autenticación visible; borrado físico de pagos y FK CASCADE; persistencia del pago y actualización de `pago_actual` en commits separados; moneda opcional sin validación explícita; posible carrera por pagos concurrentes; bootstrap Alembic que crea desde metadata y marca heads sin ejecutar migraciones; suite de pruebas conectada a `DATABASE_URL` y con limpieza destructiva.
- Se añadió `.github/workflows/pre-contabilidad-diagnostico.yml` con jobs de backend/PostgreSQL desechable, frontend y Android.
- GitHub Actions no reportó una ejecución para el commit inspeccionado durante esta sesión. No se afirma que las pruebas hayan pasado; la ejecución y revisión de logs quedan pendientes.
- No se modificó lógica de negocio ni esquema de datos.


### Actualización de CI — primera activación del diagnóstico integral
- GitHub registró el run [#1](https://github.com/alexpoool/caguayo/actions/runs/49617261664), pero terminó en `failure` con cero jobs; no se pudieron recuperar logs de jobs.
- Se ajustaron los nombres de los jobs del workflow y se verificó el YAML corregido en la rama.
- La ejecución del commit corregido `0a11bb8b99a3fc0ef4270aca03ba5bcbbd5cf9f0` queda pendiente. No se declara ningún test aprobado.
