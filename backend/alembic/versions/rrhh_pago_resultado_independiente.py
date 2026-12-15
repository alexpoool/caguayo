"""Desvincula Pago por Resultado de Nómina y conserva la referencia histórica.

Revision ID: rrhh_pago_resultado_indep
Revises: rrhh_empleados_contratos_fase1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_pago_resultado_indep"
down_revision: Union[str, Sequence[str], None] = "rrhh_empleados_contratos_fase1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Se conserva nomina_id como dato legado para no perder trazabilidad de
    # lotes creados antes de esta migración. Ya no es FK ni participa en reglas.
    inspector = sa.inspect(op.get_bind())
    unique_names = {
        item.get("name") for item in inspector.get_unique_constraints("pago_x_resultado")
    }
    foreign_key_names = {
        item.get("name") for item in inspector.get_foreign_keys("pago_x_resultado")
    }
    with op.batch_alter_table("pago_x_resultado") as batch:
        if "uq_pago_resultado_nomina" in unique_names:
            batch.drop_constraint("uq_pago_resultado_nomina", type_="unique")
        if "fk_pago_resultado_nomina" in foreign_key_names:
            batch.drop_constraint("fk_pago_resultado_nomina", type_="foreignkey")


def downgrade() -> None:
    # La relación solo puede restaurarse si los valores históricos siguen
    # apuntando a nóminas existentes y no hay duplicados.
    with op.batch_alter_table("pago_x_resultado") as batch:
        batch.create_foreign_key(
            "fk_pago_resultado_nomina",
            "nomina",
            ["nomina_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch.create_unique_constraint(
            "uq_pago_resultado_nomina",
            ["nomina_id"],
        )
