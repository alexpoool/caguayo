#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auditoria estatica de solo lectura del Bloque 2."""
from __future__ import annotations
import ast, datetime as dt, importlib.util, json, os, re, subprocess, sys, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "pre-contabilidad" / "evidencias" / "bloque2"
EXCLUDED = ("rrhh", "recursos_humanos", "nomina", "nómina", "payroll",
            "liquidacion", "liquidación", "persona_liquidacion",
            "empleado", "trabajador", "employee")
ALLOWED = ("backend", "frontend", "mobile", "scripts", "deploy", "docs", ".github")
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
CONFIGS = {"pyproject.toml", "requirements.txt", "requirements-dev.txt",
           "package.json", "pnpm-workspace.yaml", "bun.lock", "bun.lockb",
           "vite.config.ts", "svelte.config.js", "gradle.properties",
           "settings.gradle", "settings.gradle.kts", "build.gradle",
           "build.gradle.kts", "docker-compose.yml", "compose.yml",
           "Dockerfile", "alembic.ini", "wrangler.toml"}
ENTRY_NAMES = {"main.py", "app.py", "asgi.py", "wsgi.py", "main.ts",
               "main.tsx", "App.tsx", "App.jsx"}
MODULES = ("facturacion", "factura", "pagos", "pago", "ventas", "compras",
           "inventario", "contratos", "tesoreria", "proveedores", "clientes")
MAX_FILES, MAX_BYTES = 12000, 350000

def excluded(value):
    value = str(value).casefold().replace("\\", "/")
    return any(token.casefold() in value for token in EXCLUDED)

def rel(path):
    return Path(path).relative_to(ROOT).as_posix()

def walk():
    count = 0
    for name in ALLOWED:
        base = ROOT / name
        if not base.exists() or excluded(name):
            continue
        if base.is_file():
            yield base
            continue
        for current, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if not excluded(d) and not excluded(Path(current) / d))
            for filename in sorted(files):
                path = Path(current) / filename
                if excluded(filename) or excluded(path):
                    continue
                count += 1
                if count > MAX_FILES:
                    return
                yield path

def read(path):
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None

def module_of(value):
    value = str(value).casefold().replace("\\", "/")
    for name in MODULES:
        if re.search(r"(^|[/_.-])" + re.escape(name) + r"([/_.-]|$)", value):
            return name
    return None

def config_summary(path, text):
    item = {"path": rel(path), "kind": "configuration"}
    if path.name == "package.json":
        try:
            data = json.loads(text)
            item["package_name"] = data.get("name")
            item["package_manager"] = data.get("packageManager")
            item["scripts"] = sorted((data.get("scripts") or {}).keys())
            deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
            item["framework_dependencies"] = {k:v for k,v in sorted(deps.items())
                if any(x in k.casefold() for x in ("svelte","react","vue","next","vite","angular"))}
        except (ValueError, TypeError):
            item["parse_error"] = "JSON invalido"
    elif path.name in {"pyproject.toml", "requirements.txt", "requirements-dev.txt"}:
        selected = []
        for line in text.splitlines():
            s = line.strip()
            if re.match(r"(?i)^(python\\s*=|requires-python\\s*=|dependencies\\s*=|build-system\\s*=)", s):
                selected.append(s[:180])
            elif re.match(r"(?i)^(fastapi|sqlmodel|sqlalchemy|alembic|pydantic|uvicorn|ruff|pytest)([<=>~!\\[]|$)", s):
                selected.append(s[:180])
        item["relevant_declarations"] = selected[:100]
    else:
        keys = ("FROM ", "WORKDIR ", "EXPOSE ", "CMD ", "ENTRYPOINT ", "services:",
                "postgres", "redis", "rabbitmq", "kafka", "compatibility_date")
        item["indicators"] = sorted(k.strip() for k in keys if k.casefold() in text.casefold())
    return item

def imports_for(files):
    edges, excluded_refs, errors = [], 0, []
    for path in files:
        if path.suffix.lower() not in SUFFIXES:
            continue
        text = read(path)
        if text is None:
            continue
        source = rel(path)
        if any(re.search(r"(?i)\\b" + re.escape(t) + r"\\b", text) for t in EXCLUDED):
            excluded_refs += 1
            continue
        imports = []
        if path.suffix.lower() == ".py":
            try:
                tree = ast.parse(text, filename=source)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        imports.extend(a.name for a in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        imports.append(node.module)
            except (SyntaxError, ValueError) as exc:
                errors.append({"path":source,"error":type(exc).__name__})
        else:
            pattern = re.compile(r"""(?m)^\\s*(?:import\\s+|export\\s+.*?\\s+from\\s+|(?:const|let|var)\\s+.*?=\\s*require\\()["']([^"']+)""")
            imports = pattern.findall(text)
        for target in imports:
            a, b = module_of(source), module_of(target.replace(".", "/"))
            if a and b and a != b:
                edges.append({"source_file":source,"source_module":a,"target_module":b,"import":target})
    return edges, excluded_refs, errors

def git(*args):
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=15)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout).strip())
    return p.stdout.strip()

def main():
    if not (ROOT / ".git").exists():
        raise SystemExit("ERROR: no se detecto repositorio Git.")
    branch, head = git("branch", "--show-current"), git("rev-parse", "HEAD")
    if branch != "pre-contabilidad":
        raise SystemExit("ERROR: ejecutar solamente desde la rama pre-contabilidad.")
    now = dt.datetime.now().astimezone()
    run_id = now.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    files = sorted(set(walk()), key=lambda p: rel(p).casefold())
    paths = [rel(p) for p in files]
    dirs = sorted({str(Path(p).parent).replace("\\\\", "/") for p in paths})
    configs = [config_summary(p, t) for p in files if p.name in CONFIGS and (t := read(p)) is not None]
    entries = [p for p in paths if Path(p).name in ENTRY_NAMES]
    modules = sorted({m for p in paths if (m := module_of(p))})
    edges, excluded_refs, errors = imports_for(files)
    workflows = [p for p in paths if p.startswith(".github/workflows/")]
    docs = [p for p in paths if p.startswith("docs/") and Path(p).suffix.lower() in {".md",".rst"}]
    env_vars = []
    for p in files:
        if p.name in {".env.example",".env.sample",".env.template"}:
            for line in (read(p) or "").splitlines():
                m = re.match(r"^\\s*([A-Za-z_][A-Za-z0-9_]*)\\s*=", line)
                if m:
                    env_vars.append({"file":rel(p),"name":m.group(1)})
    roots = {n:{"exists":(ROOT/n).exists(),"directory":(ROOT/n).is_dir()} for n in ALLOWED}
    counts = {n:sum(1 for p in paths if p.startswith(n+"/")) for n in ("backend","frontend","mobile")}
    results = [
      {"id":"ARC-01","title":"Inventario de estructura","status":"APROBADA","detail":f"{len(paths)} archivos y {len(dirs)} directorios; rutas excluidas podadas."},
      {"id":"ARC-02","title":"Tecnologias declaradas","status":"APROBADA" if configs else "REQUIERE ANALISIS","detail":f"{len(configs)} archivos de configuracion seleccionados."},
      {"id":"ARC-03","title":"Puntos de entrada","status":"REQUIERE ANALISIS","detail":f"{len(entries)} candidatos por nombre; falta confirmar su funcion."},
      {"id":"ARC-04","title":"Capas backend","status":"REQUIERE ANALISIS","detail":f"{counts['backend']} archivos backend; no se importo ni ejecuto la aplicacion."},
      {"id":"ARC-05","title":"Modulos economicos","status":"APROBADA" if modules else "REQUIERE ANALISIS","detail":", ".join(modules) or "No identificados por ruta."},
      {"id":"ARC-06","title":"Dependencias cruzadas","status":"REQUIERE ANALISIS" if edges or excluded_refs or errors else "PARCIAL","detail":f"{len(edges)} imports economicos; {excluded_refs} archivos compartidos omitidos por referencia a zona excluida; {len(errors)} errores AST."},
      {"id":"ARC-07","title":"Configuracion y variables","status":"APROBADA" if env_vars else "REQUIERE ANALISIS","detail":f"{len(env_vars)} nombres de variables de plantillas; no se leyeron .env reales."},
      {"id":"ARC-08","title":"Servicios externos","status":"REQUIERE ANALISIS","detail":"Indicadores de configuracion recopilados; uso real requiere revision de contratos y llamadas."},
      {"id":"ARC-09","title":"Ejecucion y despliegue","status":"APROBADA" if workflows else "REQUIERE ANALISIS","detail":f"{len(workflows)} workflows listados; ninguno ejecutado."},
      {"id":"ARC-10","title":"Documentacion frente a codigo","status":"REQUIERE ANALISIS","detail":f"{len(docs)} documentos listados; comparacion semantica pendiente."}
    ]
    data = {"run_id":run_id,"timestamp":now.isoformat(),"branch":branch,"head":head,
      "read_only":True,"network_operations":False,"database_operations":False,
      "application_imports":False,"application_execution":False,
      "scope_exclusions":["RRHH","nomina","liquidaciones","personas"],
      "allowed_roots":list(ALLOWED),"roots":roots,"file_count":len(paths),
      "directory_count":len(dirs),"directories":dirs,"files":paths,"configurations":configs,
      "entrypoint_candidates":entries,"modules_by_path":modules,"component_file_counts":counts,
      "workflow_files":workflows,"documentation_files":docs,"environment_template_variables":env_vars,
      "cross_module_imports":edges,"excluded_dependency_blockers":excluded_refs,
      "static_parse_errors":errors,"results":results}
    folder = OUT / run_id
    folder.mkdir(parents=True, exist_ok=False)
    (folder/"resultados.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    lines = [f"# Bloque 2 — Arquitectura — {run_id}","",f"- Fecha: {now.isoformat()}",
      f"- Rama: {branch}",f"- HEAD: {head}","- Solo lectura; sin red ni base de datos.",
      "- No se importo ni ejecuto la aplicacion.",
      "- RRHH, nomina, liquidaciones y personas: FUERA DE ALCANCE.","",
      "| ID | Prueba | Estado | Resultado |","|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['title']} | {r['status']} | {r['detail']} |")
    lines += ["","## Raices permitidas"]
    lines += [f"- {n}: {'presente' if v['exists'] else 'ausente'}" for n,v in roots.items()]
    lines += ["","## Conteos de componentes"]
    lines += [f"- {n}: {v} archivos" for n,v in counts.items()]
    lines += ["","## Modulos detectados por rutas"]
    lines += [f"- {m}" for m in modules]
    lines += ["","## Configuraciones inspeccionadas"]
    lines += [f"- {c['path']}" for c in configs]
    lines += ["","## Candidatos a puntos de entrada"]
    lines += [f"- {p}" for p in entries]
    lines += ["","## Dependencias cruzadas estaticas",""]
    lines += ["| Archivo | Origen | Destino | Import |","|---|---|---|---|"]
    lines += [f"| {e['source_file']} | {e['source_module']} | {e['target_module']} | {e['import']} |" for e in edges[:500]]
    lines += ["",f"- Archivos compartidos omitidos por referencias a zonas excluidas: {excluded_refs}",
      f"- Errores AST: {len(errors)}","","## Limitaciones",
      "- Los imports estaticos no capturan dependencias dinamicas ni llamadas SQL.",
      "- No se siguieron referencias hacia componentes excluidos.",
      "- ARC-03, ARC-04, ARC-06, ARC-08 y ARC-10 requieren revision humana.",
      "- El informe es inventario, no certificacion de arquitectura.",
      "- Lista exhaustiva y datos estructurados: resultados.json."]
    (folder/"INFORME.md").write_text("\\n".join(lines)+"\\n",encoding="utf-8")
    print("BLOQUE 2 TERMINADO")
    print(f"Informe: {folder/'INFORME.md'}")
    print(f"JSON: {folder/'resultados.json'}")
    print("Los estados REQUIERE ANALISIS/PARCIAL no son aprobaciones.")

if __name__ == "__main__":
    main()
