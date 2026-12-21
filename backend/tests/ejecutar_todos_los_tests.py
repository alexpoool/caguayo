#!/usr/bin/env python3
"""
Ejecuta toda la suite pytest de backend/tests y guarda un informe completo.

Ejecutar desde backend/:
    python tests/ejecutar_todos_los_tests.py

IMPORTANTE:
La suite existente usa DATABASE_URL real en varios fixtures. Algunas pruebas
de integración pueden crear/modificar datos. El lanzador exige confirmación
interactiva antes de ejecutar cualquier test.
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

BACKEND_DIR = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
REPORT_DIR = TESTS_DIR / "resultados"
REPORT_FILE = REPORT_DIR / "resultado_ultima_ejecucion.txt"


def load_environment() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(BACKEND_DIR / ".env")
        load_dotenv()
    except ImportError:
        pass


def database_description() -> str:
    raw = os.getenv("DATABASE_URL", "")
    if not raw:
        return "DATABASE_URL no está definida en el entorno (pytest puede fallar al cargar conftest.py)."
    try:
        parsed = urlsplit(raw.replace("postgresql+asyncpg://", "postgresql://"))
        return (
            f"Base destino: {parsed.path.lstrip('/') or 'desconocida'} | "
            f"Servidor: {parsed.hostname or 'local'} | "
            f"Puerto: {parsed.port or 'predeterminado'}"
        )
    except Exception:
        return "DATABASE_URL está definida, pero no se pudo interpretar el destino."


def main() -> int:
    os.chdir(BACKEND_DIR)
    load_environment()

    print("=" * 72)
    print("EJECUCIÓN COMPLETA DE TESTS - CAGUAYO BACKEND")
    print("=" * 72)
    print(f"Directorio: {BACKEND_DIR}")
    print(f"Carpeta de tests: {TESTS_DIR}")
    print(database_description())
    print()
    print("ATENCIÓN: los tests existentes pueden escribir en la base configurada.")
    print("No continúes si DATABASE_URL apunta a una base con datos que deban conservarse.")
    print("Usa una base de pruebas/descartable y con el esquema que esperan los tests.")
    print()

    if not sys.stdin.isatty():
        print("ERROR: se necesita una terminal interactiva para confirmar.")
        return 2

    confirmation = input("Para ejecutar TODOS los tests, escribe EJECUTAR: ").strip()
    if confirmation != "EJECUTAR":
        print("Ejecución cancelada. No se lanzó pytest.")
        return 1

    try:
        import pytest  # noqa: F401
    except Exception:
        print("ERROR: pytest no está instalado en este entorno de Python.")
        print("Instálalo en el entorno del backend y vuelve a ejecutar este script.")
        return 2

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now().astimezone()

    # -q evita imprimir el nombre y resultado individual de cada prueba aprobada.
    # pytest conserva los errores/fallos y sus tracebacks para poder diagnosticarlos.
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "--tb=short",
        "-r",
        "fE",
        str(TESTS_DIR),
    ]
    print()
    print("Comando:", " ".join(command))
    print("Iniciando ejecución...")
    print("Las pruebas aprobadas no mostrarán detalle; se conservarán los fallos.\n")

    with REPORT_FILE.open("w", encoding="utf-8") as report:
        report.write(f"Inicio: {started.isoformat()}\n")
        report.write(f"Directorio: {BACKEND_DIR}\n")
        report.write(f"{database_description()}\n")
        report.write("Comando: " + " ".join(command) + "\n")
        report.write(
            "Formato: salida silenciosa para pruebas aprobadas; "
            "fallos y errores con traceback corto.\n\n"
        )
        process = subprocess.Popen(
            command,
            cwd=BACKEND_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="")
            report.write(line)
            report.flush()
        exit_code = process.wait()
        ended = datetime.now().astimezone()
        report.write("\n")
        report.write(f"Fin: {ended.isoformat()}\n")
        report.write(f"Duración: {ended - started}\n")
        report.write(f"Código de salida: {exit_code}\n")

    print()
    print("=" * 72)
    print("RESULTADO:", "CORRECTO" if exit_code == 0 else "HUBO FALLOS")
    print(f"Informe: {REPORT_FILE}")
    print("=" * 72)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
