# Auditoría automatizada de Fase 1 — Caguayo

## Ejecución

Desde la raíz del repositorio, en la rama `pre-contabilidad`:

```bash
python3 scripts/pre-contabilidad/ejecutar_fase1.py
```

Si existen cambios locales que ya revisaste y deseas permitir la ejecución:

```bash
python3 scripts/pre-contabilidad/ejecutar_fase1.py --permitir-arbol-sucio
```

Para omitir PostgreSQL:

```bash
python3 scripts/pre-contabilidad/ejecutar_fase1.py --sin-postgres
```

No requiere paquetes Python externos. Para la parte PostgreSQL necesita los
clientes `psql`, `createdb` y `dropdb`, además de permiso para crear bases.

## Archivos

- `ejecutar_fase1.py`: punto de entrada.
- `auditoria_fase1.py`: orquestador, inspección estática, pruebas PostgreSQL
  sintéticas y generación del informe.

## Seguridad y alcance

- Exige la rama `pre-contabilidad`.
- Se detiene si Git detecta cambios locales, salvo que se indique
  `--permitir-arbol-sucio`.
- No lee archivos `.env`, no usa `DATABASE_URL` y no conecta con bases de
  datos de la aplicación.
- No importa `backend.main`, no ejecuta la aplicación ni sigue importaciones.
- No ejecuta la suite global de pytest, Alembic, migraciones ni workflows.
- No inspecciona ni ejecuta componentes de RRHH, nómina, liquidaciones o personas.
- Inspecciona sintaxis únicamente en archivos Python seleccionados por nombre
  de módulos económicos y omite rutas excluidas.
- La prueba PostgreSQL crea una base sintética `cag_f1_*`, verifica que su
  propietario coincide con el usuario PostgreSQL conectado y solo entonces
  intenta eliminarla. Si no puede verificarlo, no la elimina.
- No modifica código funcional, configuración, migraciones ni pruebas existentes.

## Interpretación

Las pruebas PostgreSQL verifican características genéricas del motor
(NUMERIC, FK, UNIQUE, CHECK y rollback). **No prueban los servicios reales de
Caguayo.** Las pruebas dirigidas A-01..D-01 quedan registradas como
`NO EJECUTADA` hasta construir un arnés que pueda probar el código económico
real sin cargar componentes excluidos. La Fase 1 no debe declararse cerrada
solo con este informe.

Cada ejecución genera una carpeta independiente en
`docs/pre-contabilidad/evidencias/` con `INFORME.md`, `resultados.json`
y evidencias auxiliares. No se hace commit, push ni merge desde el runner.
