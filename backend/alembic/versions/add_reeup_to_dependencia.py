"""Add reeup to dependencia

Revision ID: add_reeup_to_dependencia
Revises: add_codigo_to_compra_venta
Create Date: 2026-06-08

"""

from alembic import op
import sqlalchemy as sa


revision = "add_reeup_to_dependencia"
down_revision = "add_codigo_to_compra_venta"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # La revisión inicial 26bae45686ea ya crea dependencia.reeup.
    # Algunas instalaciones también llegan aquí con la columna ausente,
    # por lo que la operación debe ser segura en ambos esquemas.
    columnas = {
        columna["name"]
        for columna in sa.inspect(op.get_bind()).get_columns("dependencia")
    }
    if "reeup" not in columnas:
        op.add_column(
            "dependencia",
            sa.Column("reeup", sa.String(length=15), nullable=True),
        )


def downgrade() -> None:
    # reeup forma parte del esquema base (26bae45686ea). No se elimina aquí:
    # hacerlo rompería el esquema al retroceder esta revisión en instalaciones
    # donde la columna ya existía antes de ejecutar esta migración.
    pass
