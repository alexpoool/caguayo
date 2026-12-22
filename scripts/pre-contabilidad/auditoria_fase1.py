#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auditoría segura Fase 1. No importa ni ejecuta la aplicación Caguayo."""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import getpass
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_BRANCH = "pre-contabilidad"
OUT = ROOT / "docs" / "pre-contabilidad" / "evidencias"
# Lista positiva de módulos a inspeccionar. No se recorren rutas excluidas.
ECONOMIC_NAMES = (
    "factura", "pago", "venta", "compra", "producto", "inventario",
    "movimiento", "cliente", "proveedor", "tesoreria", "tesorería",
    "caja", "banco", "moneda", "cuenta", "anexo", "reporte",
    "presupuesto", "gasto", "ingreso",
)
EXCLUDED = ("rrhh", "recursos_humanos", "nomina", "nómina", "payroll",
            "liquidacion", "liquidación", "persona_liquidacion",
            "empleado", "trabajador", "employee")
TEST_IDS = ([f"A-{i:02d}" for i in range(1, 3)]
            + [f"B-{i:02d}" for i in range(1, 12)]
            + [f"C-{i:02d}" for i in range(1, 8)] + ["D-01"])


def command(args, timeout=25):
    try:
        p = subprocess.run(args, cwd=ROOT, text=True, capture_output=True,
                           timeout=timeout, check=False)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except Exception as exc:
        return 127, "", f"{type(exc).__name__}: {exc}"


def redact(value):
    value = re.sub(r"(?i)(password|passwd|secret|token|api[_-]?key)(\s*[=:]\s*)\S+",
                   r"\1\2[REDACTADO]", value or "")
    return re.sub(r"(?i)(postgres(?:ql)?://)[^/@\s]+@", r"\1[REDACTADO]@", value)


def git(*args):
    code, out, err = command(["git", *args])
    if code:
        raise RuntimeError(err or f"git {' '.join(args)} falló")
    return out


def excluded_path(path):
    low = str(path).lower()
    return any(token in low for token in EXCLUDED)


def economic_sources():
    roots = [ROOT / "backend" / "src", ROOT / "backend" / "app"]
    found = []
    for base in roots:
        if not base.is_dir():
            continue
        for current, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if not excluded_path(Path(current) / d)]
            rel_dir = Path(current).relative_to(ROOT)
            if excluded_path(rel_dir):
                dirs[:] = []
                continue
            for name in files:
                p = Path(current) / name
                if p.suffix != ".py" or excluded_path(p.relative_to(ROOT)):
                    continue
                if name.startswith("test_") or not any(t in name.lower() for t in ECONOMIC_NAMES):
                    continue
                found.append(p)
    return sorted(set(found))


def record(rows, test_id, title, status, detail, evidence=""):
    rows.append({"id": test_id, "title": title, "status": status,
                 "detail": str(detail), "evidence": evidence})


def static_audit(rows, folder):
    sources = economic_sources()
    inventory, syntax_errors, imports, routes = [], [], [], []
    for path in sources:
        rel = str(path.relative_to(ROOT))
        raw = path.read_bytes()
        inventory.append({"path": rel, "bytes": len(raw),
                          "sha256": hashlib.sha256(raw).hexdigest()})
        try:
            text = raw.decode("utf-8")
            compile(text, rel, "exec")
            tree = ast.parse(text, filename=rel)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [x.name for x in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module]
                else:
                    names = []
                for name in names:
                    if any(x in name.lower() for x in EXCLUDED):
                        imports.append({"file": rel, "module": name})
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for dec in node.decorator_list:
                        if (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute)
                                and dec.func.attr.lower() in {"get", "post", "put", "patch", "delete"}):
                            routes.append({"file": rel, "function": node.name,
                                           "method": dec.func.attr.upper(), "line": node.lineno})
        except Exception as exc:
            syntax_errors.append({"file": rel, "error": f"{type(exc).__name__}: {exc}"})

    for name, data in (("inventario_fuentes.json", inventory),
                       ("errores_sintaxis.json", syntax_errors),
                       ("referencias_a_exclusiones.json", imports),
                       ("rutas_detectadas.json", routes)):
        (folder / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    record(rows, "ARC-ECON-01", "Inventario estático de fuentes económicas",
           "APROBADA" if sources else "BLOQUEADA",
           f"{len(sources)} archivos identificados mediante lista positiva; rutas excluidas omitidas.",
           "inventario_fuentes.json")
    record(rows, "BE-STATIC-01", "Sintaxis Python de fuentes económicas",
           "APROBADA" if sources and not syntax_errors else ("FALLIDA" if syntax_errors else "BLOQUEADA"),
           f"Archivos analizados: {len(sources)}; errores: {len(syntax_errors)}.",
           "errores_sintaxis.json")
    record(rows, "ARC-ECON-02", "Referencias explícitas a componentes excluidos",
           "REQUIERE ANÁLISIS" if imports else ("APROBADA" if sources else "BLOQUEADA"),
           f"Importaciones detectadas: {len(imports)}. No se siguieron ni ejecutaron.",
           "referencias_a_exclusiones.json")
    record(rows, "API-STATIC-01", "Inventario estático de rutas",
           "REQUIERE ANÁLISIS" if routes else "BLOQUEADA",
           f"Decoradores HTTP detectados: {len(routes)}. No prueba autenticación/autorización.",
           "rutas_detectadas.json")


def run_internal_tests(rows):
    test_dir = ROOT / "scripts" / "pre-contabilidad" / "tests"
    if not test_dir.is_dir():
        record(rows, "SELFTEST-01", "Pruebas unitarias del auditor", "BLOQUEADA",
               "No existe scripts/pre-contabilidad/tests.")
        return
    code, out, err = command([sys.executable, "-m", "unittest", "discover",
                              "-s", str(test_dir), "-p", "test_*.py", "-v"])
    record(rows, "SELFTEST-01", "Pruebas unitarias del auditor",
           "APROBADA" if code == 0 else "FALLIDA",
           redact((out + "\\n" + err)[-5000:]))
    (OUT / "ultima_ejecucion_selftest.txt").parent.mkdir(parents=True, exist_ok=True)
    (OUT / "ultima_ejecucion_selftest.txt").write_text(
        redact(out + "\\n" + err), encoding="utf-8")


def postgres_audit(rows, run_id):
    required = ("createdb", "dropdb", "psql")
    missing = [x for x in required if not shutil.which(x)]
    if missing:
        record(rows, "PG-SYN-01", "Pruebas PostgreSQL sintéticas", "BLOQUEADA",
               "No están disponibles: " + ", ".join(missing))
        return

    db = "cag_f1_" + re.sub(r"[^a-z0-9]", "", run_id.lower())[:20]
    os_user = getpass.getuser()
    code, out, err = command(["createdb", db])
    if code:
        record(rows, "PG-SYN-01", "Creación de base temporal", "BLOQUEADA",
               redact(err or out))
        return

    sql = """
    CREATE TABLE audit_invoice (
      id BIGINT PRIMARY KEY, total NUMERIC(15,2) NOT NULL CHECK (total >= 0),
      currency CHAR(3) NOT NULL
    );
    CREATE TABLE audit_payment (
      id BIGINT PRIMARY KEY,
      invoice_id BIGINT NOT NULL REFERENCES audit_invoice(id),
      reference TEXT NOT NULL UNIQUE,
      amount NUMERIC(15,2) NOT NULL CHECK (amount > 0),
      currency CHAR(3) NOT NULL
    );
    INSERT INTO audit_invoice VALUES (1, 1000.00, 'USD');
    INSERT INTO audit_payment VALUES (1, 1, 'SYNTH-001', 250.25, 'USD');
    """
    code, out, err = command(["psql", "-X", "-d", db, "-v", "ON_ERROR_STOP=1", "-q", "-c", sql])
    if code:
        record(rows, "PG-SYN-01", "Preparación del esquema sintético", "FALLIDA", redact(err or out))
    else:
        checks = [
            ("PG-SYN-02", "Precisión decimal", "SELECT amount::text FROM audit_payment WHERE id=1;", "250.25"),
            ("PG-SYN-03", "Clave foránea", "SELECT count(*) FROM information_schema.table_constraints WHERE table_name='audit_payment' AND constraint_type='FOREIGN KEY';", "1"),
            ("PG-SYN-04", "Restricción UNIQUE", "SELECT count(*) FROM information_schema.table_constraints WHERE table_name='audit_payment' AND constraint_type='UNIQUE';", "1"),
            ("PG-SYN-05", "Rollback transaccional", "BEGIN; INSERT INTO audit_payment VALUES (2,1,'SYNTH-RB',10,'USD'); ROLLBACK; SELECT count(*) FROM audit_payment WHERE id=2;", "0"),
            ("PG-SYN-06", "Restricción CHECK de importe", "INSERT INTO audit_payment VALUES (3,1,'SYNTH-CHECK',-1,'USD');", None),
        ]
        for tid, title, query, expected in checks:
            c, o, e = command(["psql", "-X", "-d", db, "-At", "-v", "ON_ERROR_STOP=1", "-c", query])
            if expected is None:
                ok = c != 0
                observed = "rechazado correctamente" if ok else "inserción negativa aceptada"
            else:
                observed_value = o.splitlines()[-1] if o else ""
                ok = c == 0 and observed_value == expected
                observed = observed_value or redact(e)
            record(rows, tid, title, "APROBADA" if ok else "FALLIDA",
                   f"Esperado={expected}; observado={observed}")

    # Eliminar únicamente si el nombre coincide y PostgreSQL confirma que el dueño es el usuario conectado.
    c, o, e = command(["psql", "-X", "-d", "postgres", "-At", "-c",
        f"SELECT datname FROM pg_database WHERE datname='{db}' AND datdba=(SELECT oid FROM pg_roles WHERE rolname=current_user);"])
    if c == 0 and o == db:
        dc, dout, derr = command(["dropdb", db])
        record(rows, "PG-SYN-CLEAN", "Eliminación de base temporal propia",
               "APROBADA" if dc == 0 else "REQUIERE ANÁLISIS",
               "Base verificada por nombre y propietario. " + redact(derr))
    else:
        record(rows, "PG-SYN-CLEAN", "Eliminación de base temporal propia",
               "REQUIERE ANÁLISIS",
               f"No se pudo verificar propietario; NO se eliminó. Nombre: {db}. {redact(e)}")


def main():
    parser = argparse.ArgumentParser(description="Auditoría segura de Fase 1 de Caguayo")
    parser.add_argument("--sin-postgres", action="store_true", help="omite pruebas sintéticas PostgreSQL")
    parser.add_argument("--permitir-arbol-sucio", action="store_true",
                        help="continúa con cambios locales; no los modifica")
    args = parser.parse_args()

    if not (ROOT / ".git").exists() and not (ROOT / ".git").is_file():
        print(f"No se detectó repositorio Git: {ROOT}", file=sys.stderr)
        return 2
    branch = git("branch", "--show-current")
    if branch != EXPECTED_BRANCH:
        print(f"ABORTADO: rama {branch!r}; se requiere {EXPECTED_BRANCH!r}.")
        return 3
    head = git("rev-parse", "HEAD")
    dirty = git("status", "--short")
    if dirty and not args.permitir_arbol_sucio:
        print("ABORTADO: hay cambios locales. Revísalos; no se modificó nada.")
        print(dirty)
        print("Para continuar conscientemente: añade --permitir-arbol-sucio")
        return 4

    now = dt.datetime.now().astimezone()
    run_id = now.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    folder = OUT / run_id
    folder.mkdir(parents=True, exist_ok=False)
    rows = []
    record(rows, "ENV-01", "Sistema y Python", "APROBADA",
           f"{platform.platform()}; Python {sys.version.split()[0]}; {platform.machine()}")
    record(rows, "ENV-02", "Herramientas instaladas", "APROBADA",
           "; ".join(f"{x}={'sí' if shutil.which(x) else 'no'}"
                     for x in ("git", "python3", "psql", "createdb", "dropdb", "pytest", "alembic")))
    record(rows, "ENV-03", "Rama y commit", "APROBADA", f"{branch}; {head}")
    run_internal_tests(rows)
    static_audit(rows, folder)
    if args.sin_postgres:
        record(rows, "PG-SYN-01", "Pruebas PostgreSQL sintéticas", "NO EJECUTADA", "Omitidas por --sin-postgres.")
    else:
        postgres_audit(rows, run_id)

    # Los IDs funcionales se conservan pendientes: no se carga la aplicación,
    # no se ejecutan migraciones y no se accede a datos del ERP.
    for tid in TEST_IDS:
        record(rows, tid, "Prueba dirigida de pagos, esquema o integración ERP",
               "NO EJECUTADA",
               "Requiere arnés aislado para el código real. No se sustituye por pruebas sintéticas del motor.")

    summary = {
        "run_id": run_id, "timestamp": now.isoformat(), "branch": branch, "head": head,
        "working_tree_dirty": bool(dirty), "python": sys.version,
        "platform": platform.platform(),
        "excluded_scope": ["RRHH", "nómina", "liquidaciones", "personas"],
        "global_pytest_executed": False, "alembic_executed": False,
        "application_imported": False, "database": "solo base PostgreSQL sintética temporal",
        "results": rows,
    }
    (folder / "resultados.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    lines = [
        f"# Auditoría Fase 1 — {run_id}", "",
        f"- Fecha: {now.isoformat()}", f"- Rama: `{branch}`", f"- Commit: `{head}`",
        f"- Árbol con cambios: {'sí' if dirty else 'no'}",
        "- RRHH, nómina, liquidaciones y personas: **fuera de alcance**.",
        "- Suite global pytest: **no ejecutada**; Alembic: **no ejecutado**; aplicación: **no importada**.", "",
        "## Resumen", "", "| Estado | Cantidad |", "|---|---:|"
    ]
    lines.extend(f"| {k} | {v} |" for k, v in sorted(counts.items()))
    lines += ["", "## Resultados", "", "| ID | Prueba | Estado | Detalle |", "|---|---|---|---|"]
    for row in rows:
        detail = row["detail"].replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {row['id']} | {row['title']} | {row['status']} | {detail} |")
    lines += ["", "## Interpretación", "",
        "Las pruebas PostgreSQL son pruebas sintéticas genéricas: no demuestran el comportamiento de los servicios Caguayo.",
        "Las pruebas A-01..D-01 permanecen NO EJECUTADAS. No declarar cerrada la Fase 1 a partir de este informe.",
        "No se ejecutaron pruebas globales, migraciones ni operaciones contra bases de negocio.",
        "No se modificó código funcional, configuración, pruebas existentes ni workflows; no se hizo commit/push/merge.", ""]
    (folder / "INFORME.md").write_text("\n".join(lines), encoding="utf-8")
    print("AUDITORÍA TERMINADA")
    print(f"Informe: {folder / 'INFORME.md'}")
    print(f"JSON: {folder / 'resultados.json'}")
    print("Resumen: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    print("ATENCIÓN: A-01..D-01 siguen NO EJECUTADAS; la Fase 1 no está cerrada.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
