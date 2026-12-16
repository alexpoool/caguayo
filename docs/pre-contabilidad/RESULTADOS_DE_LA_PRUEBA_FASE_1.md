# Resultados de la prueba — Fase 1

- **Proyecto:** ERP Caguayo / ITEMLI
- **Rama:** `pre-contabilidad`
- **Commit probado:** `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`
- **Fecha de ejecución:** 2026-12-16T12:08:09-05:00
- **Bloque ejecutado:** Bloque 1 — Entorno, repositorio y línea base
- **Estado del bloque:** Aprobado
- **Alcance:** solo Bloque 1, conforme a la entrega solicitada en la sección 11 de `PRUEBAS_DE_FASE_1.md`. Los bloques 2 a 8 quedan pendientes.

## 1. Ficha de ejecución

```text
BLOQUE: 1 — Entorno, repositorio y línea base
FECHA: 2026-12-16T12:08:09-05:00
RAMA: pre-contabilidad
COMMIT: 9fdd46f21a4a2b8d3b68998bcb06f8a84066a665
PRUEBAS EJECUTADAS: ENV-01 a ENV-09
RESULTADO: Aprobado
ERRORES O ADVERTENCIAS: sin errores. Se observa que no existe la rama local master; se usó la referencia remota origin/master. La rama local dev está desactualizada respecto a origin/dev.
PRUEBAS OMITIDAS Y MOTIVO: bloques 2 a 8, pendientes según la sección 11 del protocolo.
EVIDENCIA ADJUNTA: salidas de comandos incluidas en este documento, censuradas y sin secretos.
```

## 2. Actualización previa de la rama

Se ejecutó `git pull --ff-only origin pre-contabilidad` desde `pre-contabilidad`.

- Rango actualizado: `3b1201d7..9fdd46f2`
- Entregado: `PRUEBAS_DE_FASE_1.md` y enlace en `docs/pre-contabilidad/README.md`
- Resultado: fast-forward sin conflictos.

## 3. Resultados por prueba

| ID | Prueba | Estado | Resultado observado |
|---|---|---|---|
| ENV-01 | Sistema y arquitectura | Aprobada | Android 12, dispositivo DE2118, arquitectura `arm64-v8a`, kernel Linux `5.4.254-qgki-gea8c3f3383bc`, shell Fish. |
| ENV-02 | Recursos | Aprobada | Sistema de archivos de datos con 51G totales, 39G usados y 11G disponibles (79%). Memoria: 3.4Gi totales, ~0.9Gi disponibles; swap: 3.5Gi totales. Repositorio: ~419M. |
| ENV-03 | Herramientas | Aprobada | Git 2.54.0, Python 3.13.13, pip 26.1.2, Node v24.17.0, npm 11.17.0, psql 18.2, PostgreSQL 18.2. Ausentes: Bun, Java, Gradle, Docker y Podman. `ruff` disponible; `pytest` no disponible como comando global. |
| ENV-04 | Estado Git | Aprobada | Rama actual `pre-contabilidad`, árbol limpio, sin archivos modificados ni no rastreados, sincronizada con `origin/pre-contabilidad`. |
| ENV-05 | Remotos | Aprobada | Remoto `origin`: `https://github.com/alexpoool/caguayo.git` (fetch y push). Sin credenciales embebidas. |
| ENV-06 | Ramas | Aprobada | Existen `pre-contabilidad`, `dev` local, `origin/pre-contabilidad`, `origin/dev` y `origin/master`. No existe rama local `master`. |
| ENV-07 | Historial | Aprobada | HEAD en `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`; últimos commits revisados y registrados. |
| ENV-08 | Diferencias | Aprobada | `pre-contabilidad` respecto a `dev` local: 8 commits adelante, 0 atrás. Respecto a `origin/dev`: 8 adelante, 27 atrás. Respecto a `origin/master`: 772 adelante, 1 atrás. |
| ENV-09 | Árbol | Aprobada | Presentes `backend`, `frontend`, `mobile`, `docs`, `.github/workflows`, `etl`, `scripts`, `deploy` y `AGENTS.md`. |

## 4. Evidencia de entorno (ENV-01 a ENV-03)

```text
2026-12-16T12:08:09-05:00
Linux localhost 5.4.254-qgki-gea8c3f3383bc #1 SMP PREEMPT Tue Oct 14 23:27:55 CST 2025 aarch64 Android
SHELL=/data/data/com.termux/files/usr/bin/fish
PWD=/data/data/com.termux/files/home/caguayo
Modelo: DE2118
Android: 12
ABI: arm64-v8a
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/block/dm-45  51G   39G   11G  79% /data/data/com.google.android.gms
MemTotal:        3568988 kB
MemAvailable:     984068 kB
SwapTotal:       3670008 kB
du -sh .: 419M
```

```text
git: /data/data/com.termux/files/usr/bin/git (git version 2.54.0)
python: /data/data/com.termux/files/usr/bin/python (Python 3.13.13)
pip: 26.1.2
node: /data/data/com.termux/files/usr/bin/node (v24.17.0)
npm: /data/data/com.termux/files/usr/bin/npm (11.17.0)
psql: /data/data/com.termux/files/usr/bin/psql (PostgreSQL 18.2)
postgres: /data/data/com.termux/files/usr/bin/postgres (PostgreSQL 18.2)
ruff: /data/data/com.termux/files/usr/bin/ruff
Ausentes: bun, java, gradle, docker, podman, pytest (comando global)
```

## 5. Evidencia de repositorio (ENV-04 a ENV-08)

```text
## pre-contabilidad...origin/pre-contabilidad
On branch pre-contabilidad
Your branch is up to date with 'origin/pre-contabilidad'.
nothing to commit, working tree clean
```

```text
origin	https://github.com/alexpoool/caguayo.git (fetch)
origin	https://github.com/alexpoool/caguayo.git (push)
```

```text
9fdd46f21a4a2b8d3b68998bcb06f8a84066a665 (pre-contabilidad, origin/pre-contabilidad, HEAD)
1ac5505b3db620e5751c66ce6d96178b8ca412cb (dev local)
9d704d62f529a1e8b85b018106971ba0eee45bee (origin/dev)
928287ee36883f103cf514c535bd396917bac391 (origin/master)
```

Últimos commits:

```text
9fdd46f2 docs(pre-contabilidad): enlazar pruebas de fase 1
bacb3ab9 docs(pre-contabilidad): agregar protocolo de pruebas de fase 1
3b1201d7 Restaurar supervisor y watchdog en el launcher de Termux
a18af9e9 Corregir arranque Termux con PostgreSQL automático y head Alembic dinámico
3fb63495 docs: registrar resultado inicial de GitHub Actions
0a11bb8b docs: registrar hallazgos iniciales de pre-contabilidad
d7b39753 ci: añadir diagnóstico integral pre-contabilidad
ed5eab22 docs: documentar plan maestro de preparación contable
1ac5505b Merge pull request #165 from alexpoool/fix/rrhh-capacitacion-modal-formularios
cee79763 Completar documentación de modales de capacitación
```

Relaciones entre ramas:

```text
dev...pre-contabilidad (local):        0 adelante, 8 atrás desde pre-contabilidad
origin/dev...origin/pre-contabilidad: 27 adelante, 8 atrás desde pre-contabilidad
origin/master...origin/pre-contabilidad: 1 adelante, 772 atrás desde pre-contabilidad
```

La rama local `dev` no se modificó durante esta ejecución. Se hizo `git fetch` de `origin` para comparar referencias remotas actualizadas.

Diferencias de `pre-contabilidad` respecto a `dev` local (resumen de archivos):

```text
 .github/workflows/pre-contabilidad-diagnostico.yml | 172 ++++++
 README.md                                          |   2 +-
 docs/REGISTRO_DE_TRABAJO_Y_ESTADO.md               |  33 ++
 docs/pre-contabilidad/DIAGNOSTICO_INICIAL.md       | 214 +++++++
 .../PLAN_MAESTRO_PRECONTABILIDAD.md                | 449 ++++++++++++++
 docs/pre-contabilidad/PRUEBAS_DE_FASE_1.md         | 644 +++++++++++++++++++++
 docs/pre-contabilidad/README.md                    |  20 +
 scripts/dev-termux.sh                              | 497 +++++++++++++++-
 scripts/dev.py                                     |  30 +-
 scripts/maintenance.py                             |   4 +-
 10 files changed, 2036 insertions(+), 29 deletions(-)
```

## 6. Evidencia de estructura (ENV-09)

Entradas de primer nivel:

```text
.agents
.dev
.env
.env.example
.git
.github
.gitignore
AGENTS.md
README.md
backend
deploy
docs
etl
frontend
mobile
pyproject.toml
scripts
uv.lock
```

Componentes verificados:

```text
backend: presente
frontend: presente
mobile: presente
docs: presente
.github/workflows: presente
etl: presente
scripts: presente
deploy: presente
```

Workflows presentes en `.github/workflows`:

```text
alembic-heads.yml
android-build.yml
frontend-build.yml
frontend-check.yml
pre-contabilidad-diagnostico.yml
react-build.yml
rrhh-acreditaciones-tests.yml
rrhh-capacitacion-e2e.yml
rrhh-capacitacion-tests.yml
rrhh-competencias-fase3.yml
rrhh-empleados-contratos-tests.yml
```

## 7. Observaciones e incidencias

- No se produjeron errores durante el Bloque 1.
- No existe rama local `master`; las comparaciones contra `master` se realizaron con `origin/master`.
- La rama local `dev` está 27 commits por detrás de `origin/dev`; no se actualizó porque la tarea solicitó actualizar únicamente `pre-contabilidad`.
- No hay Bun, Java, Gradle, Docker ni Podman instalados. Esto condicionará los bloques de Android, frontend y ejecución en contenedores si se requieren esas herramientas.
- `pytest` no está disponible como comando global; será necesario verificar el entorno virtual o el gestor previsto antes de ejecutar pruebas (TST-02/TST-03).

## 8. Pruebas omitidas y motivo

| Bloque | Estado | Motivo |
|---|---|---|
| 2. Arquitectura | Pendiente | La sección 11 solicita completar únicamente el Bloque 1 y revisar resultados antes de avanzar. |
| 3. Backend | Pendiente | Depende del Bloque 2 y requiere definir entorno de prueba aislado. |
| 4. Base de datos y migraciones | Pendiente | Requiere base PostgreSQL temporal desechable y revisión previa del procedimiento. |
| 5. Seguridad | Pendiente | Requiere entorno aislado con datos sintéticos y autorización del responsable. |
| 6. Pruebas y CI/CD | Pendiente | Requiere completar TST-02 y TST-03 antes de ejecutar pytest. |
| 7. Integridad económica | Pendiente | Depende de bloques previos y de datos sintéticos en base desechable. |
| 8. Integración y recuperación | Pendiente | Depende de bloques previos y de entorno temporal para restauración. |

## 9. Conclusión del bloque

El Bloque 1 se considera **aprobado**: se identificaron sin ambigüedad el repositorio, la rama `pre-contabilidad`, el commit exacto `9fdd46f21a4a2b8d3b68998bcb06f8a84066a665`, el estado limpio del árbol y las limitaciones del entorno Termux. No se modificó código, configuración, datos ni esquema; este documento es el único cambio de la ejecución.
