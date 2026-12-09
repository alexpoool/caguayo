"""Permite jornadas y turnos que cruzan la medianoche.

Revision ID: rrhh_turnos_nocturnos
Revises: add_tipo_cuenta_catalog
Create Date: 2026-12-09
"""

from typing import Sequence, Union

from alembic import op


revision: str = "rrhh_turnos_nocturnos"
down_revision: Union[str, Sequence[str], None] = "add_tipo_cuenta_catalog"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # La salida anterior a la entrada representa el día siguiente.
    # Solo se prohíbe que ambas horas sean exactamente iguales.
    op.drop_constraint("chk_asistencia_horas", "asistencia", type_="check")
    op.create_check_constraint(
        "chk_asistencia_horas",
        "asistencia",
        "hora_entrada IS NULL OR hora_salida IS NULL OR hora_salida <> hora_entrada",
    )
    op.drop_constraint("chk_empleados_horario", "empleados", type_="check")
    op.create_check_constraint(
        "chk_empleados_horario",
        "empleados",
        "horario_inicio IS NULL OR horario_final IS NULL OR horario_final <> horario_inicio",
    )


def downgrade() -> None:
    # Rechaza el downgrade si existen turnos nocturnos que la regla antigua
    # no podía representar. No se eliminan ni alteran registros automáticamente.
    op.drop_constraint("chk_asistencia_horas", "asistencia", type_="check")
    op.create_check_constraint(
        "chk_asistencia_horas",
        "asistencia",
        "hora_entrada IS NULL OR hora_salida IS NULL OR hora_salida > hora_entrada",
    )
    op.drop_constraint("chk_empleados_horario", "empleados", type_="check")
    op.create_check_constraint(
        "chk_empleados_horario",
        "empleados",
        "horario_inicio IS NULL OR horario_final IS NULL OR horario_final > horario_inicio",
    )
