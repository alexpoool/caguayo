"""Regresión del grafo de Alembic, sin conectarse a ninguna base."""
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_merge_mensajeria_uses_only_effective_heads():
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    script = ScriptDirectory.from_config(config)
    merge = script.get_revision("merge_heads_mensajeria")
    parents = set(merge.down_revision)
    assert parents == {
        "renumerar_codigos_etl",
        "rename_comision_gestion",
        "add_liquidacion_referencias",
    }
    assert script.get_heads() == ["reconciliar_heads_dev_pre_2026"]

    def ancestors(revision):
        seen = set()
        pending = [revision]
        while pending:
            node = script.get_revision(pending.pop())
            for link in (node.down_revision, node.dependencies):
                links = (link,) if isinstance(link, str) else (link or ())
                for parent in links:
                    if parent not in seen:
                        seen.add(parent)
                        pending.append(parent)
        return seen

    for parent in parents:
        assert not (ancestors(parent) & (parents - {parent}))
