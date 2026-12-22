#!/usr/bin/env bash
# Ejecuta exclusivamente las pruebas dedicadas de idempotencia y archiva el resultado.
set -uo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_DIR="$ROOT/tests a realizar"
BACKEND="$ROOT/backend"
TEST_FILE="$BACKEND/tests/test_pagos_idempotencia.py"
REPORT_DIR="$TEST_DIR/resultados"
STAMP="$(date '+%Y%m%d_%H%M%S')"
REPORT="$REPORT_DIR/idempotencia_$STAMP.log"

mkdir -p "$REPORT_DIR"

{
  echo "============================================================"
  echo "EVALUACIÓN DE IDEMPOTENCIA DE PAGOS"
  echo "Fecha: $(date '+%Y-%m-%d %H:%M:%S %z')"
  echo "Repositorio: $ROOT"
  echo "Módulo: $TEST_FILE"
  echo "============================================================"
  echo
} | tee "$REPORT"

blocked() {
  local status="$1"
  shift
  {
    echo "ESTADO: $status"
    printf '%s\n' "$@"
    echo "No se ejecutó ninguna prueba."
    echo "Informe: $REPORT"
  } | tee -a "$REPORT"
  exit 3
}

if [[ ! -f "$TEST_FILE" ]]; then
  {
    echo "ESTADO: NO EJECUTADO"
    echo "Motivo: todavía no existe backend/tests/test_pagos_idempotencia.py."
    echo "Los escenarios están documentados en tests a realizar/README.md."
    echo "No se ejecutó ninguna prueba ni se modificó ninguna base de datos."
    echo "Informe: $REPORT"
  } | tee -a "$REPORT"
  exit 2
fi

if [[ -z "${CAGUAYO_TEST_DATABASE_URL:-}" ]]; then
  blocked "BLOQUEADO POR SEGURIDAD" \
    "Define CAGUAYO_TEST_DATABASE_URL con una base PostgreSQL local y desechable."
fi

if [[ ! -x "$BACKEND/.venv/bin/python" ]]; then
  {
    echo "ESTADO: ERROR — no existe backend/.venv/bin/python"
    echo "Informe: $REPORT"
  } | tee -a "$REPORT"
  exit 4
fi

# Validación estricta: no aceptar URLs remotas ni confiar en que la palabra
# 'test' aparezca en cualquier parte de una URL arbitraria.
if ! "$BACKEND/.venv/bin/python" - "$CAGUAYO_TEST_DATABASE_URL" <<'PY'
import re
import sys
from urllib.parse import urlparse

url = urlparse(sys.argv[1])
host = (url.hostname or "").lower()
database = url.path.lstrip("/").split("/", 1)[0]
valid_scheme = url.scheme in {
    "postgres", "postgresql", "postgresql+asyncpg", "postgresql+psycopg"
}
valid_host = host in {"localhost", "127.0.0.1", "::1"}
valid_database = bool(re.search(r"(^|[_-])(test|testing)([_-]|$)", database, re.I))
if not (valid_scheme and valid_host and valid_database):
    print(
        "URL rechazada: se exige PostgreSQL local (localhost/127.0.0.1/::1) "
        "y nombre de BD que identifique explícitamente test/testing.",
        file=sys.stderr,
    )
    raise SystemExit(1)
PY
then
  blocked "BLOQUEADO POR SEGURIDAD" \
    "La URL debe apuntar a PostgreSQL local y a una BD cuyo nombre identifique test/testing."
fi

cd "$BACKEND"
# El mismo destino aislado se usa para la BD de aplicación y la de autenticación.
export DATABASE_URL="$CAGUAYO_TEST_DATABASE_URL"
export AUTH_DATABASE="$("$BACKEND/.venv/bin/python" -c 'from urllib.parse import urlparse; import os; print(urlparse(os.environ["DATABASE_URL"]).path.lstrip("/").split("/")[0])')"

set +e
.venv/bin/python -m pytest "$TEST_FILE" -v --tb=short 2>&1 | tee -a "$REPORT"
RESULT=${PIPESTATUS[0]}
set -e

# Pytest devuelve 0 incluso si todos los casos fueron omitidos. No permitir
# que una ejecución sin pruebas reales se interprete como aprobada.
set +e
SUMMARY="$("$BACKEND/.venv/bin/python" - "$REPORT" <<'PY'
import re
import sys
from pathlib import Path

content = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
lines = [line.strip() for line in content.splitlines() if re.search(
    r"\b(passed|failed|error|errors|skipped|xfailed|xpassed)\b", line
)]
summary = lines[-1] if lines else ""
counts = {name: 0 for name in ("passed", "failed", "error", "errors", "skipped", "xfailed", "xpassed")}
for name in counts:
    match = re.search(rf"(\d+)\s+{name}\b", summary)
    if match:
        counts[name] = int(match.group(1))
executed = counts["passed"] + counts["failed"] + counts["error"] + counts["errors"] + counts["xfailed"] + counts["xpassed"]
print("RESUMEN_PYTEST=" + summary)
print("CASOS_EJECUTADOS=" + str(executed))
print("CASOS_OMITIDOS=" + str(counts["skipped"]))
print("CASOS_FALLIDOS=" + str(counts["failed"] + counts["error"] + counts["errors"]))
print("CASOS_XPASSED=" + str(counts["xpassed"]))
if executed == 0:
    raise SystemExit(10)
if counts["failed"] or counts["error"] or counts["errors"] or counts["xpassed"]:
    raise SystemExit(11)
PY
)"
PARSE_RESULT=$?
set -e

{
  echo
  echo "$SUMMARY"
  if [[ "$RESULT" -ne 0 ]]; then
    echo "ESTADO: PRUEBAS FALLIDAS O EJECUCIÓN INTERRUMPIDA (código $RESULT)"
    FINAL=1
  elif [[ "$PARSE_RESULT" -eq 10 ]]; then
    echo "ESTADO: NO APROBADO — pytest no ejecutó ningún caso (todos omitidos o sin pruebas)."
    FINAL=5
  elif [[ "$PARSE_RESULT" -ne 0 ]]; then
    echo "ESTADO: NO APROBADO — existen fallos, errores o xpassed inesperados."
    FINAL=1
  else
    echo "ESTADO: PRUEBAS EJECUTADAS SIN FALLOS."
    FINAL=0
  fi
  echo "Código pytest: $RESULT"
  echo "Informe: $REPORT"
} | tee -a "$REPORT"

exit "$FINAL"
