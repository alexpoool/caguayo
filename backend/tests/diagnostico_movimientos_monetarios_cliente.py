#!/usr/bin/env python3
"""
Diagnóstico de solo lectura para el estado de cuenta monetario de clientes.

Ejecutar desde backend/:
    python tests/diagnostico_movimientos_monetarios_cliente.py

No crea tablas, no ejecuta migraciones y no escribe en la base de datos.
Genera un informe TXT junto al script y lo imprime por pantalla.
"""
from __future__ import annotations

import asyncio
import importlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

REPORT = Path(__file__).with_name("informe_diagnostico_movimientos_monetarios_cliente.txt")
TABLES = [
    "clientes", "cliente", "moneda", "usuarios", "usuario",
    "factura_servicio", "factura_cobro", "pago", "distribucion_pago",
    "devolucion_pago", "entrega_devolucion", "reversion_distribucion_pago",
    "funcionalidad", "grupo", "grupo_funcionalidad",
    "movimiento_monetario_cliente", "alembic_version",
]
EXPECTED_PERMISSIONS = [
    "clientes.movimientos.ver",
    "clientes.movimientos.crear",
    "clientes.movimientos.editar",
    "clientes.movimientos.confirmar",
    "clientes.movimientos.rechazar",
    "clientes.movimientos.anular",
    "clientes.movimientos.revertir",
    "clientes.movimientos.auditoria",
    "clientes.movimientos.exportar",
]


def section(title: str, lines: list[str]) -> None:
    lines.append("")
    lines.append("=" * 78)
    lines.append(title)
    lines.append("=" * 78)


def safe_db_target(database_url: str) -> str:
    parsed = urlsplit(database_url.replace("postgresql+asyncpg://", "postgresql://"))
    return f"motor={parsed.scheme or 'desconocido'}; host={parsed.hostname or 'local'}; puerto={parsed.port or 'predeterminado'}; base={parsed.path.lstrip('/') or 'no indicada'}"


async def run_database_checks(lines: list[str]) -> None:
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine
    from src.database.connection import DATABASE_URL

    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        connect_args={"server_settings": {"client_encoding": "utf8"}},
    )
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SET TRANSACTION READ ONLY"))
            version = (await conn.execute(text("SELECT version()"))).scalar_one()
            current_db = (await conn.execute(text("SELECT current_database()"))).scalar_one()
            current_user = (await conn.execute(text("SELECT current_user"))).scalar_one()
            section("CONEXIÓN", lines)
            lines.extend([
                f"Conexión: OK",
                f"Base conectada: {current_db}",
                f"Usuario de BD: {current_user}",
                f"Destino configurado: {safe_db_target(DATABASE_URL)}",
                f"Motor: {version.splitlines()[0]}",
            ])

            rows = (await conn.execute(text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = current_schema()
                  AND table_type = 'BASE TABLE'
                  AND table_name = ANY(:names)
                ORDER BY table_name
            """), {"names": TABLES})).scalars().all()
            existing = set(rows)

            section("TABLAS Y COLUMNAS RELEVANTES", lines)
            lines.append("Tablas encontradas: " + (", ".join(sorted(existing)) if existing else "ninguna"))
            for table in TABLES:
                if table not in existing:
                    lines.append(f"- {table}: NO EXISTE")
                    continue
                cols = (await conn.execute(text("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_schema = current_schema() AND table_name = :table
                    ORDER BY ordinal_position
                """), {"table": table})).all()
                lines.append(f"- {table}:")
                for col in cols:
                    default = f"; default={col.column_default}" if col.column_default else ""
                    lines.append(f"    {col.column_name}: {col.data_type}; nullable={col.is_nullable}{default}")

            section("CLAVES FORÁNEAS REALES", lines)
            fk_rows = (await conn.execute(text("""
                SELECT tc.table_name, kcu.column_name,
                       ccu.table_name AS foreign_table_name,
                       ccu.column_name AS foreign_column_name,
                       rc.delete_rule
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                  ON tc.constraint_name = kcu.constraint_name
                 AND tc.constraint_schema = kcu.constraint_schema
                JOIN information_schema.constraint_column_usage ccu
                  ON ccu.constraint_name = tc.constraint_name
                 AND ccu.constraint_schema = tc.constraint_schema
                JOIN information_schema.referential_constraints rc
                  ON rc.constraint_name = tc.constraint_name
                 AND rc.constraint_schema = tc.constraint_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND (tc.table_name = ANY(:names)
                       OR ccu.table_name = ANY(:names))
                ORDER BY tc.table_name, kcu.column_name
            """), {"names": TABLES})).all()
            for row in fk_rows:
                lines.append(f"- {row.table_name}.{row.column_name} -> {row.foreign_table_name}.{row.foreign_column_name}; ON DELETE {row.delete_rule}")
            if not fk_rows:
                lines.append("No se encontraron claves foráneas para las tablas consultadas.")

            section("ESTADO ALEMBIC", lines)
            if "alembic_version" in existing:
                revisions = (await conn.execute(text("SELECT version_num FROM alembic_version ORDER BY version_num"))).scalars().all()
                lines.append("Revisión(es) aplicada(s): " + (", ".join(revisions) if revisions else "tabla vacía"))
            else:
                lines.append("No existe alembic_version.")
            lines.append("No se ejecutó alembic upgrade ni se modificó el esquema.")

            section("PERMISOS DE MOVIMIENTOS", lines)
            if "funcionalidad" in existing:
                cols = {r[0] for r in (await conn.execute(text("""
                    SELECT column_name FROM information_schema.columns
                    WHERE table_schema = current_schema() AND table_name = 'funcionalidad'
                """))).all()}
                if "nombre" in cols:
                    found = (await conn.execute(text(
                        "SELECT nombre FROM funcionalidad WHERE nombre = ANY(:names) ORDER BY nombre"
                    ), {"names": EXPECTED_PERMISSIONS})).scalars().all()
                    missing = sorted(set(EXPECTED_PERMISSIONS) - set(found))
                    lines.append(f"Permisos presentes ({len(found)}/9): " + (", ".join(found) if found else "ninguno"))
                    lines.append("Permisos ausentes: " + (", ".join(missing) if missing else "ninguno"))
                    if "grupo_funcionalidad" in existing and "grupo" in existing:
                        assigned = (await conn.execute(text("""
                            SELECT g.nombre, f.nombre
                            FROM grupo_funcionalidad gf
                            JOIN grupo g ON g.id_grupo = gf.id_grupo
                            JOIN funcionalidad f ON f.id_funcionalidad = gf.id_funcionalidad
                            WHERE f.nombre = ANY(:names)
                            ORDER BY g.nombre, f.nombre
                        """), {"names": EXPECTED_PERMISSIONS})).all()
                        lines.append("Asignaciones a grupos:")
                        lines.extend([f"  {r[0]} -> {r[1]}" for r in assigned] or ["  No hay asignaciones registradas."])
                else:
                    lines.append("La tabla funcionalidad no tiene columna nombre.")
            else:
                lines.append("No existe la tabla funcionalidad.")

            section("CONTEOS NO SENSIBLES", lines)
            for table in ["movimiento_monetario_cliente", "pago", "factura_cobro", "distribucion_pago", "devolucion_pago", "entrega_devolucion"]:
                if table in existing:
                    count = (await conn.execute(text(f'SELECT COUNT(*) FROM "{table}"'))).scalar_one()
                    lines.append(f"{table}: {count} filas")
                else:
                    lines.append(f"{table}: tabla ausente")

            await conn.rollback()
    finally:
        await engine.dispose()


def run_code_checks(lines: list[str]) -> None:
    section("ENTORNO PYTHON", lines)
    lines.extend([
        f"Python: {sys.version.split()[0]}",
        f"Plataforma: {platform.platform()}",
        f"Directorio actual: {Path.cwd()}",
    ])
    for module_name in [
        "sqlalchemy", "sqlmodel", "alembic", "fastapi", "pytest", "asyncpg"
    ]:
        try:
            module = importlib.import_module(module_name)
            lines.append(f"{module_name}: {getattr(module, '__version__', 'instalado')}")
        except Exception as exc:
            lines.append(f"{module_name}: ERROR {type(exc).__name__}: {exc}")

    section("IMPORTACIÓN DEL MODELO Y CATÁLOGO", lines)
    try:
        from src.models.movimiento_monetario_cliente import MovimientoMonetarioCliente
        lines.append(f"Modelo: OK; tabla={MovimientoMonetarioCliente.__tablename__}")
        lines.append("Columnas del modelo: " + ", ".join(MovimientoMonetarioCliente.__table__.columns.keys()))
        for fk in sorted(
            f"{fk.parent.name}->{fk.target_fullname}"
            for fk in MovimientoMonetarioCliente.__table__.foreign_keys
        ):
            lines.append(f"FK modelo: {fk}")
    except Exception as exc:
        lines.append(f"Importación del modelo: ERROR {type(exc).__name__}: {exc}")

    try:
        from src.core.funcionalidades import FUNCIONALIDADES_CATALOGO
        present = sorted(set(EXPECTED_PERMISSIONS) & set(FUNCIONALIDADES_CATALOGO))
        missing = sorted(set(EXPECTED_PERMISSIONS) - set(FUNCIONALIDADES_CATALOGO))
        lines.append(f"Permisos en catálogo: {len(present)}/9")
        lines.append("Presentes: " + (", ".join(present) if present else "ninguno"))
        lines.append("Ausentes: " + (", ".join(missing) if missing else "ninguno"))
    except Exception as exc:
        lines.append(f"Importación de catálogo: ERROR {type(exc).__name__}: {exc}")

    section("RUTAS HTTP RELACIONADAS", lines)
    try:
        import main
        found = []
        for route in getattr(main.app, "routes", []):
            path = getattr(route, "path", "")
            methods = ",".join(sorted(getattr(route, "methods", []) or []))
            if any(term in path.lower() for term in ["cliente", "pago", "factura", "movimiento"]):
                found.append(f"{methods} {path}")
        lines.extend(found or ["No se detectaron rutas relacionadas."])
    except Exception as exc:
        lines.append(f"No se pudo importar main/listar rutas: {type(exc).__name__}: {exc}")


async def main_async() -> int:
    lines = [
        "DIAGNÓSTICO ESTADO DE CUENTA MONETARIO DE CLIENTES",
        f"Generado: {datetime.now(timezone.utc).isoformat()}",
        "MODO: SOLO LECTURA. No inserta, actualiza, elimina ni migra datos.",
    ]
    run_code_checks(lines)

    if not os.getenv("DATABASE_URL"):
        section("CONEXIÓN", lines)
        lines.append("ERROR: falta DATABASE_URL. Carga el mismo .env que utiliza el backend.")
        return write_report(lines, 2)

    try:
        await run_database_checks(lines)
    except Exception as exc:
        section("ERROR DE BASE DE DATOS", lines)
        lines.append(f"{type(exc).__name__}: {exc}")
        lines.append("Verifica que el backend y PostgreSQL estén activos y que DATABASE_URL/AUTH_DATABASE sean los del entorno correcto.")
        return write_report(lines, 2)

    section("RESULTADO", lines)
    lines.append("Diagnóstico completado. Comparte el informe TXT generado; no contiene contraseñas ni la URL completa de conexión.")
    return write_report(lines, 0)


def write_report(lines: list[str], exit_code: int) -> int:
    report = "\n".join(lines) + "\n"
    REPORT.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nINFORME GUARDADO EN: {REPORT}")
    return exit_code


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(main_async()))
    except KeyboardInterrupt:
        print("Diagnóstico interrumpido por el usuario.", file=sys.stderr)
        raise SystemExit(130)
