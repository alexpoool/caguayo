"""Regresión: importar ``src.dto`` en frío no debe disparar el ciclo.

``src/dto/*`` importa la utilidad de redondeo. Si esa utilidad se importa desde
``src.utils``, se ejecuta ``src.utils.__init__`` -> ``auth`` -> ``services`` ->
``repository`` -> ``src.dto`` (parcial) y el import falla. La utilidad vive en
``src.core.rounding`` para evitarlo.
"""

import os
import pathlib
import subprocess
import sys

BACKEND = pathlib.Path(__file__).resolve().parents[1]


def _run_import(module: str) -> subprocess.CompletedProcess:
    env = {
        **os.environ,
        "PYTHONPATH": str(BACKEND),
        "PYTHONDONTWRITEBYTECODE": "1",
        "SECRET_KEY": os.environ.get("SECRET_KEY", "test-secret"),
    }
    return subprocess.run(
        [sys.executable, "-c", f"import {module}"],
        cwd=str(BACKEND),
        env=env,
        capture_output=True,
        text=True,
    )


def test_import_src_dto_en_frio():
    result = _run_import("src.dto")
    assert result.returncode == 0, result.stderr


def test_import_rounding_en_frio():
    result = _run_import("src.core.rounding")
    assert result.returncode == 0, result.stderr


def test_import_utils_decimal_en_frio():
    result = _run_import("src.utils.decimal")
    assert result.returncode == 0, result.stderr
