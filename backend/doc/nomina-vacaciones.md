# Nómina de vacaciones

La nómina de vacaciones utiliza cabecera y detalle propios y no modifica los acumuladores históricos.

- `nomina_vacaciones`: descripción, fecha, moneda, tasa, impuesto y estado.
- `nomina_vacaciones_empleados`: empleado, saldos disponibles congelados, días e importe consumidos, conceptos adicionales y datos de pago.
- Los días proceden de `stock_vacaciones`; el salario procede de `stock_salarios`. Solo se toman stocks generados por nóminas ordinarias confirmadas.
- El consumo se registra en el detalle y se descuenta lógicamente al consultar los saldos. No se modifican ni eliminan las filas de stock.
- Cada detalle se vincula a una o varias solicitudes aprobadas de tipo vacaciones mediante `nomina_vacaciones_solicitudes`; cada solicitud solo puede tener una asignación activa.
- Los días se calculan desde el rango inclusivo de cada solicitud: lunes a sábado son laborables y domingo es descanso (48 horas semanales, 8 horas por jornada y 192 horas mensuales).
- Los días consumidos deben coincidir con la suma de jornadas laborables de las solicitudes vinculadas. No se editan manualmente.
- El salario consumido se calcula proporcionalmente: saldo salarial disponible × días de las solicitudes / días acumulados disponibles.
- La confirmación bloquea y valida las solicitudes aprobadas dentro de la misma transacción. Si el período ya terminó, marca la relación como `consumida`; si todavía está en curso o es futuro, la marca como `reservada`.
- Las reservas también se descuentan del saldo disponible para impedir comprometer dos veces el mismo acumulado. Cuando termina el rango solicitado, la siguiente operación de lectura/gestión de nóminas las reconcilia a `consumida`.
- La confirmación vuelve a validar los saldos y bloquea las filas fuente dentro de la transacción para impedir consumos concurrentes duplicados.
- Una nómina confirmada se anula lógicamente; al anularla sin pagos, sus relaciones con solicitudes pasan a `liberada`, los consumos dejan de descontarse y las solicitudes pueden asignarse de nuevo.
- Bonificaciones y deducciones se calculan con los movimientos vigentes en la fecha de la nómina y siguen siendo editables.
- P.A.T. conserva su catálogo de condiciones extra, horas, tarifa histórica y pago, mediante una tabla puente específica de vacaciones.\n- Impuesto y pagos se gestionan en el detalle de la nómina de vacaciones.
