"""rename_existencia_to_stock

Revision ID: cdaa5f831ee2
Revises: add_cuenta_dependencias_table
Create Date: 2026-06-16 12:16:07.821951

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "cdaa5f831ee2"
down_revision: Union[str, None] = "add_cuenta_dependencias_table"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    from sqlalchemy import inspect

    inspector = inspect(conn)
    columns = {c["name"] for c in inspector.get_columns("productos")}

    if "existencia" in columns and "stock" in columns:
        # add_liquidacion_tables creó un stock provisional; existencia
        # es la columna que esta revisión debe convertir en el stock vigente.
        op.drop_column("productos", "stock")
        op.alter_column("productos", "existencia", new_column_name="stock")
    elif "existencia" in columns:
        op.alter_column("productos", "existencia", new_column_name="stock")


def downgrade() -> None:
    conn = op.get_bind()
    from sqlalchemy import inspect

    inspector = inspect(conn)
    columns = {c["name"] for c in inspector.get_columns("productos")}

    if "stock" in columns and "existencia" not in columns:
        op.alter_column("productos", "stock", new_column_name="existencia")
        # Restaurar la columna provisional creada por add_liquidacion_tables.
        op.add_column(
            "productos",
            sa.Column("stock", sa.Integer(), nullable=False, server_default="0"),
        )
