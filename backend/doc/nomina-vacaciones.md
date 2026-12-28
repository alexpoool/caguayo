# Nómina de vacaciones

La nómina de vacaciones utiliza cabecera y detalle propios y no modifica los acumuladores históricos.

- `nomina_vacaciones`: descripción, fecha, moneda, tasa, impuesto y estado.
- `nomina_vacaciones_empleados`: empleado, saldos disponibles congelados, días e importe consumidos, conceptos adicionales y datos de pago.
- Los días proceden de `stock_vacaciones`; el salario procede de `stock_salarios`. Solo se toman stocks generados por nóminas ordinarias confirmadas.
- El consumo se registra en el detalle y se descuenta lógicamente al consultar los saldos. No se modifican ni eliminan las filas de stock.
- Los consumos parciales son permitidos. El salario consumido se calcula proporcionalmente a los días consumidos.
- La confirmación vuelve a validar los saldos y bloquea las filas fuente dentro de la transacción para impedir consumos concurrentes duplicados.
- Una nómina confirmada se anula lógicamente; al anularla, sus consumos dejan de descontarse y el saldo vuelve a estar disponible.
- Bonificaciones y deducciones se calculan con los movimientos vigentes en la fecha de la nómina y siguen siendo editables.\n- P.A.T. conserva su catálogo de condiciones extra, horas, tarifa histórica y pago, mediante una tabla puente específica de vacaciones.\n- Impuesto y pagos se gestionan en el detalle de la nómina de vacaciones.
