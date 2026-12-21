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

---

## Diagnóstico previo de facturación documental

Se incorpora `diagnostico_facturacion_documental.py` para recopilar información del entorno real antes de continuar las pruebas. Está pensado para ejecutarse en Termux con los servicios habituales de Caguayo levantados.

### Qué recopila

- Sistema, versión de Python y ruta del intérprete.
- Disponibilidad local de PostgreSQL, backend, frontend, Kafka y servidor LLM.
- Respuesta HTTP de solo lectura del backend (`GET /health` y `GET /`).
- Conexión a PostgreSQL, versión del servidor, base y esquema actuales.
- Listado de tablas y columnas de las tablas relevantes para ofertas, prefacturas, facturas, pagos y auditoría.
- Revisiones Alembic aplicadas en la base frente a las revisiones encontradas en el código local.
- Índices y triggers de las tablas documentales.
- Detección explícita de tablas que faltan, incluida `certificacion`, relacionada con el último error de CI.

### Seguridad

- Es un diagnóstico estrictamente de solo lectura.
- No ejecuta Alembic, `create_all`, scripts de inicialización ni pruebas que creen datos.
- No inserta, actualiza ni elimina registros.
- La conexión PostgreSQL se establece en modo `readonly`.
- La contraseña de `DATABASE_URL` se enmascara; no se guarda en el informe.
- El informe no consulta ni exporta datos de negocio: solo metadatos del esquema y del servidor.
- Si no encuentra la URL, informa de ello y no intenta conectarse.

### Ejecución en Termux

Desde la raíz del repositorio:

```bash
python3 "tests a realizar/diagnostico_facturacion_documental.py"
```

Si las dependencias están instaladas en el entorno virtual del backend, también puede ejecutarse con:

```bash
backend/.venv/bin/python "tests a realizar/diagnostico_facturacion_documental.py"
```

El script busca `DATABASE_URL` en el entorno, `backend/.env` y `.env` de la raíz. Para indicar una URL distinta sin modificar archivos, define antes `CAGUAYO_DIAGNOSTIC_DATABASE_URL`. No es necesario compartir credenciales.

El resultado se imprime en pantalla y se guarda automáticamente en `tests a realizar/resultados/diagnostico_facturacion_documental_FECHA_HORA.txt`. Envíame ese informe completo para analizar el esquema y preparar las siguientes pruebas. No ejecutes migraciones todavía.