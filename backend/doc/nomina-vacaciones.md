# Nómina de vacaciones

La nómina de vacaciones utiliza cabecera y detalle propios y no modifica los acumuladores históricos.

- `nomina_vacaciones`: descripción, fecha, moneda, tasa, impuesto y estado.
- `nomina_vacaciones_empleados`: empleado, saldos disponibles congelados, días e importe consumidos, conceptos adicionales y datos de pago.
- Los días proceden de `stock_vacaciones`; el salario procede de `stock_salarios`. Solo se toman stocks generados por nóminas ordinarias confirmadas.
- El consumo se registra en el detalle y se descuenta lógicamente al consultar los saldos. No se modifican ni eliminan las filas de stock.
- Los consumos parciales son permitidos. El salario consumido se calcula proporcionalmente a los días consumidos.
- La confirmación vuelve a validar los saldos y bloquea las filas fuente dentro de la transacción para impedir consumos concurrentes duplicados.
- Una nómina confirmada se anula lógicamente; al anularla, sus consumos dejan de descontarse y el saldo vuelve a estar disponible.
- Bonificaciones, deducciones, P.A.T., impuesto y pagos se mantienen como conceptos del detalle de la nómina de vacaciones.
