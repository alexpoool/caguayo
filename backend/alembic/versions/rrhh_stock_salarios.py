"""Separar días de vacaciones acumulados y salario acumulado por nómina.

Revision ID: rrhh_stock_salarios
Revises: rrhh_stock_vacaciones
"""
from alembic import op
import sqlalchemy as sa


revision = "rrhh_stock_salarios"
down_revision = "rrhh_stock_vacaciones"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        "chk_stock_vacaciones_dias", "stock_vacaciones", type_="check"
    )
    op.drop_constraint(
        "chk_stock_vacaciones_valor", "stock_vacaciones", type_="check"
    )
    op.drop_column("stock_vacaciones", "dias")
    op.drop_column("stock_vacaciones", "valor")
    op.add_column(
        "stock_vacaciones",
        sa.Column("dias_acumulados", sa.Numeric(12, 4), nullable=False, server_default="0"),
    )
    op.execute(
        sa.text(
            """
            UPDATE stock_vacaciones AS sv
            SET dias_acumulados = ROUND(ne.dias_trabajados * 0.0909, 4)
            FROM nomina_empleados AS ne
            WHERE ne.nomina_id = sv.id_nomina
              AND ne.empleados_id = sv.id_empleado
            """
        )
    )
    op.alter_column("stock_vacaciones", "dias_acumulados", server_default=None)
    op.create_check_constraint(
        "chk_stock_vacaciones_dias_acumulados",
        "stock_vacaciones",
        "dias_acumulados >= 0",
    )
    op.create_table(
        "stock_salarios",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_empleado", sa.Integer(), sa.ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_nomina", sa.Integer(), sa.ForeignKey("nomina.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("salario_acumulado", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint("salario_acumulado >= 0", name="chk_stock_salarios_acumulado"),
        sa.UniqueConstraint("id_empleado", "id_nomina", name="uq_stock_salarios_empleado_nomina"),
    )
    # Backfill histórico usando el contrato vigente al cierre de cada nómina.
    op.execute(
        sa.text(
            """
            INSERT INTO stock_salarios (id_empleado, id_nomina, salario_acumulado)
            SELECT
                sv.id_empleado,
                sv.id_nomina,
                ROUND(8 * contrato.salario * sv.dias_acumulados, 2)
            FROM stock_vacaciones AS sv
            JOIN nomina AS n ON n.id = sv.id_nomina
            JOIN LATERAL (
                SELECT c.salario
                FROM rrhh_contratos AS c
                WHERE c.empleado_id = sv.id_empleado
                  AND c.fecha_inicio <= n.fin_periodo
                  AND (c.fecha_fin IS NULL OR c.fecha_fin >= n.fin_periodo)
                  AND c.estado IN ('activo', 'suspendido', 'finalizado')
                  AND c.salario IS NOT NULL
                ORDER BY c.fecha_inicio DESC, c.id_contrato DESC
                LIMIT 1
            ) AS contrato ON TRUE
            """
        )
    )


def downgrade() -> None:
    op.drop_table("stock_salarios")
    op.drop_constraint(
        "chk_stock_vacaciones_dias_acumulados", "stock_vacaciones", type_="check"
    )
    op.drop_column("stock_vacaciones", "dias_acumulados")
    op.add_column("stock_vacaciones", sa.Column("dias", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("stock_vacaciones", sa.Column("valor", sa.Numeric(12, 4), nullable=False, server_default="0"))
    op.create_check_constraint("chk_stock_vacaciones_dias", "stock_vacaciones", "dias >= 0")
    op.create_check_constraint("chk_stock_vacaciones_valor", "stock_vacaciones", "valor >= 0")
