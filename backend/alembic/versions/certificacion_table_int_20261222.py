"""Crea la tabla legada certificacion, ausente del historial Alembic.

`add_ajuste_fields` y otras revisiones alteran `certificacion`; la tabla existía
en el esquema legado y debe crearse después de `etapas`.

Revision ID: certificacion_table_int_20261222
Revises: add_servicios_tables
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "certificacion_table_int_20261222"
down_revision: Union[str, None] = "add_servicios_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    if "certificacion" in inspect(conn).get_table_names():
        return
    op.create_table(
        "certificacion",
        sa.Column("id_certificacion", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column("id_etapa", sa.Integer(), nullable=False),
        sa.Column("constructor", sa.Text(), nullable=True),
        sa.Column("inversionista", sa.Text(), nullable=True),
        sa.Column("obra", sa.Text(), nullable=True),
        sa.Column("objeto_obra", sa.Text(), nullable=True),
        sa.Column("actividad", sa.Text(), nullable=True),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("fecha", sa.Date(), nullable=True),
        sa.Column("a_cobrar", sa.Numeric(15, 2), nullable=False),
        sa.Column("impuesto_venta_onat", sa.Numeric(15, 2), nullable=False, server_default="0.00"),
        sa.Column("facturado", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.ForeignKeyConstraint(["id_etapa"], ["etapas.id_etapa"], name="certificacion_id_etapa_fkey", ondelete="CASCADE"),
    )
    op.create_index("idx_certificacion_etapa", "certificacion", ["id_etapa"])


def downgrade() -> None:
    # No destructivo: la tabla puede contener datos en instalaciones existentes.
    pass
