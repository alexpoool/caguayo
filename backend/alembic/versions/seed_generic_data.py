"""seed generic catalog data

La carga de catálogos genéricos se separó de la cadena Alembic y vive en
``src/database/catalog_seed.py``. Esta revisión se conserva como no-op para no
reescribir la historia ni romper el grafo.

Revision ID: seed_generic_data
Revises: merge_cuentas_and_estadoventa
Create Date: 2026-08-26

"""

from typing import Sequence, Union


revision: str = "seed_generic_data"
down_revision: Union[str, None] = "merge_cuentas_and_estadoventa"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Los catálogos se inicializan con ``python -m scripts.init_catalogs``."""


def downgrade() -> None:
    """No elimina catálogos: ya no son propiedad de esta migración."""
