# Scripts de auditoría — Bloque 1

Este conjunto ejecuta las comprobaciones ENV-01 a ENV-09 del documento
`docs/pre-contabilidad/PRUEBAS_DE_FASE_1.md`.

## Ejecución

Desde la raíz del repositorio, en la rama `pre-contabilidad`:

```bash
python3 scripts/pre-contabilidad/ejecutar_bloque1.py
```

No es necesario instalar paquetes Python externos.

## Evidencias

Cada ejecución crea una carpeta independiente en:

```text
docs/pre-contabilidad/evidencias/bloque1/<run_id>/
```

Incluye:

- `INFORME.md`: informe legible con los nueve resultados.
- `resultados.json`: datos completos y estructurados.

## Alcance

El script recoge:

- Sistema operativo, arquitectura, shell y detección de Termux.
- Espacio libre del sistema de archivos del repositorio y memoria disponible.
- Disponibilidad y versión de Git, Python, Node, Bun y cliente PostgreSQL.
- Rama, HEAD y estado local de Git.
- Remotos con credenciales ocultas.
- Existencia de las ramas locales y remotas `dev` y `pre-contabilidad`.
- Relación de commits y diferencias entre ramas, si las referencias ya existen localmente.
- Diez commits recientes.
- Estructura de primer nivel y presencia de carpetas principales.

## Salvaguardas

- Solo lectura: no modifica archivos existentes ni código funcional.
- No ejecuta `fetch`, `pull`, `push`, `checkout` ni commits.
- No instala dependencias.
- No se conecta a PostgreSQL ni a ninguna base de datos.
- No ejecuta pytest, Alembic ni la aplicación.
- No recorre directorios internos para construir el árbol.
- Omite nombres de rutas que coincidan con RRHH, nómina, liquidaciones o personas
  al presentar el estado Git y las diferencias entre ramas.
- No muestra credenciales embebidas en URLs de remotos.

El estado Git se captura antes de crear la carpeta de evidencias para que el
propio informe no aparezca como cambio previo de la ejecución.

## Interpretación

El script no actualiza referencias remotas. Para comparar `dev` y
`pre-contabilidad`, ambas referencias deben existir ya como ramas locales o
como referencias remotas locales (`origin/dev`, `origin/pre-contabilidad`).
Si falta alguna, ENV-08 queda bloqueada y el informe lo explica.

La ejecución incorpora cinco autotests de las salvaguardas del propio script. La ejecución no cierra automáticamente el Bloque 1. Hay que revisar el informe,
confirmar que la rama sea `pre-contabilidad`, explicar los cambios locales y
verificar que la comparación de ramas se haya realizado.
