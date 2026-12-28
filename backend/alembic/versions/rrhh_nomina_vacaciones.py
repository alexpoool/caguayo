"""Crear cabecera y detalle independientes para nómina de vacaciones.

Revision ID: rrhh_nomina_vacaciones
Revises: rrhh_turnos_nocturnos
"""
from alembic import op
import sqlalchemy as sa

revision = "rrhh_nomina_vacaciones"
down_revision = "rrhh_turnos_nocturnos"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "nomina_vacaciones",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("descripcion", sa.String(200), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column(
            "moneda_id", sa.Integer(),
            sa.ForeignKey("moneda.id_moneda", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "metodo_pago_id", sa.Integer(),
            sa.ForeignKey("tipos_pago.id_tipo_pago", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("tasa", sa.Numeric(12, 2), nullable=False, server_default="1.00"),
        sa.Column("porcentaje_impuesto", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("estado", sa.String(20), nullable=False, server_default="pre_nomina"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("tasa >= 0", name="chk_nomina_vacaciones_tasa"),
        sa.CheckConstraint(
            "porcentaje_impuesto >= 0 AND porcentaje_impuesto <= 100",
            name="chk_nomina_vacaciones_porcentaje",
        ),
        sa.CheckConstraint(
            "estado IN ('pre_nomina','nomina','anulada')",
            name="chk_nomina_vacaciones_estado",
        ),
    )
    op.create_table(
        "nomina_vacaciones_empleados",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "id_nomina_vacaciones", sa.Integer(),
            sa.ForeignKey("nomina_vacaciones.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "id_empleado", sa.Integer(),
            sa.ForeignKey("empleados.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("dias_disponibles", sa.Numeric(12, 4), nullable=False, server_default="0"),
        sa.Column("salario_disponible", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("dias_consumidos", sa.Numeric(12, 4), nullable=False, server_default="0"),
        sa.Column("salario_consumido", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("bonificaciones", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("deducciones", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("pat", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("devengado", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("impuesto", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("salario_neto", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("neto_a_cobrar", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("bonificaciones_ajustadas", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("deducciones_ajustadas", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("pat_ajustado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fecha_pago", sa.Date(), nullable=True),
        sa.Column("monto", sa.Numeric(12, 2), nullable=True),
        sa.Column(
            "metodo_id", sa.Integer(),
            sa.ForeignKey("tipos_pago.id_tipo_pago", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("referencia", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("id_nomina_vacaciones", "id_empleado", name="uq_nomina_vacaciones_empleado"),
        sa.CheckConstraint("dias_disponibles >= 0", name="chk_nom_vac_dias_disponibles"),
        sa.CheckConstraint("salario_disponible >= 0", name="chk_nom_vac_salario_disponible"),
        sa.CheckConstraint("dias_consumidos >= 0", name="chk_nom_vac_dias_consumidos"),
        sa.CheckConstraint("dias_consumidos <= dias_disponibles", name="chk_nom_vac_dias_consumidos_disponibles"),
        sa.CheckConstraint("salario_consumido >= 0", name="chk_nom_vac_salario_consumido"),
        sa.CheckConstraint("salario_consumido <= salario_disponible", name="chk_nom_vac_salario_consumido_disponible"),
        sa.CheckConstraint("bonificaciones >= 0", name="chk_nom_vac_bonificaciones"),
        sa.CheckConstraint("deducciones >= 0", name="chk_nom_vac_deducciones"),
        sa.CheckConstraint("pat >= 0", name="chk_nom_vac_pat"),
        sa.CheckConstraint("devengado >= 0", name="chk_nom_vac_devengado"),
        sa.CheckConstraint("impuesto >= 0", name="chk_nom_vac_impuesto"),
        sa.CheckConstraint("neto_a_cobrar >= 0", name="chk_nom_vac_neto"),
        sa.CheckConstraint("monto IS NULL OR monto > 0", name="chk_nom_vac_monto"),
    )
    op.create_table(
        "nomina_vacaciones_condiciones_extra",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_nomina_vacaciones", sa.Integer(), sa.ForeignKey("nomina_vacaciones.id", ondelete="CASCADE"), nullable=False),
        sa.Column("id_empleado", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="CASCADE"), nullable=False),
        sa.Column("id_condicion_extra", sa.Integer(), sa.ForeignKey("condiciones_extra.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("cantidad_horas", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("tarifa_hora_aplicada", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("pago", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.UniqueConstraint("id_nomina_vacaciones", "id_empleado", "id_condicion_extra", name="uq_nom_vac_condicion_empleado"),
        sa.CheckConstraint("cantidad_horas >= 0", name="chk_nom_vac_cond_horas"),
        sa.CheckConstraint("tarifa_hora_aplicada >= 0", name="chk_nom_vac_cond_tarifa"),
        sa.CheckConstraint("pago >= 0", name="chk_nom_vac_cond_pago"),
    )


def downgrade() -> None:
    op.drop_table("nomina_vacaciones_condiciones_extra")
    op.drop_table("nomina_vacaciones_empleados")
    op.drop_table("nomina_vacaciones")
