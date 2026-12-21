# Pruebas a realizar — idempotencia de pagos

Esta carpeta conserva el plan de verificación para evaluar la idempotencia del registro de pagos y sus distribuciones.

## Objetivo

Comprobar que reintentos, dobles pulsaciones y solicitudes simultáneas no creen pagos ni distribuciones duplicadas y que una clave no pueda reutilizarse con datos distintos.

## Casos pendientes de ejecutar

| ID | Caso | Resultado esperado |
|---|---|---|
| IDEMP-01 | Registrar un pago distribuido entre dos facturas. | Se crea un pago y dos distribuciones. |
| IDEMP-02 | Repetir exactamente la solicitud con la misma clave. | Se devuelve el pago original; no se crean filas ni se alteran saldos. |
| IDEMP-03 | Reutilizar la clave cambiando el importe. | HTTP 409; el pago original permanece intacto. |
| IDEMP-04 | Reutilizar la clave cambiando cliente, moneda, referencia o distribución. | HTTP 409; no se modifica la operación original. |
| IDEMP-05 | Enviar simultáneamente dos solicitudes con la misma clave. | Un único pago y una distribución por obligación; ambas respuestas identifican el mismo pago o una respuesta controlada equivalente. |
| IDEMP-06 | Reintentar el registro desde la pantalla de una factura después de perder la respuesta. | Se recupera el pago original aunque el saldo ya haya sido actualizado. |
| IDEMP-07 | Usar una clave nueva con una referencia ya utilizada. | HTTP 409; no se crea otro pago. |
| IDEMP-08 | Repetir una operación tras cerrar y volver a abrir el formulario. | La clave persistida para el intento original se reutiliza; una operación nueva recibe otra clave. |
| IDEMP-09 | Verificar los importes de las facturas después de reintentos. | Los saldos pagados solo aumentan una vez. |

## Seguridad de los datos

- Ejecutar únicamente contra una base PostgreSQL local y desechable/de pruebas; el runner rechaza hosts remotos.
- El runner exige `CAGUAYO_TEST_DATABASE_URL`; nunca toma automáticamente `DATABASE_URL` del entorno.
- La URL debe usar `localhost`, `127.0.0.1` o `::1` y un nombre de base que identifique explícitamente `test` o `testing`.
- La suite usa fixtures que conectan a `DATABASE_URL`; el runner sobrescribe tanto `DATABASE_URL` como `AUTH_DATABASE` con el destino aislado.
- No ejecutar toda la suite indiscriminadamente para esta evaluación.
- Preparar datos exclusivos de prueba (cliente, moneda y obligaciones cobrables) y limpiarlos al terminar.
- No considerar aprobado un caso solo porque la API devuelva 200: verificar también cantidad de pagos, distribuciones y saldos.
- El runner diferencia casos ejecutados de omitidos. Una ejecución con todos los casos omitidos, sin casos ejecutados o con `xpassed` inesperados nunca se marca como aprobada.
- Conservar los informes generados por `./tests a realizar/run.sh`.

## Estado

Los escenarios están documentados. La automatización de los escenarios de integración queda pendiente de preparar fixtures aislados y datos de prueba controlados. El ejecutor valida el destino antes de iniciar pytest y archiva cada ejecución.
