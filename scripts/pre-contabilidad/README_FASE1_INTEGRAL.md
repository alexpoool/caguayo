# Auditoría integral de la Fase 1 — Termux

## Objetivo

Ejecutar en una sola pasada la recolección de evidencias de los ocho bloques de Fase 1 desde la rama pre-contabilidad. Genera un informe Markdown y un JSON estructurado.

## Requisitos

- Termux en Android.
- Python 3 y Git.
- Repositorio Caguayo descargado localmente.
- Rama pre-contabilidad activa.

No requiere paquetes Python externos.

## Ejecución desde Fish

Desde la carpeta del repositorio:

    cd ~/caguayo

Comprueba la rama:

    git branch --show-current

Si no estás en pre-contabilidad, cambia manualmente:

    git switch pre-contabilidad

Si tienes cambios locales, no hagas pull hasta revisarlos. Si el árbol está preparado y quieres actualizar:

    git pull --ff-only origin pre-contabilidad

Ejecuta los ocho bloques:

    python scripts/pre-contabilidad/ejecutar_fase1_integral.py

Si tu instalación usa python3:

    python3 scripts/pre-contabilidad/ejecutar_fase1_integral.py

## Resultados

Cada ejecución crea una carpeta nueva en:

    docs/pre-contabilidad/evidencias/fase1_integral/<run_id>/

Incluye:

- INFORME.md: resumen de los ocho bloques y estado de cada prueba.
- resultados.json: inventarios y evidencias estructuradas.

No sobrescribe ejecuciones anteriores.

## Qué hace

- Comprueba rama, SHA, estado Git, sistema, recursos y herramientas.
- Inventaría arquitectura, capas, puntos de entrada, dependencias y configuración.
- Analiza sintaxis Python sin importar la aplicación.
- Detecta rutas API, indicadores de transacciones y validaciones.
- Inspecciona estáticamente modelos y revisiones Alembic.
- Busca candidatos de secretos sin mostrar sus valores.
- Inventaría pruebas y workflows sin ejecutarlos.
- Recopila indicadores de integridad económica e integración.
- Genera resultados para los ocho bloques en una sola ejecución.

## Qué NO hace

Por seguridad no:

- Compara con otras ramas ni consulta sus referencias.
- Hace fetch, pull, push, checkout ni commits.
- Lee archivos .env reales.
- Conecta con PostgreSQL ni con otra base de datos.
- Ejecuta pytest, Alembic, npm, Gradle o GitHub Actions.
- Arranca la aplicación.
- Ejecuta migraciones, ETL, cargas o scripts destructivos.
- Inspecciona ni ejecuta componentes de RRHH, nómina, liquidaciones o personas.
- Sigue imports hacia módulos excluidos.

Las pruebas que requieren API, base de datos desechable, concurrencia, autenticación, restauración o CI se marcan como bloqueadas, parciales o no ejecutadas. No se consideran aprobadas.

## Importante

El script produce una auditoría estática integral, no certifica el funcionamiento completo del ERP y no declara cerrada la Fase 1.

No ejecutes scripts de migración/ETL destructivos. En particular, no ejecutes scripts que reinicien o eliminen el esquema de una base configurada.
