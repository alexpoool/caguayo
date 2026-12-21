#!/usr/bin/env python3
"""
Diagnóstico de solo lectura para preparar las pruebas de facturación documental.

No ejecuta migraciones, no crea tablas, no inserta/actualiza/elimina datos y no
invoca endpoints que modifiquen el sistema. Genera un informe sanitizado para
adjuntarlo a la conversación y poder analizar el estado real de Termux.
"""
from __future__ import annotations

import ast
import json
import os
import platform
import re
import socket
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
REPORT_DIR = Path(__file__).resolve().parent / "resultados"
KEY_TABLES = {
    "alembic_version",
    "certificacion",
    "etapas",
    "oferta",
    "oferta_version",
    "items_oferta",
    "items_oferta_version",
    "factura_servicio",
    "items_factura_servicio",
    "factura_cobro",
    "pago",
    "distribucion_pago",
    "devolucion_pago",
    "reversion_distribucion_pago",
    "auditoria_documental",
}
PROBE_PORTS = {
    "PostgreSQL": 5432,
    "Backend API": 8000,
    "Frontend": 5173,
    "Kafka": 9092,
    "LLM local": 8080,
}


def read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'").strip()
        if key and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            values[key] = value
    return values


def find_database_url() -> tuple[str | None, str]:
    for key in ("CAGUAYO_DIAGNOSTIC_DATABASE_URL", "DATABASE_URL"):
        if os.environ.get(key):
            return os.environ[key], f"variable de entorno {key}"
    for path in (BACKEND / ".env", ROOT / ".env"):
        values = read_env_file(path)
        for key in ("CAGUAYO_DIAGNOSTIC_DATABASE_URL", "DATABASE_URL"):
            if values.get(key):
                return values[key], str(path.relative_to(ROOT))
    return None, "no encontrada"


def safe_url_info(raw_url: str) -> dict[str, str]:
    parsed = urlparse(raw_url)
    database = unquote(parsed.path.lstrip("/").split("/", 1)[0])
    return {
        "driver": parsed.scheme.split("+", 1)[0] if parsed.scheme else "desconocido",
        "host": parsed.hostname or "(socket local/no especificado)",
        "port": str(parsed.port or 5432),
        "database": database or "(no especificada)",
        "username": unquote(parsed.username or "(no especificado)"),
        "url_sanitizada": (
            f"{parsed.scheme}://{parsed.username or ''}:***@"
            f"{parsed.hostname or ''}:{parsed.port or 5432}/{database}"
            if parsed.hostname else f"{parsed.scheme}://(socket local)/{database}"
        ),
    }


def code_revisions() -> tuple[dict[str, str | None], list[str]]:
    versions = BACKEND / "alembic" / "versions"
    graph: dict[str, str | None] = {}
    errors: list[str] = []
    if not versions.is_dir():
        return graph, ["No existe backend/alembic/versions."]
    for path in sorted(versions.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
            revision = down_revision = None
            for node in tree.body:
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    value = node.value
                    for target in targets:
                        if isinstance(target, ast.Name) and target.id in {"revision", "down_revision"}:
                            try:
                                parsed = ast.literal_eval(value)
                            except Exception:
                                continue
                            if target.id == "revision":
                                revision = parsed
                            else:
                                down_revision = parsed
            if isinstance(revision, str):
                graph[revision] = down_revision if isinstance(down_revision, str) else None
        except Exception as exc:
            errors.append(f"{path.name}: {type(exc).__name__}: {exc}")
    return graph, errors


def probe_services() -> list[str]:
    lines = []
    for name, port in PROBE_PORTS.items():
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.2):
                lines.append(f"{name}: ESCUCHANDO en 127.0.0.1:{port}")
        except OSError:
            lines.append(f"{name}: sin respuesta en 127.0.0.1:{port}")
    api_base = os.environ.get("CAGUAYO_DIAGNOSTIC_API_URL", "http://127.0.0.1:8000").rstrip("/")
    for endpoint in ("/health", "/"):
        try:
            request = urllib.request.Request(api_base + endpoint, method="GET")
            with urllib.request.urlopen(request, timeout=2.5) as response:
                lines.append(f"HTTP GET {endpoint}: {response.status}")
        except urllib.error.HTTPError as exc:
            lines.append(f"HTTP GET {endpoint}: HTTP {exc.code}")
        except Exception as exc:
            lines.append(f"HTTP GET {endpoint}: no disponible ({type(exc).__name__})")
    return lines


def database_diagnostics(raw_url: str) -> list[str]:
    lines: list[str] = []
    try:
        import psycopg2
        from psycopg2 import sql
    except Exception as exc:
        return [
            f"ERROR: no se pudo importar psycopg2 ({type(exc).__name__}: {exc}).",
            "Instala las dependencias del backend o ejecuta con su intérprete virtual.",
        ]

    parsed = urlparse(raw_url)
    query = parse_qs(parsed.query)
    kwargs = {
        "host": parsed.hostname,
        "port": parsed.port or 5432,
        "dbname": unquote(parsed.path.lstrip("/").split("/", 1)[0]),
        "user": unquote(parsed.username or ""),
        "password": unquote(parsed.password or ""),
        "connect_timeout": 5,
        "application_name": "caguayo_diagnostico_solo_lectura",
    }
    if query.get("sslmode"):
        kwargs["sslmode"] = query["sslmode"][0]
    try:
        conn = psycopg2.connect(**kwargs)
        conn.set_session(readonly=True, autocommit=True)
    except Exception as exc:
        return [
            f"CONEXIÓN PostgreSQL: ERROR ({type(exc).__name__}: {exc})",
            "No se ejecutó ninguna consulta si la conexión no llegó a establecerse.",
        ]

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT current_database(), current_user, version(),
                       current_schema(), inet_server_addr()::text,
                       inet_server_port()
            """)
            db, user, version, schema, server_addr, server_port = cur.fetchone()
            lines.extend([
                "CONEXIÓN PostgreSQL: CORRECTA",
                f"Base de datos: {db}",
                f"Usuario de conexión: {user}",
                f"Esquema actual: {schema}",
                f"Servidor visto por PostgreSQL: {server_addr or '(socket local)'}:{server_port or '(sin puerto)'}",
                f"Versión: {version.splitlines()[0]}",
            ])

            cur.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
            tables = [row[0] for row in cur.fetchall()]
            table_set = set(tables)
            lines.append(f"Tablas públicas encontradas: {len(tables)}")
            lines.append("Listado de tablas: " + (", ".join(tables) if tables else "(ninguna)"))
            lines.append("Tablas clave:")
            for table in sorted(KEY_TABLES):
                lines.append(f"  {'PRESENTE' if table in table_set else 'FALTA'}: {table}")

            columns_by_table = {}
            for table in sorted(KEY_TABLES & table_set):
                cur.execute("""
                    SELECT column_name, data_type, is_nullable
                    FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = %s
                    ORDER BY ordinal_position
                """, (table,))
                cols = cur.fetchall()
                columns_by_table[table] = {row[0] for row in cols}
                lines.append(f"Columnas {table}: " + ", ".join(
                    f"{name}:{dtype}{' NULL' if nullable == 'YES' else ''}"
                    for name, dtype, nullable in cols
                ))

            required_columns = {
                "etapas": {"trabajo_concluido"},
                "factura_servicio": {"id_oferta", "id_oferta_version", "id_prefactura_origen"},
                "items_oferta": {"id_tarea_etapa_origen"},
                "items_factura_servicio": {"id_tarea_etapa_origen"},
                "oferta_version": {"id_oferta", "numero_version"},
                "items_oferta_version": {"id_oferta_version"},
                "auditoria_documental": {"entidad_tipo", "entidad_id", "evento", "motivo"},
            }
            lines.append("Comprobación de columnas requeridas:")
            for table, required in required_columns.items():
                if table not in table_set:
                    lines.append(f"  NO VERIFICABLE: falta la tabla {table}")
                    continue
                missing = sorted(required - columns_by_table.get(table, set()))
                lines.append(
                    f"  {'OK' if not missing else 'FALTA'}: {table}"
                    + (f" — columnas ausentes: {', '.join(missing)}" if missing else "")
                )

            if "alembic_version" in table_set:
                cur.execute("SELECT version_num FROM alembic_version ORDER BY version_num")
                applied = [row[0] for row in cur.fetchall()]
                lines.append("Revisiones Alembic aplicadas: " + (", ".join(applied) if applied else "(tabla vacía)"))
                graph, parse_errors = code_revisions()
                heads = sorted(set(graph) - {
                    parent for parent in graph.values()
                    if isinstance(parent, str) and parent in graph
                })
                lines.append("Heads detectadas en el código local: " + (", ".join(heads) if heads else "(no calculadas)"))
                lines.append(f"Revisiones locales detectadas: {len(graph)}")
                unknown = sorted(set(applied) - set(graph))
                unapplied = sorted(set(graph) - set(applied))
                lines.append("Revisiones en BD no presentes en el código: " + (", ".join(unknown) if unknown else "ninguna"))
                lines.append(f"Revisiones del código aún no aplicadas: {len(unapplied)}")
                if unapplied:
                    lines.append("Primeras revisiones pendientes: " + ", ".join(unapplied[:30]))
                if heads and set(heads).issubset(set(applied)):
                    lines.append("ESTADO ALEMBIC: la BD contiene todas las heads locales.")
                else:
                    lines.append("ESTADO ALEMBIC: la BD no está en todas las heads locales o la tabla está incompleta.")
                if parse_errors:
                    lines.append("Avisos leyendo revisiones: " + " | ".join(parse_errors))
            else:
                lines.append("ALEMBIC: no existe la tabla alembic_version.")

            if "certificacion" not in table_set:
                lines.append("HALLAZGO: falta public.certificacion; la migración add_ajuste_fields falla al modificar esa tabla.")
            if "items_factura_servicio" not in table_set:
                lines.append("HALLAZGO: falta public.items_factura_servicio.")

            cur.execute("""
                SELECT tablename, indexname, indexdef
                FROM pg_indexes
                WHERE schemaname = 'public'
                  AND tablename IN ('factura_servicio', 'auditoria_documental',
                                    'oferta_version', 'items_oferta_version')
                ORDER BY tablename, indexname
            """)
            indexes = cur.fetchall()
            lines.append("Índices de tablas documentales:")
            lines.extend(f"  {table}.{name}: {definition}" for table, name, definition in indexes)
            index_names = {row[1] for row in indexes}
            for expected in ("uq_factura_servicio_oferta_emitida",):
                lines.append(f"  {'OK' if expected in index_names else 'FALTA'} índice requerido: {expected}")

            cur.execute("""
                SELECT c.relname AS table_name, t.tgname
                FROM pg_trigger t
                JOIN pg_class c ON c.oid = t.tgrelid
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND NOT t.tgisinternal
                ORDER BY c.relname, t.tgname
            """)
            triggers = cur.fetchall()
            trigger_names = {row[1] for row in triggers}
            lines.append("Triggers de usuario: " + (
                ", ".join(f"{table}.{trigger}" for table, trigger in triggers)
                if triggers else "(ninguno)"
            ))
            for expected in (
                "trg_oferta_version_append_only",
                "trg_items_oferta_version_append_only",
                "trg_auditoria_documental_append_only",
            ):
                lines.append(f"  {'OK' if expected in trigger_names else 'FALTA'} trigger requerido: {expected}")
    except Exception as exc:
        lines.append(f"ERROR consultando el catálogo PostgreSQL: {type(exc).__name__}: {exc}")
    finally:
        conn.close()
    return lines


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    report = REPORT_DIR / f"diagnostico_facturacion_documental_{stamp}.txt"
    lines = [
        "=" * 72,
        "DIAGNÓSTICO CAGUAYO — FACTURACIÓN DOCUMENTAL",
        f"Fecha: {datetime.now().astimezone().isoformat()}",
        f"Raíz del repositorio: {ROOT}",
        f"Sistema: {platform.platform()}",
        f"Python: {sys.version.split()[0]} ({sys.executable})",
        "MODO: SOLO LECTURA — no ejecuta migraciones ni modifica datos.",
        "=" * 72,
        "",
        "1. SERVICIOS LOCALES",
        *probe_services(),
        "",
        "2. CONFIGURACIÓN DE BASE DE DATOS",
    ]
    raw_url, source = find_database_url()
    lines.append(f"Origen de DATABASE_URL: {source}")
    if raw_url:
        info = safe_url_info(raw_url)
        lines.extend(f"{key}: {value}" for key, value in info.items())
        lines.extend(["", "3. ESTADO REAL DE POSTGRESQL Y ESQUEMA", *database_diagnostics(raw_url)])
    else:
        lines.extend([
            "DATABASE_URL no encontrada.",
            "Define CAGUAYO_DIAGNOSTIC_DATABASE_URL o DATABASE_URL, o revisa backend/.env / .env.",
            "No se intentó conectar a ninguna base de datos.",
        ])
    lines.extend([
        "",
        "4. MIGRACIONES DEL CÓDIGO LOCAL",
    ])
    graph, parse_errors = code_revisions()
    lines.append(f"Archivos de revisión reconocidos: {len(graph)}")
    heads = sorted(set(graph) - {
        parent for parent in graph.values()
        if isinstance(parent, str) and parent in graph
    })
    lines.append("Heads locales: " + (", ".join(heads) if heads else "(no calculadas)"))
    if parse_errors:
        lines.extend("Aviso: " + error for error in parse_errors)
    lines.extend([
        "",
        "5. INTERPRETACIÓN",
        "- Este informe no certifica que las migraciones puedan ejecutarse.",
        "- No ejecutar alembic upgrade, downgrade ni create_all como parte de este diagnóstico.",
        "- Adjunta este archivo completo para identificar la siguiente incompatibilidad.",
        "- Si hay credenciales en la URL, el informe solo guarda una versión enmascarada.",
        "=" * 72,
    ])
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nINFORME GUARDADO EN: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
