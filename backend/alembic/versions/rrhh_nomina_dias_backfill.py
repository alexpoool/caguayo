"""Completar días trabajados en detalles de nómina existentes.

Revision ID: rrhh_nomina_dias_backfill
Revises: rrhh_nomina_dias_trabajados
"""
from alembic import op
import sqlalchemy as sa


revision = "rrhh_nomina_dias_backfill"
down_revision = "rrhh_nomina_dias_trabajados"
branch_labels = None
depends_on = None


def upgrade():
    # La migración anterior creó el campo con 0 para las filas ya existentes.
    # Recuperar los días desde asistencias válidas del período de cada nómina.
    # Solo se completan ceros para respetar los valores que alguien haya editado.
    op.execute(
        sa.text(
            """
            UPDATE nomina_empleados AS ne
            SET dias_trabajados = asistencias.cantidad
            FROM (
                SELECT
                    detalle.id_nomina_empleado,
                    COUNT(a.id)::integer AS cantidad
                FROM nomina_empleados AS detalle
                JOIN nominas AS n
                    ON n.id = detalle.nomina_id
                JOIN asistencia AS a
                    ON a.empleado_id = detalle.empleados_id
                   AND a.fecha >= n.inicio_periodo
                   AND a.fecha <= n.fin_periodo
                   AND a.estado IN ('presente', 'tardanza')
                GROUP BY detalle.id_nomina_empleado
            ) AS asistencias
            WHERE ne.id_nomina_empleado = asistencias.id_nomina_empleado
              AND ne.dias_trabajados = 0
              AND asistencias.cantidad > 0
            """
        )
    )


def downgrade():
    # No revertir datos: no es posible distinguir los valores recuperados
    # de los días que el usuario haya editado después.
    pass
