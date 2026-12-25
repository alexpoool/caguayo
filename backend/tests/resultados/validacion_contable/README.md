# Evidencias de validación contable

Los informes generados por `tests/ejecutar_validacion_contable.py` se guardan aquí:

- `validacion_contable_<fecha>.log`: salida completa de pytest, incluidos fallos, advertencias y resumen.
- `validacion_contable_<fecha>.xml`: informe JUnit XML para integración continua y análisis.
- `resultado_ultima_ejecucion.txt`: copia del último registro.
- `resultado_ultima_ejecucion.xml`: copia del último informe JUnit.

La suite actual ejecuta el ciclo de pagos sobre PostgreSQL y exige que `DATABASE_URL` apunte exclusivamente a la base desechable `caguayo_documental_test`.

No se consideran validados los bloques funcionales que todavía no tengan pruebas implementadas y ejecutadas.
