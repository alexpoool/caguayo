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
    # Los nombres difieren entre la migración inicial y los modelos actuales.
    # Se eliminan ambas variantes para que la migración sea segura en ambos
    # esquemas; después se deja una sola restricción alineada con los modelos.
    op.execute("ALTER TABLE asistencia DROP CONSTRAINT IF EXISTS chk_horas_asistencia")
    op.execute("ALTER TABLE asistencia DROP CONSTRAINT IF EXISTS chk_asistencia_horas")
    op.execute("ALTER TABLE empleados DROP CONSTRAINT IF EXISTS chk_horario")
    op.execute("ALTER TABLE empleados DROP CONSTRAINT IF EXISTS chk_empleados_horario")

    op.create_check_constraint(
        "chk_asistencia_horas",
        "asistencia",
        "hora_entrada IS NULL OR hora_salida IS NULL OR hora_salida <> hora_entrada",
    )
    op.create_check_constraint(
        "chk_empleados_horario",
        "empleados",
        "horario_inicio IS NULL OR horario_final IS NULL OR horario_final <> horario_inicio",
    )


def downgrade() -> None:
    # La regla antigua no admite turnos nocturnos. Si existen, PostgreSQL
    # rechazará la recreación de los CHECK y la transacción revertirá el cambio.
    op.drop_constraint("chk_asistencia_horas", "asistencia", type_="check")
    op.drop_constraint("chk_empleados_horario", "empleados", type_="check")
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
