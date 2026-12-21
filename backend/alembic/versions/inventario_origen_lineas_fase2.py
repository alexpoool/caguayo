"""Add explicit stock origin and physical dependency to purchase/sale lines.

Revision ID: inventario_origen_lineas_fase2
Revises: inventario_stock_origen_fase1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "inventario_origen_lineas_fase2"
down_revision: Union[str, None] = "inventario_stock_origen_fase1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for table in ("detalle_compras", "detalle_ventas"):
        op.add_column(table, sa.Column("id_dependencia", sa.Integer(), nullable=True))
        op.add_column(
            table,
            sa.Column("id_anexo", sa.Integer(), nullable=False, server_default=sa.text("1")),
        )
        op.add_column(table, sa.Column("id_item_anexo", sa.Integer(), nullable=True))
        op.create_foreign_key(
            f"fk_{table}_dependencia", table, "dependencia",
            ["id_dependencia"], ["id_dependencia"], ondelete="RESTRICT",
        )
        op.create_foreign_key(
            f"fk_{table}_anexo", table, "anexo",
            ["id_anexo"], ["id_anexo"], ondelete="RESTRICT",
        )
        op.create_index(
            f"ix_{table}_origen_dependencia", table,
            ["id_anexo", "id_item_anexo", "id_dependencia"],
        )


def downgrade() -> None:
    for table in ("detalle_ventas", "detalle_compras"):
        op.drop_index(f"ix_{table}_origen_dependencia", table_name=table)
        op.drop_constraint(f"fk_{table}_anexo", table, type_="foreignkey")
        op.drop_constraint(f"fk_{table}_dependencia", table, type_="foreignkey")
        op.drop_column(table, "id_item_anexo")
        op.drop_column(table, "id_anexo")
        op.drop_column(table, "id_dependencia")
