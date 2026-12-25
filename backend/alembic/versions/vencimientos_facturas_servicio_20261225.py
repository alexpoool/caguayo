"""Configura vencimientos y plazos de pago para facturas de servicios.

Revision ID: vencimientos_facturas_servicio_20261225
Revises: merge_factura_versiones_reconciliar_20261224
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "vencimientos_facturas_servicio_20261225"
down_revision: Union[str, Sequence[str], None] = "merge_factura_versiones_reconciliar_20261224"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "clientes",
        sa.Column("plazo_pago_dias", sa.Integer(), nullable=True),
    )
    op.add_column(
        "factura_servicio",
        sa.Column("fecha_vencimiento", sa.Date(), nullable=True),
    )
    op.add_column(
        "factura_servicio",
        sa.Column("plazo_pago_dias", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "ck_clientes_plazo_pago_positivo",
        "clientes",
        "plazo_pago_dias IS NULL OR plazo_pago_dias > 0",
    )
    op.create_check_constraint(
        "ck_factura_servicio_plazo_pago_positivo",
        "factura_servicio",
        "plazo_pago_dias IS NULL OR plazo_pago_dias > 0",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_factura_servicio_plazo_pago_positivo",
        "factura_servicio",
        type_="check",
    )
    op.drop_constraint(
        "ck_clientes_plazo_pago_positivo",
        "clientes",
        type_="check",
    )
    op.drop_column("factura_servicio", "plazo_pago_dias")
    op.drop_column("factura_servicio", "fecha_vencimiento")
    op.drop_column("clientes", "plazo_pago_dias")
