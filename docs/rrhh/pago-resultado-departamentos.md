# Pago por Resultado por departamentos

## Objetivo

Separar el presupuesto global del cálculo individual. Un Pago por Resultado tendrá un monto global y una distribución explícita entre departamentos. Cada departamento tendrá su propio conjunto de empleados evaluados y su asignación será la base de la fórmula individual existente.

## Flujo acordado

1. Crear el Pago por Resultado e indicar período, fechas, descripción y monto global.
2. Distribuir el monto global entre departamentos. La suma de asignaciones no puede superar ni quedar por debajo del monto global al confirmar la distribución.
3. Consultar los empleados evaluados de cada departamento para el período y permitir seleccionar los que participan.
4. Calcular cada departamento por separado usando su monto asignado:
   - promedio general de puntuaciones de los empleados seleccionados del departamento;
   - coeficiente individual = puntuación / promedio general;
   - devengado individual = coeficiente × monto asignado al departamento / suma de coeficientes del departamento;
   - impuesto y neto según las reglas actuales.
5. Guardar los importes calculados como resultado histórico del pago.

## Reglas

- Pago por Resultado continúa siendo independiente de Nómina.
- No cambiar la fórmula ni el cálculo de impuestos existente.
- Cada empleado pertenece a un departamento para este cálculo y no puede repetirse en más de una distribución del mismo pago.
- La suma de los importes departamentales debe coincidir exactamente con el monto global, a dos decimales.
- Los importes generados quedan congelados. Cambiar objetivos, puntuaciones o evaluaciones posteriormente no modifica un pago ya generado.
- La eliminación de una evaluación no recalcula lotes históricos.
- Un empleado sin evaluación válida en el período no participa en el cálculo.
- Mantener trazabilidad del departamento, evaluación, puntuación, coeficiente, devengado, impuesto y neto usados al generar el pago.

## Modelo previsto

- Cabecera de pago: monto global, período, fechas, descripción y estado.
- Distribución departamental: pago, departamento, monto asignado y estado.
- Detalle individual: pago, departamento, empleado, evaluación y valores congelados del cálculo.

## Estado de implementación

Esta PR inicia la separación del ciclo histórico: evita que la eliminación de evaluaciones no utilizadas dispare recálculos de pagos ya generados. La siguiente parte de la implementación debe introducir las distribuciones departamentales, validación de suma exacta, cálculo aislado por departamento, endpoints, interfaz y pruebas de integración/migración.
