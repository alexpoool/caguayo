"""Registra devoluciones y entregas de pagos con trazabilidad.

Revision ID: devoluciones_pagos_20261218
Revises: unificar_pagos_clientes_20261218
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "devoluciones_pagos_20261218"
down_revision: Union[str, Sequence[str], None] = "unificar_pagos_clientes_20261218"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "devolucion_pago",
        sa.Column("id_devolucion", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_pago", sa.Integer(), sa.ForeignKey("pago.id_pago", ondelete="RESTRICT"), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False, server_default="PARCIAL"),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("monto", sa.Numeric(15, 2), nullable=False),
        sa.Column("razon", sa.Text(), nullable=False),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("monto > 0", name="ck_devolucion_pago_monto_positivo"),
    )
    op.create_index("idx_devolucion_pago_pago", "devolucion_pago", ["id_pago"])
    op.create_table(
        "reversion_distribucion_pago",
        sa.Column("id_reversion", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_devolucion", sa.Integer(), sa.ForeignKey("devolucion_pago.id_devolucion", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_distribucion", sa.Integer(), sa.ForeignKey("distribucion_pago.id_distribucion", ondelete="RESTRICT"), nullable=False),
        sa.Column("monto_revertido", sa.Numeric(15, 2), nullable=False),
        sa.CheckConstraint("monto_revertido > 0", name="ck_reversion_pago_monto_positivo"),
        sa.UniqueConstraint("id_devolucion", "id_distribucion", name="uq_reversion_devolucion_distribucion"),
    )
    op.create_index("idx_reversion_distribucion", "reversion_distribucion_pago", ["id_distribucion"])
    op.create_table(
        "entrega_devolucion",
        sa.Column("id_entrega", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_devolucion", sa.Integer(), sa.ForeignKey("devolucion_pago.id_devolucion", ondelete="RESTRICT"), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("monto", sa.Numeric(15, 2), nullable=False),
        sa.Column("tipo_pago", sa.String(50), nullable=False, server_default="TRANSFERENCIA"),
        sa.Column("referencia", sa.String(100), nullable=True),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("monto > 0", name="ck_entrega_devolucion_monto_positivo"),
    )
    op.create_index("idx_entrega_devolucion_devolucion", "entrega_devolucion", ["id_devolucion"])
    op.execute("""
        INSERT INTO funcionalidad (nombre)
        VALUES ('pagos_devolver'), ('pagos_anular')
        ON CONFLICT (nombre) DO NOTHING
    """)


def downgrade() -> None:
    op.drop_index("idx_entrega_devolucion_devolucion", table_name="entrega_devolucion")
    op.drop_table("entrega_devolucion")
    op.drop_index("idx_reversion_distribucion", table_name="reversion_distribucion_pago")
    op.drop_table("reversion_distribucion_pago")
    op.drop_index("idx_devolucion_pago_pago", table_name="devolucion_pago")
    op.drop_table("devolucion_pago")
