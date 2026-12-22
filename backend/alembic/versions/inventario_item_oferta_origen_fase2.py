"""Persist the selected commercial stock origin on store-offer lines.

Revision ID: inventario_item_oferta_origen_fase2
Revises: inventario_origen_fk_fase2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "inventario_item_oferta_origen_fase2"
down_revision: Union[str, None] = "inventario_origen_fk_fase2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "item_oferta_tienda",
        sa.Column("id_item_anexo", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_item_oferta_tienda_item_anexo",
        "item_oferta_tienda",
        "item_anexo",
        ["id_item_anexo"],
        ["id_item_anexo"],
        ondelete="RESTRICT",
    )
    op.create_index(
        "ix_item_oferta_tienda_item_anexo",
        "item_oferta_tienda",
        ["id_item_anexo"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_item_oferta_tienda_item_anexo",
        table_name="item_oferta_tienda",
    )
    op.drop_constraint(
        "fk_item_oferta_tienda_item_anexo",
        "item_oferta_tienda",
        type_="foreignkey",
    )
    op.drop_column("item_oferta_tienda", "id_item_anexo")
