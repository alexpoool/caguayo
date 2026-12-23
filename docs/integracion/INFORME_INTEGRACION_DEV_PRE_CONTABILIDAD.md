# Informe de integración `dev` + `pre-contabilidad`

Fecha: 2026-12-22
Rama de trabajo: `integracion/pre-contabilidad-desde-dev`
Commit de merge: `77b76dfa` (`Merge pre-contabilidad into integracion/pre-contabilidad-desde-dev`)

## 1. Objetivo y alcance

Integrar completamente `dev` y `pre-contabilidad` en una rama de integración,
conservando ambos historiales y todo el trabajo funcional de las dos ramas,
reconciliando el grafo Alembic, separando la inicialización de catálogos de la
ejecución real de migraciones y validando el resultado sobre PostgreSQL aislado.

No se modificaron `dev`, `pre-contabilidad` ni
`origin/backup/pre-contabilidad-20261222`. No se usó `push --force`,
`reset --hard`, `git clean`, ni se reescribieron commits históricos.

## 2. Referencias y estado inicial

| Referencia | SHA | Observación |
|---|---|---|
| `origin/dev` | `c72bc958cad7b64a05c1c116957ec722daa0c578` | Base de integración |
| `origin/pre-contabilidad` | `58790a7bbd5ca32956f39b70f825ac085830097c` | Fuente de integración |
| `origin/backup/pre-contabilidad-20261222` | `58790a7bbd5ca32956f39b70f825ac085830097c` | Respaldo remoto intacto |
| Base común | `506588b5280a22387aceefe850118d80f64fcf30` | Ancestro común del historial |
| `dev` local | `1ac5505b3db620e5751c66ce6d96178b8ca412cb` | Sin commits propios; no tocada |
| `pre-contabilidad` local | `b5f0e7f16aa564463d68c0d619353ddce7a8bf9b` | 1 commit local no publicado; preservada sin mezclar |

Divergencia respecto a la base común: 488 commits exclusivos de
`pre-contabilidad` y 23 commits exclusivos de `dev`.

## 3. Estrategia de integración y merge

Se partió de `origin/dev` y se ejecutó
`git merge --no-ff --no-commit origin/pre-contabilidad` sobre la rama
`integracion/pre-contabilidad-desde-dev`. El merge terminó sin conflictos y se
registró como `77b76dfa`. Ambos linajes quedan conservados en el grafo.

`backend/src/models/__init__.py` se auto-mergeó conservando `Stock` y los
modelos nuevos incorporados por `pre-contabilidad`.

## 4. Reconciliación del grafo Alembic

Auditoría inicial del grafo: sin IDs duplicados, referencias faltantes ni
ciclos. Se conservaron las revisiones históricas de ambas ramas y se añadió una
revisión de unión explícita:

- `reconciliar_heads_dev_pre_2026`
  - `down_revision = ("estado_cuenta_movimientos_cliente_v1", "inventario_stock_origen_fase1")`
  - `upgrade()` y `downgrade()` no-op aditivos.
  - ID de 29 caracteres (< 32) para compatibilidad con `alembic_version.version_num`.

El grafo final tiene una sola cabeza:

```text
reconciliar_heads_dev_pre_2026 (head)
```

## 5. Migraciones nuevas de compatibilidad para base vacía

Se añadieron dos revisiones aditivas para tablas que el historial legado asumía
existentes y que ninguna migración creaba desde cero:

- `legacy_base_tables_int_20261222` (`down_revision = "71dfb26e6097"`):
  crea `tipo_movimiento`, `especialidades_artisticas`, `ventas`,
  `detalle_ventas`, `cuenta`, `movimiento` y `productos_en_liquidacion` solo si
  faltan.
- `certificacion_table_int_20261222` (`down_revision = "add_servicios_tables"`):
  crea `certificacion` solo si falta, después de `etapas`.

Ambas revisiones son no destructivas en `downgrade()`: no eliminan tablas que
puedan contener datos históricos en instalaciones existentes.

## 6. Correcciones de compatibilidad en migraciones históricas

Sin cambiar IDs ni `down_revision`, se hicieron idempotentes o condicionales
las revisiones que fallaban sobre una base vacía o con modelos actuales:

- `883157d23e47_sync_db_to_models.py`: añade columnas/FKs faltantes de
  `clientes`, `factura_servicio`, `liquidacion`, `pago_factura_servicio`,
  `persona_etapa`, `etapas`, `tareas_etapa` y `items_factura_servicio` antes de
  sincronizar; protege drops de columnas/FKs inexistentes.
- `add_estado_evaluacion.py`: repone `evaluaciones.estado` si falta.
- `add_nit_column_to_dependencia.py`: hace idempotente `dependencia.nit`.
- `migrate_codes_to_new_format.py`: agrega `solicitud_servicio.codigo_proyecto`
  si falta.
- `renumerar_codigos_etl.py`: detecta `solicitud_servicio` o
  `proyectos_servicio` según la base.
- `facturacion_servicios_documental_v1.py`: amplía
  `alembic_version.version_num` a `VARCHAR(255)` antes de registrar IDs largos.
- `add_servicios_tables.py` y `seed_servicios_tables.py`: reenlazados a las
  revisiones de tablas legadas; se conservaron sus finales de línea CRLF.
- `seed_generic_data.py`: convertido en revisión no-op documentada; los
  catálogos se movieron a `backend/src/database/catalog_seed.py`.

Las inserciones mínimas de catálogo/registro que forman parte de la evolución
histórica de cada funcionalidad (por ejemplo permisos de `funcionalidad`,
`tipo_proveedor` histórico o `CUP` en `moneda_cup`) se conservan para no
reescribir la historia ni romper datos existentes. La siembra de catálogos
genéricos base ya no forma parte de Alembic.

## 7. Separación entre migraciones e inicialización

`backend/alembic/env.py` fue rediseñado:

- Se eliminaron `_is_fresh_db`, `create_all_and_seed`, `_seed_generic_data`,
  `_stamp_to_head` y `CAGUAYO_FORCE_ALEMBIC_MIGRATIONS`.
- `alembic upgrade head` ejecuta siempre `context.run_migrations()` sobre la
  cadena real, desde la raíz hasta la cabeza final.
- `_validar_estado_base()` rechaza esquemas legacy de mensajería y bases con
  tablas pero sin `alembic_version`, o con `alembic_version` vacía. Nunca se
  marca una base preexistente con `stamp` automático.

Inicialización explícita y separada:

- `backend/src/database/catalog_seed.py`: catálogos genéricos idempotentes
  (monedas, tipos, estados, movimientos, entidades, proveedores, categorías,
  provincias, municipios, grupos, funcionalidades y asociaciones).
- `backend/scripts/init_catalogs.py`: CLI
  `python -m scripts.init_catalogs <db>` o `DATABASE_URL`; acepta URL explícita,
  valida nombre de BD, exige esquema migrado y es idempotente.
- `scripts/init_office.py` permanece como paso posterior para datos de oficina.

Se actualizaron los flujos que antes copiaban esquema o hacían `stamp`:

- `backend/scripts/crear_bd.py`: crea BD vacía, ejecuta `alembic upgrade head`,
  `init_catalogs`, replicación desde central si existe e `init_office`.
- `DatabaseService.crear_base_datos`: mismo flujo real; se eliminaron `pg_dump`,
  `psql` de copia y `alembic stamp head`.
- `backend/scripts/migrate_all_dbs.py`: rechaza bases con tablas sin
  `alembic_version` y ejecuta `upgrade head` en las demás.
- `backend/scripts/stamp_all_databases.py`: pasa a ser diagnóstico; no modifica
  bases (`already_stamped`, `manual_required`, `empty_not_stamped`).
- `deploy/scripts/bootstrap-databases.sh`, `scripts/maintenance.py` y los
  workflows `facturacion-documental-postgres.yml` y
  `pre-contabilidad-diagnostico.yml`: flujo `upgrade head` +
  `init_catalogs` + `init_office` cuando corresponde.

## 8. Validación en PostgreSQL aislado

Entorno de prueba: clúster temporal en
`/data/data/com.termux/files/usr/tmp/opencode/pg_integracion`, puerto `55439`,
usuario `postgres`, base desechable `caguayo_final`. No se tocaron bases reales.

Comandos principales ejecutados desde `backend/`:

```bash
DATABASE_URL='postgresql+asyncpg://postgres@127.0.0.1:55439/caguayo_final' \
AUTH_DATABASE=caguayo_final SECRET_KEY=test-secret KAFKA_ENABLED=false \
ADMIN_DB_HOST=127.0.0.1 ADMIN_DB_PORT=55439 ADMIN_DB_USER=postgres \
ADMIN_DB_PASSWORD='' .venv/bin/python -m alembic upgrade head

.venv/bin/python -m scripts.init_catalogs caguayo_final   # dos veces
.venv/bin/python -m scripts.init_office caguayo_final     # dos veces
```

Resultados reales:

- `alembic upgrade head`: código 0, cadena completa desde base vacía hasta
  `reconciliar_heads_dev_pre_2026`; `alembic_version` contiene esa única
  revisión.
- Antes de `init_catalogs`, la cadena dejó solo los registros históricos
  mínimos (`funcionalidad=56`, `grupo=1`, `moneda=1`, `provincia=0`).
- `init_catalogs` (1.ª y 2.ª ejecución): `moneda=3`, `provincia=16`,
  `municipio=171`, `grupo=2`, `funcionalidad=79`, sin duplicados entre
  ejecuciones.
- `init_office` (1.ª ejecución): insertó `dependencia`, `usuarios`, `clientes`,
  `convenio` y `anexo`. Segunda ejecución: no insertó datos.
- Esquema final: 132 tablas, 337 índices, 1362 constraints y 6 triggers en
  `public`.
- Prueba de rechazo de base preexistente sin `alembic_version`: cubierta por
  `tests/test_alembic_cadena_vacia.py`; la base conserva su tabla legacy y no
  se crea `alembic_version`.

No se ejecutó `alembic downgrade base` sobre toda la cadena porque revisiones
históricas contienen operaciones destructivas; el downgrade de las revisiones
nuevas de integración es no-op no destructivo.

## 9. Pruebas backend ejecutadas

Suite dirigida final sobre PostgreSQL temporal:

```bash
.venv/bin/python -m pytest -q \
  tests/test_alembic_cadena_vacia.py \
  tests/test_migration_heads.py \
  tests/test_mensajeria_migration_graph.py \
  tests/test_facturacion_documental_models.py \
  tests/test_facturacion_documental_postgres.py \
  tests/test_movimientos_monetarios_cliente.py \
  tests/test_funcionalidades_catalogo.py \
  tests/test_migracion_identidad.py \
  tests/test_pago_unificado_dto.py \
  tests/test_dto_model_contract.py
```

Resultado: **67 passed**, código 0.

Pruebas de scripts de mantenimiento y desarrollo:

```bash
.venv/bin/python -m pytest -q ../scripts/test_maintenance.py ../scripts/test_dev.py
```

Resultado: **8 passed, 4 subtests passed**, código 0.

Compilación sintáctica:

```bash
.venv/bin/python -m compileall -q src scripts alembic
```

Resultado: código 0.

Limitaciones honestas:

- `ruff` no está instalado en el entorno virtual (`No module named ruff`), por
  lo que no se ejecutó lint.
- No se ejecutó la suite backend completa. En una ejecución exploratoria previa
  aparecieron fallos ajenos a esta integración: comparación de fechas
  naive/aware en `test_saldos_service.py` y pruebas de API que intentaron
  conectar al puerto local `5432` por la configuración de `.env` del entorno.
  No se modificó código funcional para ocultar esos fallos.

## 10. Pruebas frontend ejecutadas

```bash
cd frontend
pnpm typecheck
pnpm test
pnpm build
```

Resultados:

- `pnpm typecheck`: correcto.
- `pnpm test`: **36 archivos, 159 tests pasados**.
- `pnpm build`: correcto; 2342 módulos transformados y 98 rutas en
  `dist/preloads.json`.

Se corrigió en `frontend/src/features/proyectos/application/casos-uso.test.ts`
la expectativa de `getDisponibleLiquidar` para reflejar el tercer argumento
opcional (`idMoneda`) ya incorporado por `pre-contabilidad`.

## 11. Riesgos y limitaciones

- Las revisiones históricas de Alembic todavía insertan filas mínimas de
  catálogos o datos de demostración condicionales. Quedan documentadas como
  evolución histórica; la inicialización base explícita está en
  `init_catalogs` y es idempotente.
- Una base preexistente con tablas y sin `alembic_version` debe conciliarse
  manualmente; el flujo falla de forma explícita y no hace `stamp`.
- El despliegue sobre una instalación con datos reales debe respaldarse antes
  de aplicar la cadena.
- Las pruebas de integración que requieren configuración local de PostgreSQL
  fuera del entorno temporal no se consideraron aprobadas si no se ejecutaron.

## 12. Documentación actualizada

- `README.md`: checklist de cliente nuevo, inicialización manual, tenant nuevo,
  flujo de catálogos/oficina y migración de bases existentes.
- `deploy/README.md`: paso de despliegue con `alembic upgrade head`,
  `init_catalogs` e `init_office`.
- `backend/doc/Backend.md` y `backend/AGENTS.md`: comandos operativos
  actualizados.
- `docs/tesis/VALIDACION_FASE_1.md`: eliminada la referencia obsoleta a
  `create_all + stamp` en `env.py`.

## 13. Commits de la integración

| Commit | Tipo | Descripción |
|---|---|---|
| `77b76dfa` | merge | Merge de `origin/pre-contabilidad` en la rama de integración |
| `485557e5` | migraciones | Reconciliación de cadena, tablas legadas y compatibilidad |
| `49cdb42c` | inicialización | Separación de catálogos, validación de estado de BD y scripts |
| `d08b9e05` | backend | Creación de tenants con migraciones reales y catálogos explícitos |
| `b9554cf6` | frontend | Actualización del contrato de prueba de `getDisponibleLiquidar` |
| `55ded552` | pruebas | Test de cadena Alembic desde base vacía y rechazo legacy |
| `edf97245` | documentación | Actualización de documentación operativa |

## 14. Estado de ramas y publicación

- `integracion/pre-contabilidad-desde-dev`: contiene el merge y los commits
  anteriores; se publica únicamente esta rama tras validar.
- `origin/dev`, `origin/pre-contabilidad` y
  `origin/backup/pre-contabilidad-20261222`: sin cambios.
- `dev` local y `pre-contabilidad` local: sin cambios; el commit local
  `b5f0e7f1` permanece intacto.
- No se abre ni fusiona Pull Request en este paso; la integración final queda
  pendiente de revisión y aprobación del responsable autorizado.

## 15. Tabla de trazabilidad

| Requisito | Cambio realizado | Archivos principales | Verificación | Commit |
|---|---|---|---|---|
| Conservar ambos historiales | Merge `--no-ff` sin conflictos | Árbol completo | `git log`, merge exitoso | `77b76dfa` |
| No tocar ramas originales | Trabajo solo en rama de integración | — | SHAs de refs verificados | — |
| Una sola cabeza Alembic | Revisión merge final | `reconciliar_heads_dev_pre_2026.py` | `alembic heads`; tests de heads | `485557e5` |
| Base vacía sin tablas legadas faltantes | Migraciones aditivas de tablas legadas | `legacy_base_tables_int_20261222.py`, `certificacion_table_int_20261222.py` | Cadena completa PostgreSQL código 0 | `485557e5` |
| Compatibilidad de revisiones históricas | Guardas idempotentes y condicionales | Migraciones modificadas de `backend/alembic/versions/` | Cadena completa PostgreSQL; tests | `485557e5` |
| Migraciones reales, sin `create_all`/`stamp` | Rediseño de `env.py` | `backend/alembic/env.py` | `test_alembic_cadena_vacia.py` | `49cdb42c` |
| Rechazo de BD preexistente sin versión | `_validar_estado_base()` | `backend/alembic/env.py` | Test de base legacy sin `alembic_version` | `49cdb42c`, `55ded552` |
| Catálogos separados de Alembic | `catalog_seed.py`, `init_catalogs.py`, `seed_generic_data` no-op | `backend/src/database/catalog_seed.py`, `backend/scripts/init_catalogs.py` | `init_catalogs` dos veces sin duplicados | `49cdb42c` |
| Creación de tenants sin copiar esquema | `crear_bd` y `DatabaseService` con `upgrade head` | `backend/scripts/crear_bd.py`, `backend/src/services/database_service.py` | Revisión de diff; flujo validado en scripts | `d08b9e05` |
| Diagnóstico sin `stamp` automático | `migrate_all_dbs`, `stamp_all_databases` | Scripts de mantenimiento | Pruebas de mantenimiento | `49cdb42c` |
| Workflows y bootstrap actualizados | `upgrade head` + `init_catalogs` | Workflows, `bootstrap-databases.sh`, `maintenance.py` | Revisión de diff | `49cdb42c` |
| Contrato frontend coherente | Ajuste de expectativa de test | `casos-uso.test.ts` | `pnpm typecheck`, `pnpm test`, `pnpm build` | `b9554cf6` |
| Pruebas de integración Alembic | Pruebas de cadena vacía, catálogos y rechazo legacy | `backend/tests/test_alembic_cadena_vacia.py` | 67 passed en suite dirigida | `55ded552` |
| Documentación actualizada | Flujo real de migraciones/catálogos | `README.md`, `deploy/README.md`, `backend/doc/Backend.md`, `backend/AGENTS.md`, `docs/tesis/VALIDACION_FASE_1.md` | Revisión del diff | `edf97245` |
| Informe final y trazabilidad | Este documento | `docs/integracion/INFORME_INTEGRACION_DEV_PRE_CONTABILIDAD.md` | Verificado antes de publicar | commit del informe |
