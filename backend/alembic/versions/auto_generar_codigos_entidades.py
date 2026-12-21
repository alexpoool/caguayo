"""Agregar campo codigo a convenio, suplemento, venta_efectivo y renombrar contrato.codigo_convenio -> codigo"""

from alembic import op
import sqlalchemy as sa


revision = "auto_generar_codigos_entidades"
down_revision = "link_productos_item_anexo"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # convenio.codigo ya fue creado por la revisión 86f8e8848cf1_add_codigo_to_convenio.
    op.add_column(
        "suplemento", sa.Column("codigo", sa.String(length=50), nullable=True)
    )
    op.add_column(
        "venta_efectivo", sa.Column("codigo", sa.String(length=50), nullable=True)
    )

    columnas_contrato = {
        columna["name"] for columna in sa.inspect(op.get_bind()).get_columns("contrato")
    }
    if "codigo_convenio" in columnas_contrato and "codigo" not in columnas_contrato:
        op.alter_column("contrato", "codigo_convenio", new_column_name="codigo")
    elif "codigo" not in columnas_contrato:
        # El esquema creado por 26bae45686ea no contiene codigo_convenio.
        op.add_column("contrato", sa.Column("codigo", sa.String(length=50), nullable=True))


def downgrade() -> None:
    columnas_contrato = {
        columna["name"] for columna in sa.inspect(op.get_bind()).get_columns("contrato")
    }
    if "codigo" in columnas_contrato:
        op.drop_column("contrato", "codigo")
    op.drop_column("venta_efectivo", "codigo")
    op.drop_column("suplemento", "codigo")
    # convenio.codigo pertenece a la revisión 86f8e8848cf1 y se elimina allí.
