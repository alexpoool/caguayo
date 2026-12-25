#!/usr/bin/env python3
"""Ejecuta la suite contable implementada y conserva evidencias de cada corrida.

Desde backend/:
    uv run python tests/ejecutar_validacion_contable.py
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
TESTS = BACKEND / "tests"
RESULTADOS = TESTS / "resultados" / "validacion_contable"
# Se incluyen únicamente pruebas del alcance contable/documental y de clientes.
# Se excluyen expresamente RRHH, nómina, liquidaciones y pruebas generales que
# mutan módulos ajenos al alcance.
TESTS_INCLUIDOS = [
    # Pagos: integración PostgreSQL y reglas unitarias.
    TESTS / "test_pago_ciclo_postgres.py",
    TESTS / "test_pago_reglas_negocio.py",
    TESTS / "test_pago_unificado_dto.py",
    # Facturación, ofertas y prefacturas existentes.
    TESTS / "test_factura_creacion_regresion.py",
    TESTS / "test_prefacturas_factura.py",
    TESTS / "test_ofertas_tienda.py",
    # Versionado documental, esquema y restricciones PostgreSQL.
    TESTS / "test_facturacion_documental_models.py",
    TESTS / "test_facturacion_documental_postgres.py",
    TESTS / "test_diagnostico_facturacion_postgres.py",
    TESTS / "contabilidad/test_versionado_documental_postgres.py",
    # Movimientos monetarios de clientes.
    TESTS / "test_movimientos_monetarios_cliente.py",
    TESTS / "contabilidad/test_movimiento_monetario_cliente_postgres.py",
    # Autenticación, permisos y superficie HTTP del circuito de pagos.
    TESTS / "contabilidad/test_contabilidad_api_security.py",
]


def cargar_entorno() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(BACKEND / ".env")
        load_dotenv()
    except ImportError:
        pass


def validar_base_de_pruebas() -> str:
    from sqlalchemy.engine import make_url

    raw = os.environ.get("DATABASE_URL")
    if not raw:
        raise RuntimeError("DATABASE_URL no está configurada.")
    url = make_url(raw)
    if url.get_backend_name() != "postgresql":
        raise RuntimeError("La suite de integración requiere PostgreSQL.")
    if url.database != "caguayo_documental_test":
        raise RuntimeError(
            "Por seguridad, esta suite solo puede ejecutarse contra "
            "la base desechable caguayo_documental_test."
        )
    return (
        f"PostgreSQL | host={url.host or 'local'} | "
        f"puerto={url.port or 5432} | base={url.database}"
    )


def main() -> int:
    os.chdir(BACKEND)
    cargar_entorno()
    try:
        destino = validar_base_de_pruebas()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    ausentes = [str(path.relative_to(BACKEND)) for path in TESTS_INCLUIDOS if not path.is_file()]
    if ausentes:
        print("No se encontraron los siguientes módulos de pruebas:", *ausentes, sep="\n", file=sys.stderr)
        return 2

    RESULTADOS.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    log_path = RESULTADOS / f"validacion_contable_{marca}.log"
    junit_path = RESULTADOS / f"validacion_contable_{marca}.xml"
    latest_log = RESULTADOS / "resultado_ultima_ejecucion.txt"
    latest_junit = RESULTADOS / "resultado_ultima_ejecucion.xml"

    comando = [
        sys.executable, "-m", "pytest", "-v", "-rs",
        "--junitxml", str(junit_path),
        *[str(path) for path in TESTS_INCLUIDOS],
    ]
    entorno_tests = os.environ.copy()
    entorno_tests["CAGUAYO_TEST_DB_NAME"] = "caguayo_documental_test"
    entorno_tests["AUTH_DATABASE"] = "caguayo_documental_test"
    cabecera = [
        "VALIDACIÓN CONTABLE - CAGUAYO",
        f"Fecha: {datetime.now().astimezone().isoformat()}",
        f"Directorio backend: {BACKEND}",
        f"Base de datos: {destino}",
        "Alcance: pagos, reglas DTO, facturación/ofertas/prefacturas, versionado documental y movimientos monetarios.",
        "Comando: " + " ".join(comando),
        "=" * 78,
        "",
    ]

    print("\n".join(cabecera), flush=True)
    with log_path.open("w", encoding="utf-8") as registro:
        registro.write("\n".join(cabecera))
        proceso = subprocess.Popen(
            comando,
            cwd=BACKEND,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=entorno_tests,
        )
        assert proceso.stdout is not None
        for linea in proceso.stdout:
            print(linea, end="", flush=True)
            registro.write(linea)
            registro.flush()
        codigo = proceso.wait()
        registro.write(f"\nCódigo de salida: {codigo}\n")

    latest_log.write_text(log_path.read_text(encoding="utf-8"), encoding="utf-8")
    if junit_path.exists():
        latest_junit.write_bytes(junit_path.read_bytes())

    print("\n" + "=" * 78)
    print("RESULTADO:", "APROBADO" if codigo == 0 else "CON FALLOS")
    print(f"Registro detallado: {log_path.relative_to(BACKEND)}")
    print(f"JUnit XML:          {junit_path.relative_to(BACKEND)}")
    print(f"Último resultado:   {latest_log.relative_to(BACKEND)}")
    print(f"Último JUnit:       {latest_junit.relative_to(BACKEND)}")
    return codigo


if __name__ == "__main__":
    raise SystemExit(main())
