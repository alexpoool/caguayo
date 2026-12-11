"""Añade Autosuperación y roles a instructores de convocatorias."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "rrhh_cap_modal_roles"
down_revision: Union[str, Sequence[str], None] = "rrhh_capacitacion_fase2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("rrhh_convocatorias") as batch:
        batch.create_check_constraint(
            "ck_rrhh_convocatoria_modalidad",
            "modalidad IN ('PRESENCIAL','DISTANCIA','MIXTA','AUTOSUPERACION')",
        )
    with op.batch_alter_table("rrhh_convocatorias_instructores") as batch:
        batch.add_column(sa.Column(
            "tipo_instructor", sa.String(20), nullable=False,
            server_default="INSTRUCTOR",
        ))
        batch.drop_constraint("uq_rrhh_conv_instructor", type_="unique")
        batch.create_unique_constraint(
            "uq_rrhh_conv_instructor_tipo",
            ["convocatoria_id", "instructor_id", "tipo_instructor"],
        )
        batch.create_check_constraint(
            "ck_rrhh_conv_instructor_rol",
            "tipo_instructor IN ('COORDINADOR','EVALUADOR','INSTRUCTOR')",
        )
        batch.alter_column("tipo_instructor", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("rrhh_convocatorias_instructores") as batch:
        batch.drop_constraint("ck_rrhh_conv_instructor_rol", type_="check")
        batch.drop_constraint("uq_rrhh_conv_instructor_tipo", type_="unique")
        batch.create_unique_constraint(
            "uq_rrhh_conv_instructor", ["convocatoria_id", "instructor_id"]
        )
        batch.drop_column("tipo_instructor")
    with op.batch_alter_table("rrhh_convocatorias") as batch:
        batch.drop_constraint("ck_rrhh_convocatoria_modalidad", type_="check")
