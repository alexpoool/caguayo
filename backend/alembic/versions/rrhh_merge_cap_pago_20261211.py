"""Une las ramas de migración de Capacitación y Pago por Resultado.

Revision ID: rrhh_merge_cap_pago_20261211
Revises: rrhh_cap_modal_roles, rrhh_pago_resultado_indep
"""
from typing import Sequence, Union

revision: str = "rrhh_merge_cap_pago_20261211"
down_revision: Union[str, Sequence[str], None] = (
    "rrhh_cap_modal_roles",
    "rrhh_pago_resultado_indep",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
