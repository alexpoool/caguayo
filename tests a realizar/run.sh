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

if [[ ! -f "$TEST_FILE" ]]; then
  {
    echo "ESTADO: NO EJECUTADO"
    echo "Motivo: todavía no existe backend/tests/test_pagos_idempotencia.py."
    echo "Los escenarios están documentados en tests a realizar/README.md."
    echo "No se ejecutó ninguna prueba ni se modificó ninguna base de datos."
  } | tee -a "$REPORT"
  echo
  echo "Informe guardado en: $REPORT"
  exit 2
fi

if [[ -z "${CAGUAYO_TEST_DATABASE_URL:-}" ]]; then
  {
    echo "ESTADO: BLOQUEADO POR SEGURIDAD"
    echo "Define CAGUAYO_TEST_DATABASE_URL con una base de datos desechable."
    echo "El runner no utilizará automáticamente DATABASE_URL del entorno."
    echo "No se ejecutó ninguna prueba."
  } | tee -a "$REPORT"
  echo
  echo "Informe guardado en: $REPORT"
  exit 3
fi

case "$CAGUAYO_TEST_DATABASE_URL" in
  *localhost*|*127.0.0.1*|*test*|*testing*|*pytest*) ;;
  *)
    {
      echo "ESTADO: BLOQUEADO POR SEGURIDAD"
      echo "La URL no parece identificar una base de datos local/de pruebas."
      echo "Usa un nombre de base de datos explícitamente dedicado a pruebas."
      echo "No se ejecutó ninguna prueba."
    } | tee -a "$REPORT"
    exit 3
    ;;
esac

if [[ ! -x "$BACKEND/.venv/bin/python" ]]; then
  echo "ESTADO: ERROR — no existe backend/.venv/bin/python" | tee -a "$REPORT"
  exit 4
fi

cd "$BACKEND"
# Sobrescribe explícitamente la configuración cargada desde backend/.env.
# Los tests y las sesiones de autenticación apuntan a la misma BD aislada.
export DATABASE_URL="$CAGUAYO_TEST_DATABASE_URL"
export AUTH_DATABASE="$(python -c 'from urllib.parse import urlparse; import os; print(urlparse(os.environ["DATABASE_URL"]).path.lstrip("/"))')"
set +e
.venv/bin/python -m pytest "$TEST_FILE" -v --tb=short 2>&1 | tee -a "$REPORT"
RESULT=${PIPESTATUS[0]}
set -e

{
  echo
  if [[ "$RESULT" -eq 0 ]]; then
    echo "ESTADO: EJECUCIÓN FINALIZADA SIN FALLOS DE PYTEST"
  else
    echo "ESTADO: PRUEBAS FALLIDAS O EJECUCIÓN INTERRUMPIDA (código $RESULT)"
  fi
  echo "Código de salida: $RESULT"
  echo "Informe: $REPORT"
} | tee -a "$REPORT"

exit "$RESULT"
