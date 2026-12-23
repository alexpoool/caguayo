"""Una sola cabeza de Alembic.

La última migración funcional debe ser la única cabeza de Alembic.
"""

import ast
import pathlib

VERSIONS = pathlib.Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _leer_revisiones():
    revisiones = {}
    for path in VERSIONS.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        revision = down = None
        for node in tree.body:
            if isinstance(node, ast.AnnAssign) and isinstance(
                node.target, ast.Name
            ) and node.value is not None:
                if node.target.id == "revision":
                    revision = ast.literal_eval(node.value)
                elif node.target.id == "down_revision":
                    down = ast.literal_eval(node.value)
            elif (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
            ):
                if node.targets[0].id == "revision":
                    revision = ast.literal_eval(node.value)
                elif node.targets[0].id == "down_revision":
                    down = ast.literal_eval(node.value)
        if revision:
            revisiones[revision] = down
    return revisiones


def _cabezas(revisiones):
    hijos = set()
    for down in revisiones.values():
        if down is None:
            continue
        for padre in down if isinstance(down, tuple) else (down,):
            hijos.add(padre)
    return sorted(rev for rev in revisiones if rev not in hijos)


def test_hay_una_sola_cabeza():
    cabezas = _cabezas(_leer_revisiones())
    assert cabezas == ["reconciliar_heads_dev_pre_2026"], f"cabezas: {cabezas}"
