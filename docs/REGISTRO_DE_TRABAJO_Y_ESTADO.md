# Registro de trabajo y estado — Caguayo

## 2026-11-30 — Normalización numérica a dos decimales

### Criterio acordado
- Los campos numéricos de negocio se almacenan y presentan con dos decimales.
- Se conservan enteros técnicos, identificadores y claves foráneas.
- El redondeo acordado es `ROUND_HALF_UP`.
- Las cantidades de negocio pueden admitir fracciones (por ejemplo, 2.40).

### Cambios incluidos en esta revisión
- Añadida utilidad backend para cuantizar valores con `Decimal` a dos decimales.
- Añadida prueba unitaria de redondeo.
- Añadida migración Alembic para normalizar columnas numéricas de negocio del esquema PostgreSQL, excluyendo PK, FK y campos técnicos.
- Normalizados modelos de compras, ventas, inventario y RRHH seleccionados.
- Actualizados DTO de compras, ventas y RRHH para cantidades/horas decimales.
- Actualizadas utilidades frontend para redondear y presentar dos decimales por defecto.
- Actualizadas pruebas de formato decimal.
- Los coeficientes de ficha de costo pasan a dos decimales según la política acordada.

### Excepciones técnicas preservadas
`puerto`, `status_code`, `ano_fiscal`, `orden`, `numero_etapa`, `sucursal`, claves primarias, claves foráneas y `calificaciones.valor` (catálogo discreto 5/10/100).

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
- `models/ficha_costo.py` sigue declarando `NUMERIC(22,16)` para coeficientes y `NUMERIC(20,6)` para importes, mientras la migración deja esas columnas en `NUMERIC(38,2)`. Una base nueva creada con `create_all` queda con un esquema distinto de una base migrada. Hay que elegir: bajar el modelo a dos decimales o excluir `ficha_costo` de la conversión.
- `downgrade` sigue siendo intencionalmente manual (restaurar respaldo).
- Validar la migración y las cantidades fraccionarias contra una copia de la base real antes de desplegar.
