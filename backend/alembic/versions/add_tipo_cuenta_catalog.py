"""Crea el catálogo de tipos de cuenta y lo relaciona con ambas tablas bancarias.

Revision ID: add_tipo_cuenta_catalog
Revises: dup_moneda_simbolo_20261202
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "add_tipo_cuenta_catalog"
down_revision: Union[str, Sequence[str], None] = "dup_moneda_simbolo_20261202"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tipo_cuenta",
        sa.Column("id_tipo_cuenta", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("descripcion", sa.String(), nullable=True),
        sa.UniqueConstraint("nombre", name="uq_tipo_cuenta_nombre"),
    )
    op.create_index("ix_tipo_cuenta_nombre", "tipo_cuenta", ["nombre"], unique=False)
    op.add_column("cuenta", sa.Column("id_tipo_cuenta", sa.Integer(), nullable=True))
    op.add_column("cuenta_dependencias", sa.Column("id_tipo_cuenta", sa.Integer(), nullable=True))
    op.create_index("ix_cuenta_id_tipo_cuenta", "cuenta", ["id_tipo_cuenta"])
    op.create_index("ix_cuenta_dependencias_id_tipo_cuenta", "cuenta_dependencias", ["id_tipo_cuenta"])
    op.create_foreign_key("fk_cuenta_tipo_cuenta", "cuenta", "tipo_cuenta", ["id_tipo_cuenta"], ["id_tipo_cuenta"], ondelete="RESTRICT")
    op.create_foreign_key("fk_cuenta_dependencias_tipo_cuenta", "cuenta_dependencias", "tipo_cuenta", ["id_tipo_cuenta"], ["id_tipo_cuenta"], ondelete="RESTRICT")


def downgrade() -> None:
    op.drop_constraint("fk_cuenta_dependencias_tipo_cuenta", "cuenta_dependencias", type_="foreignkey")
    op.drop_constraint("fk_cuenta_tipo_cuenta", "cuenta", type_="foreignkey")
    op.drop_index("ix_cuenta_dependencias_id_tipo_cuenta", table_name="cuenta_dependencias")
    op.drop_index("ix_cuenta_id_tipo_cuenta", table_name="cuenta")
    op.drop_column("cuenta_dependencias", "id_tipo_cuenta")
    op.drop_column("cuenta", "id_tipo_cuenta")
    op.drop_index("ix_tipo_cuenta_nombre", table_name="tipo_cuenta")
    op.drop_table("tipo_cuenta")
