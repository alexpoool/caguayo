"""Rename solicitud_servicio to proyectos_servicio.

Revision ID: rename_proyectos_servicio
Revises: add_tipo_factura_venta
Create Date: 2026-11-30

Renombra la entidad sin recrear registros ni romper las relaciones existentes.
PostgreSQL conserva las FK al renombrar tabla y columnas referenciadas.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "rename_proyectos_servicio"
down_revision: Union[str, None] = "add_tipo_factura_venta"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _rename_constraint_if_exists(table: str, old_name: str, new_name: str) -> None:
    bind = op.get_bind()
    exists = bind.execute(
        sa.text(
            """
            SELECT 1
            FROM pg_constraint
            WHERE conrelid = to_regclass(:table_name)
              AND conname = :constraint_name
            """
        ),
        {"table_name": table, "constraint_name": old_name},
    ).scalar()
    if exists:
        op.execute(
            sa.text(
                f'ALTER TABLE "{table}" RENAME CONSTRAINT "{old_name}" TO "{new_name}"'
            )
        )


def _rename_index_if_exists(old_name: str, new_name: str) -> None:
    exists = op.get_bind().execute(
        sa.text("SELECT to_regclass(:index_name)"),
        {"index_name": old_name},
    ).scalar()
    if exists:
        op.execute(sa.text(f'ALTER INDEX "{old_name}" RENAME TO "{new_name}"'))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "solicitud_servicio" in tables and "proyectos_servicio" not in tables:
        op.rename_table("solicitud_servicio", "proyectos_servicio")

    inspector = sa.inspect(bind)
    project_columns = {
        column["name"] for column in inspector.get_columns("proyectos_servicio")
    }
    if "id_solicitud_servicio" in project_columns:
        op.alter_column(
            "proyectos_servicio",
            "id_solicitud_servicio",
            new_column_name="id_proyecto_servicio",
            existing_type=sa.Integer(),
            existing_nullable=False,
        )

    etapa_columns = {
        column["name"] for column in inspector.get_columns("etapas")
    }
    if "id_solicitud_servicio" in etapa_columns:
        op.alter_column(
            "etapas",
            "id_solicitud_servicio",
            new_column_name="id_proyecto_servicio",
            existing_type=sa.Integer(),
            existing_nullable=False,
        )

    _rename_constraint_if_exists(
        "proyectos_servicio",
        "solicitud_servicio_pkey",
        "proyectos_servicio_pkey",
    )
    _rename_constraint_if_exists(
        "etapas",
        "etapas_id_solicitud_servicio_fkey",
        "etapas_id_proyecto_servicio_fkey",
    )
    _rename_index_if_exists(
        "solicitud_servicio_pkey",
        "proyectos_servicio_pkey",
    )
    _rename_index_if_exists(
        "ix_solicitud_servicio_id_cliente",
        "ix_proyectos_servicio_id_cliente",
    )

    sequence_name = bind.execute(
        sa.text(
            "SELECT pg_get_serial_sequence('proyectos_servicio', 'id_proyecto_servicio')"
        )
    ).scalar()
    if sequence_name and sequence_name.split(".")[-1] == (
        "solicitud_servicio_id_solicitud_servicio_seq"
    ):
        op.execute(
            'ALTER SEQUENCE "solicitud_servicio_id_solicitud_servicio_seq" '
            'RENAME TO "proyectos_servicio_id_proyecto_servicio_seq"'
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "etapas" in tables:
        etapa_columns = {
            column["name"] for column in inspector.get_columns("etapas")
        }
        if "id_proyecto_servicio" in etapa_columns:
            op.alter_column(
                "etapas",
                "id_proyecto_servicio",
                new_column_name="id_solicitud_servicio",
                existing_type=sa.Integer(),
                existing_nullable=False,
            )

    if "proyectos_servicio" in tables:
        project_columns = {
            column["name"]
            for column in inspector.get_columns("proyectos_servicio")
        }
        if "id_proyecto_servicio" in project_columns:
            op.alter_column(
                "proyectos_servicio",
                "id_proyecto_servicio",
                new_column_name="id_solicitud_servicio",
                existing_type=sa.Integer(),
                existing_nullable=False,
            )
        op.rename_table("proyectos_servicio", "solicitud_servicio")

    _rename_constraint_if_exists(
        "solicitud_servicio",
        "proyectos_servicio_pkey",
        "solicitud_servicio_pkey",
    )
    _rename_constraint_if_exists(
        "etapas",
        "etapas_id_proyecto_servicio_fkey",
        "etapas_id_solicitud_servicio_fkey",
    )
    _rename_index_if_exists(
        "proyectos_servicio_pkey",
        "solicitud_servicio_pkey",
    )

    sequence_name = bind.execute(
        sa.text(
            "SELECT pg_get_serial_sequence('solicitud_servicio', 'id_solicitud_servicio')"
        )
    ).scalar()
    if sequence_name and sequence_name.split(".")[-1] == (
        "proyectos_servicio_id_proyecto_servicio_seq"
    ):
        op.execute(
            'ALTER SEQUENCE "proyectos_servicio_id_proyecto_servicio_seq" '
            'RENAME TO "solicitud_servicio_id_solicitud_servicio_seq"'
        )
