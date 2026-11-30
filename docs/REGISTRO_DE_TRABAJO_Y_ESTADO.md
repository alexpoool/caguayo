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
