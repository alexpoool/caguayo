"""Metadatos de evaluación local; no importa configuración del ERP."""
import hashlib
import os
import platform
import subprocess
from pathlib import Path


def model_file_metadata(path: Path) -> dict:
    path = path.resolve(strict=True)
    if path.suffix.lower() != ".gguf" or not path.is_file():
        raise ValueError("Se requiere un archivo GGUF.")
    with path.open("rb") as file:
        before = os.fstat(file.fileno())
        if file.read(4) != b"GGUF":
            raise ValueError("Cabecera GGUF inválida.")
        file.seek(0)
        digest = hashlib.file_digest(file, "sha256").hexdigest()
        after = os.fstat(file.fileno())
    if fingerprint(before) != fingerprint(after) or fingerprint(after) != fingerprint(path.stat()):
        raise ValueError("El GGUF cambió durante el cálculo del hash.")
    return {"filename": path.name, "sha256": digest, "size_bytes": after.st_size}


def fingerprint(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def server_metadata(pid: int, model_file: Path, *, proc_root=Path("/proc")) -> dict:
    """Comprobar el proceso lanzado por scripts/llm.sh, no la memoria del modelo."""
    if type(pid) is not int or pid <= 1:
        raise ValueError("PID de llama-server inválido.")
    proc = proc_root / str(pid)
    if (proc / "comm").read_text().strip() != "llama-server":
        raise ValueError("El PID no pertenece a llama-server.")
    raw = (proc / "stat").read_text()
    start_ticks = int(raw[raw.rindex(")") + 2:].split()[19])
    argv = os.fsdecode((proc / "cmdline").read_bytes()).rstrip("\0").split("\0")

    def flag(name):
        if argv.count(name) != 1:
            raise ValueError("Use el lanzador scripts/llm.sh sin argumentos duplicados.")
        return argv[argv.index(name) + 1]

    configured = Path(flag("--model"))
    if not configured.is_absolute() or configured.resolve(strict=True) != model_file.resolve(strict=True):
        raise ValueError("El GGUF indicado no coincide con el argumento del servidor.")
    if (flag("--alias"), flag("--host"), flag("--port"), flag("--parallel"), flag("--n-gpu-layers")) != (
        "local-model", "127.0.0.1", "8080", "1", "0",
    ):
        raise ValueError("Se requiere el perfil CPU local de scripts/llm.sh.")
    threads, context = int(flag("--threads")), int(flag("--ctx-size"))
    if not 1 <= threads <= 4 or context not in (1024, 2048, 4096):
        raise ValueError("Configuración de inferencia no soportada.")
    return {"pid": pid, "start_ticks": start_ticks, "threads": threads,
            "context_size": context, "parallel": 1, "gpu_layers": 0}


def git_metadata(repo: Path) -> dict:
    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(repo), *args], stderr=subprocess.DEVNULL,
            text=True, timeout=5,
        ).strip()

    try:
        return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty": None}


def host_metadata() -> dict:
    return {"architecture": platform.machine(), "kernel": platform.release(),
            "logical_cpus": os.cpu_count(), "python": platform.python_version()}


def tracked_metadata(model_file: Path, server_pid: int, server_version: str) -> dict:
    if not server_version.strip():
        raise ValueError("Declare la versión/commit de llama.cpp.")
    before = server_metadata(server_pid, model_file)
    gguf = model_file_metadata(model_file)
    after = server_metadata(server_pid, model_file)
    if before != after:
        raise ValueError("El proceso cambió mientras se calculaba el hash.")
    return {"gguf": gguf, "server": after, "declared_server_version": server_version,
            "identity_scope": "argv_and_file_hash_not_loaded_weights"}
