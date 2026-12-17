# Nómina según tipo de asistencia

La nómina distingue la modalidad de asistencia vigente en el contrato a la fecha final del período (si no existe contrato, utiliza la configuración del empleado).

## Asistencia fija (`NO_LIBRE`, equivalente funcional a FIJO)
- Convierte el salario mensual en tarifa horaria usando las horas y días pactados.
- Calcula el importe a partir de los minutos registrados en el período.
- Separa el importe de horas ordinarias y extras.
- Si faltan salario, horas o días pactados, la tarifa resulta cero.

## Asistencia libre (LIBRE)
- No convierte el salario mensual en tarifa horaria.
- Conserva el salario mensual pactado completo como salario base.
- Las marcaciones no aumentan ni reducen automáticamente el salario.
- No calcula horas extras automáticamente.

## Conceptos comunes
Bonificaciones, deducciones e impuesto siguen aplicándose con las reglas actuales. Las deducciones explícitas pueden reducir el neto; no se generan descuentos por ausencia a partir de las marcaciones de empleados LIBRE.

Los importes se calculan al seleccionar empleados en la pre-nómina y quedan congelados al confirmar la nómina.
