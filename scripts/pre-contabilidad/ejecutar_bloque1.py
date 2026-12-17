#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recopila evidencia de solo lectura para el Bloque 1 de Caguayo."""
from __future__ import annotations

import datetime as dt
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
SCRIPT_DIR = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "pre-contabilidad" / "evidencias" / "bloque1"
EXCLUDED = (
    "rrhh", "recursos_humanos", "nomina", "nómina", "payroll",
    "liquidacion", "liquidación", "persona_liquidacion",
    "empleado", "trabajador", "employee",
)
EXPECTED = ("backend", "frontend", "mobile", "docs", "scripts")
TOOLS = ("git", "python3", "node", "bun", "psql")


def is_excluded(value: str) -> bool:
    low = value.casefold().replace("\\", "/")
    return any(token.casefold() in low for token in EXCLUDED)


def redact(value: str) -> str:
    """Oculta credenciales en URLs y valores con nombres sensibles."""
    value = re.sub(r"(?i)(https?://)[^/@\\s]+@", r"\1[REDACTADO]@", value or "")
    value = re.sub(r"(?i)(password|passwd|secret|token|api[_-]?key)(\\s*[=:]\\s*)[^\\s,;]+",
                   r"\1\2[REDACTADO]", value)
    return value


def run(args, timeout=15, env=None):
    try:
        p = subprocess.run(
            args, cwd=ROOT, text=True, capture_output=True, timeout=timeout,
            check=False, env=env,
        )
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except Exception as exc:
        return 127, "", f"{type(exc).__name__}: {exc}"


def git(*args):
    code, out, err = run(["git", *args])
    if code:
        raise RuntimeError(redact(err or out or f"git {' '.join(args)} falló"))
    return out


def result(rows, test_id, title, status, detail, evidence=""):
    rows.append({
        "id": test_id, "title": title, "status": status,
        "detail": detail, "evidence": evidence,
    })


def tool_version(name):
    path = shutil.which(name)
    if not path:
        return {"available": False, "path": None, "version": "no instalado"}
    code, out, err = run([path, "--version"], timeout=8)
    version = out or err or f"sin salida (código {code})"
    return {"available": code == 0, "path": path, "version": redact(version[:500])}


def memory_info():
    info = {}
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            match = re.match(r"^(MemTotal|MemAvailable|MemFree|SwapTotal|SwapFree):\\s+(\\d+)\\s+kB", line)
            if match:
                info[match.group(1)] = round(int(match.group(2)) / 1024, 2)
    if not info:
        try:
            page = os.sysconf("SC_PAGE_SIZE")
            info["MemTotal"] = round(os.sysconf("SC_PHYS_PAGES") * page / 1024**2, 2)
            info["MemAvailable"] = round(os.sysconf("SC_AVPHYS_PAGES") * page / 1024**2, 2)
        except (ValueError, OSError, AttributeError):
            info["available"] = "No se pudo obtener la memoria mediante el sistema."
    return info


def filtered_status():
    raw = git("status", "--short", "--untracked-files=all")
    visible, omitted = [], 0
    for line in raw.splitlines():
        path = line[3:] if len(line) > 3 else line
        if is_excluded(path):
            omitted += 1
        else:
            visible.append(line)
    return {
        "entries": visible,
        "excluded_paths_omitted": omitted,
        "tracked_or_untracked_changes_visible": len(visible),
    }


def safe_remote_url(name):
    code, out, err = run(["git", "remote", "get-url", name])
    if code:
        return {"name": name, "url": None, "error": redact(err or out)}
    url = out.strip()
    # También se ocultan credenciales de URLs SSH/HTTPS con userinfo.
    url = re.sub(r"(?i)(://)[^/@]+@", r"\1[REDACTADO]@", url)
    return {"name": name, "url": redact(url)}


def ref_exists(ref):
    return run(["git", "rev-parse", "--verify", "--quiet", ref])[0] == 0


def choose_ref(branch):
    for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
        if ref_exists(ref):
            return ref
    return None


def branch_snapshot():
    names = ("pre-contabilidad", "dev")
    data = {}
    for name in names:
        local = ref_exists(f"refs/heads/{name}")
        remote = ref_exists(f"refs/remotes/origin/{name}")
        data[name] = {"local": local, "origin": remote}
    comparisons = {}
    left = choose_ref("dev")
    right = choose_ref("pre-contabilidad")
    if left and right:
        code, out, err = run(["git", "rev-list", "--left-right", "--count", f"{left}...{right}"])
        if code == 0:
            counts = out.split()
            comparisons["dev_vs_pre_contabilidad"] = {
                "left_ref": left, "right_ref": right,
                "commits_only_in_dev": int(counts[0]),
                "commits_only_in_pre_contabilidad": int(counts[1]),
            }
        else:
            comparisons["dev_vs_pre_contabilidad"] = {"error": redact(err or out)}
    else:
        comparisons["dev_vs_pre_contabilidad"] = {
            "blocked": True,
            "reason": "No existen ambas referencias locales/remotas; no se hizo fetch ni pull.",
            "dev_ref": left, "pre_contabilidad_ref": right,
        }
    return data, comparisons


def excluded_pathspecs():
    return [f":(exclude,icase)**/*{token}*" for token in EXCLUDED]


def diff_summary():
    left, right = choose_ref("dev"), choose_ref("pre-contabilidad")
    if not left or not right:
        return {
            "status": "BLOQUEADA",
            "reason": "Faltan referencias de dev o pre-contabilidad. El script no actualiza refs.",
            "dev_ref": left, "pre_contabilidad_ref": right,
        }
    args = ["git", "diff", "--numstat", f"{left}...{right}", "--", ".", *excluded_pathspecs()]
    code, out, err = run(args, timeout=30)
    if code:
        return {"status": "FALLIDA", "error": redact(err or out)}
    files, additions, deletions = 0, 0, 0
    for line in out.splitlines():
        parts = line.split("\t", 2)
        if len(parts) != 3 or is_excluded(parts[2]):
            continue
        files += 1
        additions += int(parts[0]) if parts[0].isdigit() else 0
        deletions += int(parts[1]) if parts[1].isdigit() else 0
    return {
        "status": "APROBADA",
        "comparison": f"{left}...{right}",
        "meaning": "Diferencias desde la base común hasta pre-contabilidad; rutas excluidas omitidas.",
        "files_changed": files, "lines_added": additions, "lines_deleted": deletions,
    }


def top_level_tree():
    entries = []
    for path in sorted(ROOT.iterdir(), key=lambda p: p.name.casefold()):
        if is_excluded(path.name):
            continue
        entries.append({
            "name": path.name + ("/" if path.is_dir() else ""),
            "type": "directory" if path.is_dir() else "file",
        })
    expected = {}
    for name in EXPECTED:
        p = ROOT / name
        expected[name] = p.is_dir()
    expected[".github/workflows"] = (ROOT / ".github" / "workflows").is_dir()
    return {"entries": entries, "expected_paths": expected}


def collect():
    rows = []
    now = dt.datetime.now().astimezone()
    branch = git("branch", "--show-current")
    head = git("rev-parse", "HEAD")
    status = filtered_status()

    system = {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python": sys.version,
        "shell": Path(os.environ.get("SHELL", "")).name or "no identificado",
        "termux": bool(os.environ.get("TERMUX_VERSION") or os.environ.get("PREFIX", "").endswith("/com.termux/files/usr")),
    }
    selftest_code, selftest_out, selftest_err = run(
        [sys.executable, "-m", "unittest", "discover", "-s",
         str(SCRIPT_DIR / "tests"), "-p", "test_bloque1.py", "-v"],
        timeout=30,
        env={**os.environ, "PYTHONPATH": str(SCRIPT_DIR) + os.pathsep + os.environ.get("PYTHONPATH", "")},
    )
    result(rows, "SCRIPT-SELFTEST", "Pruebas internas de los scripts",
           "APROBADA" if selftest_code == 0 else "FALLIDA",
           redact((selftest_out + "\\n" + selftest_err)[-3000:]))

    result(rows, "ENV-01", "Sistema y arquitectura", "APROBADA",
           f"{system['system']} / {system['machine']}; shell={system['shell']}; Termux={'sí' if system['termux'] else 'no'}.")

    disk = shutil.disk_usage(ROOT)
    resources = {
        "repository_filesystem": {
            "total_gib": round(disk.total / 1024**3, 2),
            "used_gib": round(disk.used / 1024**3, 2),
            "free_gib": round(disk.free / 1024**3, 2),
        },
        "memory_mib": memory_info(),
    }
    result(rows, "ENV-02", "Recursos", "APROBADA",
           f"Espacio libre en el sistema de archivos del repositorio: {resources['repository_filesystem']['free_gib']} GiB; memoria disponible registrada.")

    tools = {name: tool_version(name) for name in TOOLS}
    result(rows, "ENV-03", "Herramientas", "APROBADA",
           "; ".join(f"{name}={'disponible' if item['available'] else 'no instalado'}" for name, item in tools.items()))

    git_state = {
        "branch": branch, "head": head, "status": status,
        "working_tree_clean": not status["entries"] and not status["excluded_paths_omitted"],
        "snapshot_before_evidence_generation": True,
    }
    result(rows, "ENV-04", "Estado Git", "APROBADA",
           f"Rama={branch}; HEAD={head}; cambios visibles={len(status['entries'])}; rutas excluidas omitidas={status['excluded_paths_omitted']}.")

    remotes = [safe_remote_url(name) for name in git("remote").splitlines() if name.strip()]
    result(rows, "ENV-05", "Remotos", "APROBADA" if remotes else "REQUIERE ANÁLISIS",
           f"Remotos detectados: {len(remotes)}; URLs censuradas cuando contienen credenciales.")

    branches, relationships = branch_snapshot()
    branch_ok = all(
        item["local"] or item["origin"] for item in branches.values()
    )
    result(rows, "ENV-06", "Ramas", "APROBADA" if branch_ok else "REQUIERE ANÁLISIS",
           "Se comprobó la existencia local y remota de dev y pre-contabilidad; no se actualizaron referencias.")

    history_raw = git("log", "-10", "--date=iso-strict", "--format=%h%x09%ad%x09%s", "HEAD")
    history = []
    for line in history_raw.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            history.append({"commit": parts[0], "date": parts[1], "subject": redact(parts[2])})
    result(rows, "ENV-07", "Historial", "APROBADA" if history else "REQUIERE ANÁLISIS",
           f"HEAD completo={head}; commits recientes registrados={len(history)}.")

    differences = diff_summary()
    result(rows, "ENV-08", "Diferencias entre ramas", differences["status"],
           differences.get("reason") or differences.get("meaning") or differences.get("error") or
           f"Archivos diferentes: {differences.get('files_changed', 0)}.")

    tree = top_level_tree()
    result(rows, "ENV-09", "Árbol del repositorio", "APROBADA",
           "Se registraron entradas de primer nivel y presencia de carpetas principales; nombres excluidos omitidos.")

    return {
        "run_id": now.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6],
        "timestamp": now.isoformat(),
        "repository": str(ROOT),
        "branch": branch,
        "head": head,
        "system": system,
        "resources": resources,
        "tools": tools,
        "git": git_state,
        "remotes": remotes,
        "branches": branches,
        "branch_relationships": relationships,
        "recent_commits": history,
        "branch_differences": differences,
        "repository_tree": tree,
        "excluded_scope": ["RRHH", "nómina", "liquidaciones", "personas"],
        "read_only": True,
        "network_operations": False,
        "database_operations": False,
        "results": rows,
    }


def write_report(data):
    folder = OUT / data["run_id"]
    folder.mkdir(parents=True, exist_ok=False)
    json_path = folder / "resultados.json"
    md_path = folder / "INFORME.md"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# Bloque 1 — Entorno, repositorio y línea base — {data['run_id']}", "",
        f"- Fecha: {data['timestamp']}",
        f"- Rama: `{data['branch']}`",
        f"- HEAD: `{data['head']}`",
        "- Naturaleza: solo lectura; sin red, base de datos ni modificaciones funcionales.",
        "- RRHH, nómina, liquidaciones y personas: **fuera de alcance**.", "",
        "## Resumen de pruebas", "",
        "| ID | Prueba | Estado | Detalle |", "|---|---|---|---|",
    ]
    for row in data["results"]:
        detail = row["detail"].replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {row['id']} | {row['title']} | {row['status']} | {detail} |")
    lines += [
        "", "## Entorno y recursos", "",
        f"- Sistema: {data['system']['platform']}",
        f"- Arquitectura: {data['system']['machine']}",
        f"- Shell: {data['system']['shell']}",
        f"- Termux: {'sí' if data['system']['termux'] else 'no'}",
        f"- Espacio libre: {data['resources']['repository_filesystem']['free_gib']} GiB",
        f"- Memoria: `{json.dumps(data['resources']['memory_mib'], ensure_ascii=False)}`", "",
        "## Herramientas", "",
        "| Herramienta | Disponible | Versión |", "|---|---|---|",
    ]
    for name, item in data["tools"].items():
        lines.append(f"| {name} | {'sí' if item['available'] else 'no'} | {item['version'].replace('|', '/')} |")
    lines += ["", "## Estado Git", "",
        f"- Árbol limpio: {'sí' if data['git']['working_tree_clean'] else 'no'}",
        f"- Cambios visibles: {len(data['git']['status']['entries'])}",
        f"- Rutas excluidas omitidas: {data['git']['status']['excluded_paths_omitted']}", "",
        "### Cambios locales", ""]
    lines.extend(f"- `{line}`" for line in data["git"]["status"]["entries"])
    if not data["git"]["status"]["entries"]:
        lines.append("- Ninguno visible.")
    lines += ["", "## Remotos", ""]
    lines.extend(f"- {item['name']}: {item.get('url') or item.get('error')}" for item in data["remotes"])
    lines += ["", "## Ramas", "", "```json",
              json.dumps(data["branches"], ensure_ascii=False, indent=2),
              "```", "", "## Relación entre ramas", "", "```json",
              json.dumps(data["branch_relationships"], ensure_ascii=False, indent=2),
              "```", "", "## Últimos commits", "",
              "| Commit | Fecha | Asunto |", "|---|---|---|"]
    lines.extend(f"| {x['commit']} | {x['date']} | {x['subject'].replace('|', '/')} |"
                 for x in data["recent_commits"])
    lines += ["", "## Diferencias dev / pre-contabilidad", "", "```json",
              json.dumps(data["branch_differences"], ensure_ascii=False, indent=2),
              "```", "", "## Estructura de primer nivel", ""]
    lines.extend(f"- {item['name']}" for item in data["repository_tree"]["entries"])
    lines += ["", "### Carpetas requeridas", "",
              "| Ruta | Presente |", "|---|---|"]
    lines.extend(f"| {name} | {'sí' if exists else 'no'} |"
                 for name, exists in data["repository_tree"]["expected_paths"].items())
    lines += ["", "## Criterio de cierre", "",
        "Este informe aporta evidencia para ENV-01 a ENV-09. El Bloque 1 solo puede cerrarse tras revisar que la rama sea la esperada, que el commit esté identificado, que los cambios locales estén explicados y que las referencias necesarias para comparar ramas existan.",
        "Los estados APROBADA de inventario significan que la comprobación se ejecutó; no implican que un entorno o repositorio sin incidencias haya sido certificado.",
        "No se hicieron fetch, pull, push, checkout, commits, instalaciones, consultas PostgreSQL ni operaciones de escritura en bases de datos.", ""]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, json_path


def main():
    if not (ROOT / ".git").exists() and not (ROOT / ".git").is_file():
        print(f"No se detectó repositorio Git: {ROOT}", file=sys.stderr)
        return 2
    data = collect()
    md, js = write_report(data)
    counts = {}
    for row in data["results"]:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    print("BLOQUE 1 TERMINADO")
    print(f"Informe: {md}")
    print(f"JSON: {js}")
    print("Resumen: " + ", ".join(f"{key}={value}" for key, value in sorted(counts.items())))
    if data["branch"] != "pre-contabilidad":
        print("ATENCIÓN: la rama actual no es pre-contabilidad.")
    if data["branch_differences"]["status"] != "APROBADA":
        print("ATENCIÓN: no se pudo completar la comparación de ramas.")
    print("Revisa los informes antes de declarar cerrado el Bloque 1.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
