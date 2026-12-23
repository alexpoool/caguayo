"""P.A.T. y ajustes manuales en nómina.

Revision ID: 20261223_pat
Revises: inventario_stock_origen_fase1
"""
from alembic import op
import sqlalchemy as sa

revision = "20261223_pat"
down_revision = "inventario_stock_origen_fase1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("nomina_empleados", sa.Column("bonificaciones_calculadas", sa.Numeric(12, 2), nullable=False, server_default="0"))
    op.add_column("nomina_empleados", sa.Column("deducciones_calculadas", sa.Numeric(12, 2), nullable=False, server_default="0"))
    op.add_column("nomina_empleados", sa.Column("pat_calculado", sa.Numeric(12, 2), nullable=False, server_default="0"))
    op.add_column("nomina_empleados", sa.Column("pat", sa.Numeric(12, 2), nullable=False, server_default="0"))
    op.add_column("nomina_empleados", sa.Column("bonificaciones_ajustadas", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("nomina_empleados", sa.Column("deducciones_ajustadas", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("nomina_empleados", sa.Column("pat_ajustado", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table(
        "condiciones_extra",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(120), nullable=False, unique=True),
        sa.Column("tarifa_x_hora", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("descripcion", sa.String(500), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("tarifa_x_hora >= 0", name="chk_condicion_extra_tarifa"),
    )
    op.create_table(
        "empleados_condiciones_extra",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("id_empleado", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="CASCADE"), nullable=False),
        sa.Column("id_condicion_extra", sa.Integer(), sa.ForeignKey("condiciones_extra.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_nomina", sa.Integer(), sa.ForeignKey("nomina.id", ondelete="CASCADE"), nullable=False),
        sa.Column("cantidad_horas", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("tarifa_hora_aplicada", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("pago", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.UniqueConstraint("id_empleado", "id_condicion_extra", "id_nomina", name="uq_empleado_condicion_nomina"),
        sa.CheckConstraint("cantidad_horas >= 0", name="chk_emp_condicion_horas"),
        sa.CheckConstraint("tarifa_hora_aplicada >= 0", name="chk_emp_condicion_tarifa"),
        sa.CheckConstraint("pago >= 0", name="chk_emp_condicion_pago"),
    )


def downgrade():
    op.drop_table("empleados_condiciones_extra")
    op.drop_table("condiciones_extra")
    op.drop_column("nomina_empleados", "pat_ajustado")
    op.drop_column("nomina_empleados", "pat_calculado")
    op.drop_column("nomina_empleados", "deducciones_calculadas")
    op.drop_column("nomina_empleados", "bonificaciones_calculadas")
    op.drop_column("nomina_empleados", "deducciones_ajustadas")
    op.drop_column("nomina_empleados", "bonificaciones_ajustadas")
    op.drop_column("nomina_empleados", "pat")
