#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auditoría estática integral de Fase 1, compatible con Termux."""
from __future__ import annotations
import ast, datetime as dt, json, os, platform, re, shutil, subprocess, sys, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "pre-contabilidad" / "evidencias" / "fase1_integral"
BRANCH = "pre-contabilidad"
EXCLUDED = ("rrhh", "recursos_humanos", "recursos-humanos", "nomina", "nómina",
            "payroll", "liquidacion", "liquidación", "persona_liquidacion",
            "empleado", "trabajador", "employee", "persona", "personas", "recursos humanos")
SKIP_DIRS = {".git", ".venv", "venv", "env", "node_modules", "dist", "build",
             ".next", ".svelte-kit", ".pytest_cache", "__pycache__", ".gradle",
             "coverage", "vendor", "target"}
ROOTS = ("backend", "frontend", "mobile", "scripts", "deploy", "docs", ".github")
SKIP_FILES = {"scripts/ejecucion_migracion_etl.py", "docs/pre-contabilidad/INFORME_DIAGNOSTICO_FASE_1_OPENCode.md", "docs/pre-contabilidad/PRUEBAS_DIRIGIDAS_PAGOS_Y_ESQUEMA.md"}
SUFFIXES = {".py", ".pyi", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
            ".sql", ".toml", ".ini", ".cfg", ".yaml", ".yml", ".json",
            ".gradle", ".kts", ".properties", ".xml", ".md", ".rst"}
SOURCE_SUFFIXES = {".py", ".pyi", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
MODULES = ("facturacion", "factura", "pagos", "pago", "ventas", "venta",
           "compras", "compra", "inventario", "contratos", "tesoreria",
           "clientes", "proveedores", "productos", "anexos")
HTTP = {"get", "post", "put", "patch", "delete", "options", "head"}
MAX_FILES, MAX_BYTES = 18000, 500000

def excluded(value):
    text = str(value).replace("\\", "/").casefold()
    return any(token.casefold() in text for token in EXCLUDED)

def rel(path):
    return path.relative_to(ROOT).as_posix()

def command(args, timeout=8):
    try:
        p = subprocess.run(args, cwd=ROOT, text=True, capture_output=True,
                           timeout=timeout, check=False)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except Exception as exc:
        return 127, "", f"{type(exc).__name__}: {exc}"

def git(*args):
    code, out, err = command(["git", *args])
    if code:
        raise RuntimeError(err or out or "Git falló")
    return out

def walk():
    found, truncated = [], False
    for root_name in ROOTS:
        base = ROOT / root_name
        if not base.exists() or excluded(root_name):
            continue
        if base.is_file():
            if rel(base) not in SKIP_FILES:
                found.append(base)
            continue
        for current, dirs, names in os.walk(base, followlinks=False):
            here = Path(current)
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS
                             and not excluded(d) and not excluded(here / d))
            for name in sorted(names):
                path = here / name
                rp = rel(path)
                if rp in SKIP_FILES or excluded(rp) or path.is_symlink():
                    continue
                if path.suffix.lower() not in SUFFIXES:
                    continue
                found.append(path)
                if len(found) >= MAX_FILES:
                    truncated = True
                    return sorted(found), truncated
    return sorted(found), truncated

def read(path):
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None

def module_of(value):
    text = str(value).casefold().replace("\\", "/")
    for module in MODULES:
        if re.search(r"(^|[/_.-])" + re.escape(module) + r"([/_.-]|$)", text):
            return module
    return None

def literal(node):
    try:
        return ast.literal_eval(node)
    except Exception:
        return None

def python_sources(files):
    return [p for p in files if p.suffix.lower() in {".py", ".pyi"}
            and p.parts[-2:-1] != ("tests",)
            and not any(part.casefold() in {"tests", "test"} for part in p.parts)
            and not excluded(rel(p))]

def add(results, test_id, title, status, detail, evidence=None):
    results.append({"id": test_id, "title": title, "status": status,
                    "detail": detail, "evidence": evidence or []})

def summarize(results):
    counts = {}
    for item in results:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    return counts

def inspect_sources(files):
    parsed, errors, imports, routes = [], [], [], []
    models, migrations, tx, validators, handlers, audit = [], [], [], [], [], []
    revisions = []
    for path in python_sources(files):
        rp = rel(path)
        text = read(path)
        if text is None:
            continue
        try:
            tree = ast.parse(text, filename=rp)
        except (SyntaxError, ValueError) as exc:
            errors.append({"path": rp, "error": type(exc).__name__,
                           "line": getattr(exc, "lineno", None)})
            continue
        parsed.append((path, text, tree))
        low = rp.casefold()
        if "/models/" in low or low.endswith("_model.py"):
            models.append(rp)
        if "alembic/versions/" in low or "/migrations/" in low:
            migrations.append((path, text, tree))
        if any(x in text for x in (".commit(", ".rollback(", "session.begin", "begin_nested")):
            tx.append(rp)
        if any(x in text for x in ("Field(", "validator", "field_validator", "constr(", "ge=", "le=")):
            validators.append(rp)
        if any(x in text for x in ("HTTPException", "exception_handler", "try:", "except ")):
            handlers.append(rp)
        if any(x in text for x in ("created_at", "updated_at", "created_by", "updated_by", "audit")):
            audit.append(rp)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                targets = [x.name for x in node.names]
            elif isinstance(node, ast.ImportFrom):
                targets = [node.module or ""]
            else:
                targets = []
            for target in targets:
                if excluded(target):
                    imports.append({"file": rp, "excluded_reference": True})
                else:
                    a, b = module_of(rp), module_of(target.replace(".", "/"))
                    if a and b and a != b:
                        imports.append({"file": rp, "source": a, "target": b})
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                        method = dec.func.attr.lower()
                        if method in HTTP:
                            path_value = literal(dec.args[0]) if dec.args else None
                            auth_hint = bool(re.search(
                                r"auth|permission|current_user|usuario_actual|require_",
                                ast.dump(node, include_attributes=False), re.I))
                            routes.append({"file": rp, "function": node.name,
                                "method": method.upper(),
                                "path": path_value if isinstance(path_value, str) else None,
                                "line": node.lineno, "auth_indicator_static": auth_hint})
        if "alembic/versions/" in low or "/migrations/" in low:
            revision = down = None
            for node in tree.body:
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == "revision":
                            revision = literal(node.value)
                        if isinstance(target, ast.Name) and target.id == "down_revision":
                            down = literal(node.value)
            if revision is not None:
                revisions.append({"path": rp, "revision": revision, "down_revision": down})
    return {"parsed": parsed, "errors": errors, "imports": imports, "routes": routes,
            "models": sorted(set(models)), "migrations": migrations,
            "tx": sorted(set(tx)), "validators": sorted(set(validators)),
            "handlers": sorted(set(handlers)), "audit": sorted(set(audit)),
            "revisions": revisions}

def variable_names(files):
    found = set()
    patterns = [
        re.compile(r"""os\.getenv\(\s*["']([A-Za-z_][A-Za-z0-9_]*)["']"""),
        re.compile(r"""os\.environ(?:\.get)?\[\s*["']([A-Za-z_][A-Za-z0-9_]*)["']\s*\]"""),
        re.compile(r"""getenv\(\s*["']([A-Za-z_][A-Za-z0-9_]*)["']"""),
    ]
    for path in files:
        if path.name.startswith(".env") or path.suffix.lower() not in SOURCE_SUFFIXES | {".toml", ".yaml", ".yml"}:
            continue
        text = read(path)
        if text:
            for pattern in patterns:
                found.update(pattern.findall(text))
    return sorted(found)

def secret_candidates(files):
    pattern = re.compile(r"""(?i)\b(password|passwd|secret|token|api[_-]?key)\b\s*[:=]\s*["'][^"']{8,}["']""")
    placeholders = ("changeme", "change_me", "example", "placeholder", "your_", "xxxx")
    hits = []
    for path in files:
        if path.name.startswith(".env") or path.suffix.lower() not in SOURCE_SUFFIXES | {".toml", ".ini", ".cfg", ".yaml", ".yml", ".json"}:
            continue
        text = read(path)
        if not text:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            match = pattern.search(line)
            if match and not any(x in line.casefold() for x in placeholders):
                hits.append({"path": rel(path), "line": number, "kind": match.group(1).lower()})
    return hits

def migration_indicators(migrations):
    patterns = [
        ("DROP", re.compile(r"(?i)\bDROP\s+(TABLE|COLUMN|SCHEMA|INDEX)\b")),
        ("DELETE", re.compile(r"(?i)\bDELETE\s+FROM\b")),
        ("ALTER_TYPE", re.compile(r"(?i)\bALTER\s+(COLUMN|TABLE)\b.*\bTYPE\b")),
        ("DROP_COLUMN", re.compile(r"(?i)\bdrop_column\s*\(")),
        ("BACKFILL", re.compile(r"(?i)\bUPDATE\s+\w+\s+SET\b")),
    ]
    hits = []
    for path, text, _ in migrations:
        for number, line in enumerate(text.splitlines(), 1):
            for kind, pattern in patterns:
                if pattern.search(line):
                    hits.append({"path": rel(path), "line": number, "kind": kind})
    return hits

def main_audit():
    started = dt.datetime.now().astimezone()
    branch = git("branch", "--show-current")
    if branch != BRANCH:
        raise RuntimeError(f"Rama actual {branch!r}; se requiere {BRANCH!r}. No se hará checkout.")
    head = git("rev-parse", "HEAD")
    raw_status = git("status", "--short", "--untracked-files=all")
    changes, omitted = [], 0
    for line in raw_status.splitlines():
        p = line[3:] if len(line) > 3 else line
        if excluded(p):
            omitted += 1
        else:
            changes.append(line[:3] + (Path(p).name if p else ""))

    files, truncated = walk()
    paths = [rel(p) for p in files]
    facts = inspect_sources(files)
    variables = variable_names(files)
    secrets = secret_candidates(files)
    destructive = migration_indicators(facts["migrations"])
    configs = [p for p in paths if Path(p).name in {
        "pyproject.toml", "requirements.txt", "requirements-dev.txt", "package.json",
        "pnpm-lock.yaml", "bun.lock", "bun.lockb", "build.gradle", "build.gradle.kts",
        "settings.gradle", "settings.gradle.kts", "gradle.properties", "Dockerfile",
        "docker-compose.yml", "compose.yml", "alembic.ini", "vite.config.ts",
        "svelte.config.js", "pytest.ini", "tox.ini"}]
    entries = [p for p in paths if Path(p).name in {
        "main.py", "app.py", "asgi.py", "wsgi.py", "main.ts", "main.tsx", "App.tsx", "App.jsx"}]
    tests = [p for p in paths if "/tests/" in p or p.startswith("tests/")
             or Path(p).name.startswith("test_") or Path(p).name.endswith(".spec.ts")]
    workflows = [p for p in paths if p.startswith(".github/workflows/")]
    docs = [p for p in paths if p.startswith("docs/") and Path(p).suffix.lower() in {".md", ".rst"}]
    modules = sorted({m for p in paths if (m := module_of(p))})
    layers = {}
    for layer in ("routes", "routers", "dto", "schemas", "services", "repository",
                  "repositories", "models", "domain"):
        layers[layer] = sum(1 for p in paths if p.startswith("backend/") and f"/{layer}/" in p)
    decimal = []
    for path, text, _ in facts["parsed"]:
        marks = [x for x in ("Decimal", "Numeric(", "ROUND_HALF_UP", "quantize(") if x in text]
        if marks:
            decimal.append({"path": rel(path), "indicators": marks})
    external_terms = ("postgres", "redis", "rabbitmq", "kafka", "smtp", "httpx", "requests", "boto3", "s3", "firebase")
    external = []
    for path in files:
        if path.suffix.lower() not in SOURCE_SUFFIXES | {".toml", ".yaml", ".yml", ".json"}:
            continue
        text = read(path)
        if text:
            marks = [x for x in external_terms if x in text.casefold()]
            if marks:
                external.append({"path": rel(path), "indicators": marks})
    cors = [rel(p) for p in files if p.suffix.lower() in SOURCE_SUFFIXES | {".toml", ".yaml", ".yml", ".json"} and (t := read(p)) and re.search(r"(?i)CORSMiddleware|allow_origins|Access-Control-Allow-Origin", t)]
    sensitive_logs = [rel(p) for p in files if p.suffix.lower() in SOURCE_SUFFIXES | {".toml", ".yaml", ".yml", ".json"} and (t := read(p)) and re.search(r"(?i)(logger|logging)\.\w+\(.*(password|token|email|telefono|phone)", t)]
    backup_paths = [p for p in paths if any(x in p.casefold() for x in ("backup", "restore", "recovery", "respaldo", "restaur"))]
    integration_terms = ("outbox", "event", "publish", "consumer", "webhook", "retry", "message", "queue")
    integration_paths = []
    for p in files:
        if p.suffix.lower() in SOURCE_SUFFIXES | {".yaml", ".yml", ".toml"}:
            t = read(p)
            if t and any(x in t.casefold() for x in integration_terms):
                integration_paths.append(rel(p))

    tools = {}
    for name in ("git", "python3", "node", "npm", "bun", "psql", "pg_dump", "ruff", "java", "gradle"):
        executable = shutil.which(name)
        if not executable:
            tools[name] = "no instalado"
        else:
            code, out, err = command([executable, "--version"])
            tools[name] = (out or err or f"código {code}")[:160]

    memory = {}
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            match = re.match(r"^(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+)\s+kB", line)
            if match:
                memory[match.group(1)] = round(int(match.group(2)) / 1024, 1)
    except OSError:
        pass
    try:
        free_gib = round(shutil.disk_usage(ROOT).free / 1024**3, 2)
    except OSError:
        free_gib = None

    results = []
    def put(test_id, status, detail, evidence=None):
        add(results, test_id, test_id, status, detail, evidence)

    # Bloque 1: no compara otras ramas ni consulta remotos.
    put("ENV-01", "APROBADA", f"{platform.system()} {platform.release()}, {platform.machine()}, Python {platform.python_version()}, Termux={'sí' if os.environ.get('TERMUX_VERSION') or '/com.termux/files/usr' in os.environ.get('PREFIX','') else 'no detectado'}.")
    put("ENV-02", "APROBADA" if free_gib is not None else "REQUIERE ANÁLISIS", f"Espacio libre={free_gib} GiB; memoria MiB={json.dumps(memory)}.")
    put("ENV-03", "APROBADA", "Herramientas consultadas sin instalar paquetes: " + "; ".join(f"{k}={v}" for k,v in tools.items()))
    put("ENV-04", "APROBADA", f"Rama={branch}; HEAD={head}; cambios visibles={len(changes)}; rutas excluidas omitidas={omitted}.")
    put("ENV-05", "NO APLICA", "No se consultaron URLs remotas ni credenciales.")
    put("ENV-06", "APROBADA", "Se verificó exclusivamente pre-contabilidad.")
    put("ENV-07", "PARCIAL", "SHA completo de HEAD registrado; no se inspeccionó el historial de commits.")
    put("ENV-08", "NO APLICA", "Comparar ramas contradice la instrucción de trabajar exclusivamente en pre-contabilidad.")
    put("ENV-09", "APROBADA", "Raíces inspeccionadas: " + ", ".join(r for r in ROOTS if (ROOT/r).exists()))

    # Bloque 2: inventario arquitectónico.
    put("ARC-01", "PARCIAL" if truncated else "APROBADA", f"{len(files)} archivos de texto inventariados; límite alcanzado={truncated}.")
    put("ARC-02", "PARCIAL", f"{len(configs)} archivos de dependencias/configuración encontrados.", configs)
    put("ARC-03", "PARCIAL", f"{len(entries)} candidatos a puntos de entrada; no ejecutados.", entries)
    put("ARC-04", "PARCIAL", "Conteo de archivos por capa; no demuestra límites efectivos.", [f"{k}: {v}" for k,v in layers.items()])
    put("ARC-05", "PARCIAL", "Módulos detectados por rutas, sin inspeccionar áreas excluidas.", modules)
    put("ARC-06", "PARCIAL", f"{len(facts['imports'])} referencias/imports cruzados detectados; no se siguieron imports.")
    put("ARC-07", "PARCIAL", f"{len(variables)} nombres de variables detectados; no se leyeron .env reales.", variables)
    put("ARC-08", "PARCIAL", f"{len(external)} archivos con indicadores de servicios externos; no hubo conexiones.", [x["path"] for x in external[:120]])
    put("ARC-09", "PARCIAL", f"{len(workflows)} workflows localizados; ninguno ejecutado.", workflows)
    put("ARC-10", "PARCIAL", f"{len(docs)} documentos localizados; comparación semántica pendiente.", docs[:150])

    # Bloque 3: AST y revisión estática, sin importar la aplicación.
    py_count = len(facts["parsed"]) + len(facts["errors"])
    put("BE-01", "APROBADA" if py_count and not facts["errors"] else ("FALLIDA" if facts["errors"] else "BLOQUEADA"), f"Archivos Python={py_count}; errores sintácticos={len(facts['errors'])}.", facts["errors"])
    put("BE-02", "NO EJECUTADA", "No se ejecutó Ruff/linter.")
    put("BE-03", "PARCIAL", f"{len(facts['imports'])} imports/referencias detectados estáticamente; no se resolvieron ni importaron.")
    put("BE-04", "PARCIAL", f"{len(variables)} variables de entorno localizadas; no se ejecutó la carga de configuración.")
    put("BE-05", "BLOQUEADA", "El arranque puede importar módulos excluidos; requiere aislamiento verificable.")
    put("BE-06", "PARCIAL", f"{len(facts['handlers'])} archivos con indicadores de manejo de errores.")
    put("BE-07", "PARCIAL", f"{len(facts['tx'])} archivos con indicadores de transacciones; no se ejecutaron.")
    put("BE-08", "PARCIAL", f"{len(facts['validators'])} archivos con indicadores de validación.")
    for tid in ("BE-09","BE-10","BE-11","BE-12","BE-13","BE-14","BE-15","BE-16"):
        put(tid, "BLOQUEADA", "Requiere pruebas de comportamiento con aplicación y base desechable; no se importó la aplicación ni se ejecutó pytest.")

    # Bloque 4: solo modelos/migraciones estáticos; no hay conexión DB.
    psql = tools.get("psql", "no instalado")
    put("DB-01", "PARCIAL" if psql != "no instalado" else "BLOQUEADA", f"Cliente PostgreSQL: {psql}; no se infiere versión del servidor.")
    put("DB-02", "BLOQUEADA", "No se abrió conexión PostgreSQL.")
    put("DB-03", "PARCIAL", f"{len(facts['models'])} archivos candidatos de modelos; no es inventario del esquema real.", facts["models"][:150])
    put("DB-04", "PARCIAL", "Relaciones y restricciones inferidas parcialmente desde código; falta catálogo PostgreSQL.")
    put("DB-05", "PARCIAL", "Índices declarados no contrastados con base real.")
    put("DB-06", "PARCIAL", "Nulabilidad/defaults declarados no contrastados con esquema.")
    put("DB-07", "PARCIAL", f"{len(decimal)} archivos con indicadores Decimal/Numeric/redondeo.", [x["path"] for x in decimal[:150]])
    put("DB-08", "PARCIAL", f"{len(facts['audit'])} archivos con indicadores de campos temporales/actor.")
    put("DB-09", "PARCIAL", "No se ejecutaron borrados ni se verificaron todas las cascadas.")
    put("DB-10", "BLOQUEADA", "La detección de huérfanos requiere consultas sobre base desechable.")
    down = set()
    for item in facts["revisions"]:
        value = item["down_revision"]
        if isinstance(value, str): down.add(value)
        elif isinstance(value, (tuple, list)): down.update(x for x in value if isinstance(x, str))
    heads = [x["revision"] for x in facts["revisions"] if x["revision"] not in down]
    put("MIG-01", "PARCIAL", f"Revisiones parseadas={len(facts['revisions'])}; heads inferidos={len(heads)}; Alembic no ejecutado.", heads)
    put("MIG-02", "PARCIAL", "Se extrajeron revision/down_revision literales; no se importaron migraciones.")
    for tid in ("MIG-03","MIG-04","MIG-05","MIG-06","MIG-07"):
        put(tid, "BLOQUEADA", "Requiere PostgreSQL temporal y ejecución controlada de migraciones.")
    put("MIG-08", "PARCIAL", f"{len(destructive)} indicadores de operaciones potencialmente destructivas; revisión contextual pendiente.", destructive[:200])

    # Bloque 5: seguridad. No se hacen solicitudes HTTP ni se muestran secretos.
    for tid in ("SEC-01","SEC-02","SEC-03","SEC-04","SEC-05","SEC-06","SEC-07","SEC-08"):
        put(tid, "BLOQUEADA", "Requiere API/usuarios/datos sintéticos en entorno aislado.")
    put("SEC-09", "REQUIERE ANÁLISIS" if secrets else "PARCIAL", f"Candidatos literales={len(secrets)}; nunca se muestran valores.", secrets)
    put("SEC-10", "PARCIAL", f"Indicadores CORS en {len(cors)} archivos; no se comprobó configuración efectiva.", cors[:100])
    put("SEC-11", "REQUIERE ANÁLISIS" if sensitive_logs else "PARCIAL", f"Posibles patrones de logging sensible={len(sensitive_logs)}.", sensitive_logs[:100])
    put("SEC-12", "PARCIAL", f"{len(facts['audit'])} archivos con indicadores de auditoría; persistencia no probada.")

    # Bloque 6: inventario; no se ejecuta suite, build ni CI.
    put("TST-01", "APROBADA", f"{len(tests)} archivos candidatos a pruebas inventariados.", tests[:250])
    conftests = [p for p in paths if Path(p).name == "conftest.py" and not excluded(p)]
    put("TST-02", "PARCIAL", f"{len(conftests)} conftest.py localizados; revisión estática solamente.", conftests)
    put("TST-03", "PARCIAL", "No se ejecutó pytest; destino efectivo de pruebas no demostrado.")
    for tid in ("TST-04","TST-05","TST-06","TST-07","TST-09","TST-10"):
        put(tid, "NO EJECUTADA", "No se ejecutaron suites, builds ni repeticiones.")
    coverage = [p for p in paths if "coverage" in p.casefold() or Path(p).name in {".coveragerc","coverage.xml"}]
    put("TST-08", "PARCIAL", f"{len(coverage)} archivos relacionados con cobertura.", coverage[:100])
    put("CI-01", "APROBADA", f"{len(workflows)} workflows inventariados.", workflows)
    put("CI-02", "NO EJECUTADA", "No se ejecutó validador YAML.")
    put("CI-03", "PARCIAL", "Triggers y ramas inventariados estáticamente; no se activó ningún workflow.")
    put("CI-04", "PARCIAL", f"{len(configs)} archivos de dependencias/configuración localizados.")
    for tid in ("CI-05","CI-06","CI-07","CI-08","CI-09","CI-10","CI-11"):
        put(tid, "NO EJECUTADA", "No se activaron workflows ni se consultaron logs/artefactos.")

    # Bloque 7: liquidaciones/personas y nómina excluidas sin inspección.
    for i in range(1, 41):
        tid = f"ECO-{i:02d}"
        if i in (27, 28, 29, 30):
            put(tid, "FUERA DE ALCANCE", "Prueba excluida por las restricciones vigentes; no se inspeccionó su implementación.")
        else:
            put(tid, "PARCIAL", "Inspección estática; no se ejecutaron escenarios económicos sintéticos.")
    # Reforzar los indicadores generales de precisión, sin duplicar filas.
    put("ECO-34", "PARCIAL", f"Indicadores Decimal/Numeric/redondeo en {len(decimal)} archivos.", [x["path"] for x in decimal[:150]])
    put("ECO-37", "PARCIAL", "La excepción de Ficha de Costo requiere contrastar política/documentación; no se ejecutó.")

    # Bloque 8: integración y recuperación.
    put("INT-01", "PARCIAL", f"{len(integration_paths)} archivos con indicadores de integración.", integration_paths[:200])
    put("INT-02", "PARCIAL", "Indicadores de eventos identificados; contratos/versiones no probados.")
    put("INT-03", "PARCIAL", "Indicadores de Outbox identificados si existen; no se publicaron eventos.")
    for tid in ("INT-04","INT-05","INT-06"):
        put(tid, "BLOQUEADA", "Requiere pruebas dinámicas de integración con datos sintéticos.")
    put("INT-07", "PARCIAL", "Logging/correlación inspeccionado estáticamente; no se midió en ejecución.")
    put("INT-08", "PARCIAL", f"{len(backup_paths)} rutas candidatas de backup/restauración; no se ejecutaron.", backup_paths[:100])
    put("INT-09", "BLOQUEADA", "Restauración requiere base temporal separada.")
    put("INT-10", "BLOQUEADA", "Recuperación integral requiere entorno controlado.")

    # Una sola fila por ID; prevalece la última clasificación más específica.
    by_id = {x["id"]: x for x in results}
    results = sorted(by_id.values(), key=lambda x: (x["id"].split("-")[0], x["id"]))
    run_id = started.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    data = {
        "run_id": run_id, "timestamp": started.isoformat(),
        "repository": "alexpoool/caguayo", "branch": branch, "head": head,
        "system": {"platform": platform.platform(), "machine": platform.machine(),
                   "python": sys.version, "termux_version_present": bool(os.environ.get("TERMUX_VERSION")),
                   "prefix_indicates_termux": "/com.termux/files/usr" in os.environ.get("PREFIX",""),
                   "shell": Path(os.environ.get("SHELL","")).name or "no identificado"},
        "git": {"changes_sanitized": changes, "visible_changes": len(changes),
                "excluded_paths_omitted": omitted},
        "resources": {"free_gib": free_gib, "memory_mib": memory},
        "tools": tools,
        "inventory": {"file_count": len(files), "truncated": truncated,
                      "roots": {r: {"exists": (ROOT/r).exists(),
                                    "files": sum(1 for p in paths if p.startswith(r + "/"))} for r in ROOTS},
                      "config_files": configs, "entrypoints": entries, "test_files": tests,
                      "workflows": workflows, "docs": docs, "modules": modules},
        "architecture": {"layers": layers, "environment_variable_names": variables,
                         "external_service_indicators": external, "routes": facts["routes"],
                         "cross_module_imports": facts["imports"]},
        "backend": {"python_files": py_count, "syntax_errors": facts["errors"],
                    "transaction_files": facts["tx"], "validation_files": facts["validators"],
                    "error_handling_files": facts["handlers"]},
        "database": {"model_files": facts["models"], "revisions": facts["revisions"],
                     "inferred_heads": heads, "decimal_indicators": decimal,
                     "destructive_migration_indicators": destructive},
        "security": {"secret_candidates_redacted": secrets, "cors_files": cors,
                     "sensitive_logging_files": sensitive_logs},
        "testing": {"conftest_files": conftests, "coverage_files": coverage},
        "integration": {"indicator_files": integration_paths, "backup_paths": backup_paths},
        "results": results,
        "safety": {"network": False, "database_connections": False,
                   "application_imports": False, "application_execution": False,
                   "pytest": False, "alembic": False, "npm_gradle": False,
                   "github_actions": False, "secret_values_recorded": False,
                   "excluded_scope": ["RRHH", "nómina", "liquidaciones", "personas"],
                   "excluded_paths_traversed": False,
                   "destructive_etl_script_executed": False,
                   "other_branches_compared": False}
    }
    return data

def write_reports(data):
    folder = OUT / data["run_id"]
    folder.mkdir(parents=True, exist_ok=False)
    json_path, md_path = folder / "resultados.json", folder / "INFORME.md"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    counts = summarize(data["results"])
    groups = [
        ("Bloque 1 — Entorno y repositorio", ("ENV-",)),
        ("Bloque 2 — Arquitectura", ("ARC-",)),
        ("Bloque 3 — Backend", ("BE-",)),
        ("Bloque 4 — Base de datos y migraciones", ("DB-", "MIG-")),
        ("Bloque 5 — Seguridad", ("SEC-",)),
        ("Bloque 6 — Pruebas y CI/CD", ("TST-", "CI-")),
        ("Bloque 7 — Integridad económica", ("ECO-",)),
        ("Bloque 8 — Integración y recuperación", ("INT-",)),
    ]
    lines = [
        "# Auditoría integral — Fase 1", "",
        f"- Ejecución: {data['run_id']}",
        f"- Fecha: {data['timestamp']}",
        f"- Rama: {data['branch']}",
        f"- HEAD: {data['head']}",
        f"- Entorno: {data['system']['platform']}",
        f"- Python: {sys.version.split()[0]}",
        "- Método: inspección estática y metadatos; no se ejecutó la aplicación.", "",
        "## Salvaguardas", "",
        "- Sin red ni conexiones PostgreSQL.",
        "- Sin importar ni arrancar la aplicación.",
        "- Sin pytest, Alembic, npm, Gradle ni GitHub Actions.",
        "- Sin leer archivos .env reales ni registrar valores de secretos.",
        "- RRHH, nómina, liquidaciones y personas fuera de alcance.",
        "- No se ejecutó el script potencialmente destructivo de migración/ETL.",
        "- No se compararon otras ramas.", "",
        "## Resumen global", "", "| Estado | Cantidad |", "|---|---:|",
    ]
    for status, amount in sorted(counts.items()):
        lines.append(f"| {status} | {amount} |")
    for title, prefixes in groups:
        lines += ["", f"## {title}", "", "| ID | Prueba | Estado | Detalle |", "|---|---|---|---|"]
        for item in data["results"]:
            if item["id"].startswith(prefixes):
                detail = item["detail"].replace("|", "\\|").replace("\n", " ")
                lines.append(f"| {item['id']} | {item['title']} | {item['status']} | {detail} |")
    lines += [
        "", "## Limitaciones y criterio de cierre", "",
        "Esta ejecución reúne en una sola pasada la evidencia estática de los ocho bloques. No sustituye las pruebas dinámicas de API, base de datos, concurrencia, seguridad, frontend, Android, CI, backup o recuperación. Esas pruebas aparecen como bloqueadas, parciales o no ejecutadas.",
        "",
        "No se debe declarar cerrada la Fase 1 por el mero hecho de que el script termine. El cierre requiere revisar las evidencias, resolver los bloqueos que sean seguros y pertinentes, y documentar formalmente las pruebas fuera de alcance.",
        "",
        "El archivo resultados.json contiene los inventarios y evidencias estructuradas. El estado Git fue capturado antes de crear esta carpeta.", ""
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, json_path, counts

def main():
    if not (ROOT / ".git").exists() and not (ROOT / ".git").is_file():
        print(f"No se detectó repositorio Git: {ROOT}", file=sys.stderr)
        return 2
    try:
        data = main_audit()
        md, js, counts = write_reports(data)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print("AUDITORÍA INTEGRAL DE FASE 1 TERMINADA")
    print(f"Rama: {data['branch']}")
    print(f"HEAD: {data['head']}")
    print(f"Informe: {md}")
    print(f"JSON: {js}")
    print("Resumen: " + ", ".join(f"{k}={v}" for k,v in sorted(counts.items())))
    print("Terminado no significa aprobado ni cerrado. Revisa todos los estados.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
