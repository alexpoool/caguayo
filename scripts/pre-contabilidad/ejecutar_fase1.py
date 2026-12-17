#!/usr/bin/env python3
"""
Preparador seguro de la auditoría dirigida de Fase 1 (Caguayo).
No modifica código, pruebas, configuración ni bases de datos.
Recopila metadatos y añade una entrada al informe. Las pruebas dinámicas
deben ser realizadas por OpenCode siguiendo el protocolo.
"""
from __future__ import annotations
import datetime as dt
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "docs/pre-contabilidad/PRUEBAS_DIRIGIDAS_PAGOS_Y_ESQUEMA.md"
REPORT = ROOT / "docs/pre-contabilidad/RESULTADOS_DE_LA_PRUEBA_FASE_1.md"
EXPECTED_BRANCH = "pre-contabilidad"
TEST_IDS = (
    [f"A-{i:02d}" for i in range(1, 3)]
    + [f"B-{i:02d}" for i in range(1, 12)]
    + [f"C-{i:02d}" for i in range(1, 8)]
    + ["D-01"]
)

def git(*args: str) -> str:
    result = subprocess.run(["git", *args], cwd=ROOT, text=True,
                            capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} falló")
    return result.stdout.strip()

def command_version(command: str) -> str:
    executable = shutil.which(command)
    if not executable:
        return "no disponible"
    try:
        result = subprocess.run([executable, "--version"], cwd=ROOT,
                                text=True, capture_output=True, timeout=8,
                                check=False)
        output = (result.stdout or result.stderr).strip().splitlines()
        return output[0][:180] if output else f"disponible (código {result.returncode})"
    except Exception as exc:
        return f"disponible; versión no consultada ({type(exc).__name__})"

def main() -> int:
    if not (ROOT / ".git").exists() and not (ROOT / ".git").is_file():
        print(f"ERROR: no se reconoce la raíz Git: {ROOT}", file=sys.stderr)
        return 2
    if not PROTOCOL.is_file() or not REPORT.is_file():
        print("ERROR: faltan el protocolo o el informe de Fase 1.", file=sys.stderr)
        return 2
    branch = git("branch", "--show-current")
    if branch != EXPECTED_BRANCH:
        print(f"ABORTADO: rama actual '{branch}', se requiere "
              f"'{EXPECTED_BRANCH}'. No se modificó ningún archivo.", file=sys.stderr)
        return 3

    head = git("rev-parse", "HEAD")
    status = git("status", "--short")
    timestamp = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    env = [
        ("Python", sys.version.split()[0]),
        ("Sistema", platform.platform()),
        ("Arquitectura", platform.machine()),
        ("Git", command_version("git")),
        ("OpenCode", command_version("opencode")),
        ("Cliente PostgreSQL", command_version("psql")),
        ("pytest", "disponible" if shutil.which("pytest") else "no disponible"),
        ("Alembic", "disponible" if shutil.which("alembic") else "no disponible"),
    ]

    lines = [
        "",
        "## Preparación automatizada de ejecución — " + timestamp,
        "",
        "> Este registro corresponde únicamente al preflight. No representa "
        "la ejecución ni aprobación de las pruebas A/B/C/D.",
        "",
        f"- **Fecha y hora:** {timestamp}",
        f"- **Rama:** {branch}",
        f"- **HEAD:** {head}",
        f"- **Árbol de trabajo:** {'con cambios locales (no se modificaron)' if status else 'limpio'}",
        "- **Protocolo:** docs/pre-contabilidad/PRUEBAS_DIRIGIDAS_PAGOS_Y_ESQUEMA.md",
        "- **Resultado:** preflight completado; pruebas dinámicas no ejecutadas.",
        "",
        "### Entorno detectado",
        "",
        "| Elemento | Resultado |",
        "|---|---|",
    ]
    lines.extend(f"| {name} | {value.replace('|', chr(92) + '|')} |" for name, value in env)
    lines += [
        "",
        "### Estado de las pruebas dirigidas",
        "",
        "| ID | Estado | Motivo |",
        "|---|---|---|",
    ]
    lines.extend(
        f"| {test_id} | NO EJECUTADA | El preparador no ejecuta pruebas del ERP; "
        "requiere ejecución y evidencia por OpenCode conforme al protocolo. |"
        for test_id in TEST_IDS
    )
    lines += [
        "",
        "### Salvaguardas y siguiente acción",
        "",
        "- No ejecutó código de producción ni pruebas automatizadas.",
        "- No abrió conexiones PostgreSQL, no ejecutó migraciones ni escribió en bases de datos.",
        "- No inspeccionó componentes funcionales; RRHH, liquidaciones y personas permanecen fuera del alcance.",
        "- No modificó código, pruebas, configuración ni migraciones.",
        "- No realizó commit, push ni merge.",
        "- Antes de ejecutar pruebas dinámicas, OpenCode debe leer íntegramente el protocolo, inspeccionar los mecanismos de pruebas sin entrar en componentes excluidos y demostrar el aislamiento de una base desechable.",
        "- OpenCode debe sustituir estos estados solo con resultados observados y evidencia reproducible; nunca convertir automáticamente NO EJECUTADA en APROBADA.",
        "- La Fase 1 permanece abierta.",
        "",
    ]
    with REPORT.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print("Preflight registrado correctamente.")
    print(f"Repositorio: {ROOT}")
    print(f"Rama: {branch}")
    print(f"HEAD: {head}")
    print(f"Informe actualizado: {REPORT.relative_to(ROOT)}")
    print(f"Pruebas identificadas: {len(TEST_IDS)} (todas quedan NO EJECUTADA)")
    print("Siguiente paso: abre OpenCode en la raíz del repositorio y pídele que")
    print("ejecute el protocolo dirigido usando el preflight como referencia.")
    print("No se ejecutó ninguna prueba funcional ni se cerró la Fase 1.")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
