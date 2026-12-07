"""Add a stable, sequential code to project tasks.

Revision ID: add_codigo_tarea_etapa_20261207
Revises: 68c2fe94bc8f
Create Date: 2026-12-07
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "add_codigo_tarea_etapa_20261207"
down_revision: Union[str, Sequence[str], None] = "68c2fe94bc8f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("tareas_etapa")
    }
    if "codigo_tarea" not in columns:
        op.add_column(
            "tareas_etapa",
            sa.Column("codigo_tarea", sa.String(length=100), nullable=True),
        )

    # Los registros históricos reciben un código estable con prefijo genérico.
    # Las nuevas tareas usarán la denominación de la empresa autenticada.
    op.execute(
        """
        WITH tareas_ordenadas AS (
            SELECT
                tarea.id_tarea_etapa,
                EXTRACT(YEAR FROM proyecto.fecha_solicitud)::integer AS anio,
                ROW_NUMBER() OVER (
                    PARTITION BY EXTRACT(YEAR FROM proyecto.fecha_solicitud)
                    ORDER BY tarea.id_tarea_etapa
                ) AS secuencia
            FROM tareas_etapa AS tarea
            JOIN etapas AS etapa
              ON etapa.id_etapa = tarea.id_etapa
            JOIN proyectos_servicio AS proyecto
              ON proyecto.id_proyecto_servicio = etapa.id_proyecto_servicio
            WHERE tarea.codigo_tarea IS NULL
        )
        UPDATE tareas_etapa AS tarea
        SET codigo_tarea =
            'FT.' || tareas_ordenadas.anio::text || '.' ||
            LPAD(tareas_ordenadas.secuencia::text, 3, '0')
        FROM tareas_ordenadas
        WHERE tarea.id_tarea_etapa = tareas_ordenadas.id_tarea_etapa
        """
    )

    indexes = {
        index["name"]
        for index in sa.inspect(op.get_bind()).get_indexes("tareas_etapa")
    }
    if "ix_tareas_etapa_codigo_tarea" not in indexes:
        op.create_index(
            "ix_tareas_etapa_codigo_tarea",
            "tareas_etapa",
            ["codigo_tarea"],
            unique=False,
        )


def downgrade() -> None:
    indexes = {
        index["name"]
        for index in sa.inspect(op.get_bind()).get_indexes("tareas_etapa")
    }
    if "ix_tareas_etapa_codigo_tarea" in indexes:
        op.drop_index("ix_tareas_etapa_codigo_tarea", table_name="tareas_etapa")

    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("tareas_etapa")
    }
    if "codigo_tarea" in columns:
        op.drop_column("tareas_etapa", "codigo_tarea")
