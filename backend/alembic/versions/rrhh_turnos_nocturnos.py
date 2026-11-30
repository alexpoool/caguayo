"""Permite jornadas y turnos que cruzan la medianoche.

Revision ID: rrhh_turnos_nocturnos
Revises: widen_promedio_objetivos
Create Date: 2026-11-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "rrhh_turnos_nocturnos"
down_revision: Union[str, Sequence[str], None] = (
    "add_liquidacion_referencias",
    "rename_comision_gestion",
    "seed_generic_data",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # La salida menor que la entrada representa el día siguiente. La igualdad
    # sigue prohibida por validación de aplicación.
    op.execute("ALTER TABLE asistencia DROP CONSTRAINT IF EXISTS chk_horas_asistencia")
    op.execute("ALTER TABLE asistencia DROP CONSTRAINT IF EXISTS chk_asistencia_horas")
    op.execute("ALTER TABLE empleados DROP CONSTRAINT IF EXISTS chk_horario")
    op.execute("ALTER TABLE empleados DROP CONSTRAINT IF EXISTS chk_empleados_horario")
    op.create_check_constraint(
        "chk_horas_asistencia",
        "asistencia",
        "hora_entrada IS NULL OR hora_salida IS NULL OR hora_salida <> hora_entrada",
    )
    op.create_check_constraint(
        "chk_horario",
        "empleados",
        "horario_inicio IS NULL OR horario_final IS NULL OR horario_final <> horario_inicio",
    )


def downgrade() -> None:
    # El downgrade solo es posible si no existen turnos nocturnos registrados.
    op.drop_constraint("chk_horas_asistencia", "asistencia", type_="check")
    op.drop_constraint("chk_horario", "empleados", type_="check")
    op.create_check_constraint(
        "chk_horas_asistencia",
        "asistencia",
        "hora_entrada IS NULL OR hora_salida IS NULL OR hora_salida > hora_entrada",
    )
    op.create_check_constraint(
        "chk_horario",
        "empleados",
        "horario_inicio IS NULL OR horario_final IS NULL OR horario_final > horario_inicio",
    )
