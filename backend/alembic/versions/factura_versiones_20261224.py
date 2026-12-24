"""Versionado completo e inmutable de facturas y prefacturas.

Revision ID: factura_versiones_20261224
Revises: facturacion_servicios_documental_v1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "factura_versiones_20261224"
down_revision: Union[str, Sequence[str], None] = "facturacion_servicios_documental_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "factura_version",
        sa.Column("id_factura_version", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("entidad_tipo", sa.String(40), nullable=False),
        sa.Column("entidad_id", sa.Integer(), nullable=False),
        sa.Column("numero_version", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("usuarios.id_usuario"), nullable=True),
        sa.Column("tipo_evento", sa.String(60), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "entidad_tipo", "entidad_id", "numero_version",
            name="uq_factura_version_documento_numero",
        ),
    )
    op.create_index(
        "idx_factura_version_documento", "factura_version",
        ["entidad_tipo", "entidad_id", "numero_version"],
    )
    op.execute("""
        CREATE TRIGGER trg_factura_version_append_only
        BEFORE UPDATE OR DELETE ON factura_version
        FOR EACH ROW EXECUTE FUNCTION impedir_mutacion_historial_documental()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_factura_version_append_only ON factura_version")
    op.drop_index("idx_factura_version_documento", table_name="factura_version")
    op.drop_table("factura_version")
