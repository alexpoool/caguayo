# Diagnóstico del estado de cuenta monetario de clientes

## Objetivo

El script `diagnostico_movimientos_monetarios_cliente.py` recoge en una sola ejecución la información necesaria para validar la integración del estado de cuenta con el esquema real de Caguayo.

Es un diagnóstico **de solo lectura**:
- No ejecuta migraciones.
- No crea ni modifica tablas.
- No inserta, actualiza ni elimina registros.
- No imprime contraseñas ni la URL completa de conexión.
- Genera `informe_diagnostico_movimientos_monetarios_cliente.txt` junto al script.

## Ejecución desde Termux con fish

Con PostgreSQL y los servicios del backend activos, sitúate en la carpeta `backend` del repositorio y ejecuta:

```fish
cd ruta/al/repositorio/caguayo/backend
python tests/diagnostico_movimientos_monetarios_cliente.py
```

El backend debe tener disponible su configuración habitual (`.env` o variables de entorno), especialmente `DATABASE_URL` y `AUTH_DATABASE`. No escribas las credenciales en el comando ni las compartas en el informe.

Si utilizas un entorno virtual, actívalo antes de ejecutar el comando.

## Qué información recoge

1. Versión de Python y dependencias relevantes.
2. Importación del modelo y del catálogo de permisos.
3. Tablas y columnas existentes para clientes, monedas, facturas de servicio, pagos, distribuciones, devoluciones y auditoría.
4. Claves foráneas reales y reglas `ON DELETE`.
5. Revisión aplicada de Alembic.
6. Presencia de los nueve permisos y sus asignaciones a grupos.
7. Conteos de filas de las tablas financieras relevantes, sin mostrar datos personales ni importes.
8. Rutas HTTP relacionadas que ya estén registradas en la aplicación.
9. Errores de importación o conexión que impidan validar el entorno.

## Qué debes devolver

Comparte el contenido completo del archivo:

`backend/tests/informe_diagnostico_movimientos_monetarios_cliente.txt`

Si el diagnóstico termina con error, comparte también el texto de error que aparece al final. El informe no debe contener credenciales; aun así, revísalo antes de compartirlo.

**Importante:** no ejecutes `alembic upgrade`, no cambies la base de datos y no crees datos de prueba para este diagnóstico. Las pruebas de escritura y concurrencia se prepararán sobre una base de pruebas aislada cuando el backend de esta funcionalidad esté implementado.


## Informes automáticos de TODAS las ejecuciones de pytest

La suite ahora genera automáticamente un informe Markdown al finalizar cualquier ejecución de pytest que cargue `backend/tests/conftest.py`, tanto si se ejecuta toda la suite como si se ejecuta un archivo o una prueba individual.

El archivo se crea o reemplaza en:

`backend/tests/resultados/resultado_ultima_ejecucion.md`

Incluye:
- Fecha, comando y código de salida.
- Cantidad de pruebas recogidas.
- Resumen de correctas, fallidas, errores y omitidas.
- Identificador y duración de cada prueba.
- Detalle de los fallos y errores (limitado para evitar informes excesivamente grandes).

### Ejecución recomendada

Desde `backend/`, para ejecutar la suite completa con confirmación de seguridad:

```fish
python tests/ejecutar_todos_los_tests.py
```

Este lanzador conserva además la salida completa de pytest en:

`backend/tests/resultados/resultado_ultima_ejecucion.txt`

Para una ejecución directa de pytest, por ejemplo:

```fish
python -m pytest tests/test_decimal.py -v
```

también se genera el informe Markdown automáticamente.

El diagnóstico de movimientos monetarios, que es un script independiente y de solo lectura (no pytest), continúa generando su propio archivo:

`backend/tests/informe_diagnostico_movimientos_monetarios_cliente.txt`

**Para analizar una ejecución, comparte primero `resultado_ultima_ejecucion.md`; si hubo fallos, adjunta también el TXT completo.** Los informes generados no se incorporan automáticamente al historial de Git: quedan en la carpeta `resultados` para que puedas revisarlos y adjuntarlos cuando quieras.
