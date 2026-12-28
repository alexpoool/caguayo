# Nómina de vacaciones

La nómina de vacaciones tiene cabecera y detalle propios; no reutiliza la tabla `nomina` ni altera los acumuladores históricos.

- `nomina_vacaciones`: descripción, fecha, moneda, tasa, impuesto y estado del lote.
- `nomina_vacaciones_empleados`: empleado, saldos disponibles congelados, días e importe consumidos, conceptos adicionales y datos de pago.
- Los días disponibles proceden de `stock_vacaciones`; el importe disponible procede de `stock_salarios`.
- La confirmación deberá registrar el consumo sin modificar ni borrar filas de stock. Los saldos no consumidos seguirán disponibles para futuras nóminas.
- Los estados siguen el ciclo `pre_nomina` → `nomina`; una nómina confirmada se anula lógicamente para conservar trazabilidad.

Esta primera entrega establece el esquema. Los servicios de cálculo, consumo transaccional, rutas y pantalla se implementarán sobre estas tablas en la siguiente fase.
