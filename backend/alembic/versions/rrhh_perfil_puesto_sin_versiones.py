"""Replace versioned position profiles with one current editable profile.

Revision ID: rrhh_perfil_puesto_sin_versiones
Revises: a0903f7c546a
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "rrhh_perfil_puesto_sin_versiones"
down_revision: Union[str, None] = "a0903f7c546a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "rrhh_competencias_empleado",
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )

    # Preserve the exact profile and requirements that originated each PDI.
    op.add_column(
        "rrhh_planes_desarrollo",
        sa.Column("perfil_puesto_snapshot", postgresql.JSONB(), nullable=True),
    )
    op.execute(sa.text("""
        UPDATE rrhh_planes_desarrollo AS p
        SET perfil_puesto_snapshot = jsonb_build_object(
            'perfil_puesto_id', v.id,
            'puesto_id', v.puesto_id,
            'observaciones', v.observaciones,
            'fecha_inicio_origen', v.fecha_inicio,
            'capturado_en', CURRENT_DATE,
            'requisitos', COALESCE((
                SELECT jsonb_agg(jsonb_build_object(
                    'requisito_id', r.id,
                    'competencia_id', r.competencia_id,
                    'competencia_codigo', c.codigo,
                    'competencia_nombre', c.nombre,
                    'escala_id', r.escala_id,
                    'escala_nombre', e.nombre,
                    'nivel_requerido_id', r.nivel_requerido_id,
                    'nivel_codigo', n.codigo,
                    'nivel_etiqueta', n.etiqueta,
                    'nivel_valor', n.valor,
                    'nivel_orden', n.orden,
                    'obligatoria', r.obligatoria,
                    'peso', r.peso,
                    'criticidad', r.criticidad
                ) ORDER BY r.competencia_id)
                FROM rrhh_perfil_puesto_competencias r
                JOIN rrhh_competencias c ON c.id = r.competencia_id
                JOIN rrhh_escalas_competencia e ON e.id = r.escala_id
                JOIN rrhh_niveles_escala n
                  ON n.id = r.nivel_requerido_id AND n.escala_id = r.escala_id
                WHERE r.version_perfil_id = v.id
            ), '[]'::jsonb)
        )
        FROM rrhh_versiones_perfil_puesto v
        WHERE p.version_perfil_id = v.id
          AND p.perfil_puesto_snapshot IS NULL
    """))

    # Keep one profile per position: current first, otherwise most recent.
    op.execute(sa.text("""
        DELETE FROM rrhh_versiones_perfil_puesto AS v
        USING (
            SELECT id, ROW_NUMBER() OVER (
                PARTITION BY puesto_id
                ORDER BY (estado = 'VIGENTE') DESC,
                         fecha_inicio DESC, created_at DESC, id DESC
            ) AS rn
            FROM rrhh_versiones_perfil_puesto
        ) AS ranked
        WHERE v.id = ranked.id AND ranked.rn > 1
    """))

    op.execute(sa.text(
        "ALTER TABLE rrhh_planes_desarrollo "
        "DROP CONSTRAINT IF EXISTS rrhh_planes_desarrollo_version_perfil_id_fkey"
    ))
    op.drop_column("rrhh_planes_desarrollo", "version_perfil_id")

    op.execute(sa.text(
        "ALTER TABLE rrhh_perfil_puesto_competencias "
        "DROP CONSTRAINT IF EXISTS rrhh_perfil_puesto_competencias_version_perfil_id_fkey"
    ))
    op.drop_constraint(
        "uq_rrhh_perfil_competencia",
        "rrhh_perfil_puesto_competencias",
        type_="unique",
    )
    op.drop_index(
        "ix_rrhh_perfil_puesto_competencias_version_perfil_id",
        table_name="rrhh_perfil_puesto_competencias",
    )
    op.alter_column(
        "rrhh_perfil_puesto_competencias",
        "version_perfil_id",
        new_column_name="perfil_puesto_id",
    )

    op.drop_constraint(
        "uq_rrhh_perfil_puesto_version",
        "rrhh_versiones_perfil_puesto",
        type_="unique",
    )
    op.drop_constraint(
        "ck_rrhh_perfil_vigencia",
        "rrhh_versiones_perfil_puesto",
        type_="check",
    )
    op.drop_index(
        "ix_rrhh_versiones_perfil_puesto_puesto_id",
        table_name="rrhh_versiones_perfil_puesto",
    )
    op.drop_index(
        "ix_rrhh_versiones_perfil_puesto_estado",
        table_name="rrhh_versiones_perfil_puesto",
    )
    op.drop_column("rrhh_versiones_perfil_puesto", "numero_version")
    op.drop_column("rrhh_versiones_perfil_puesto", "fecha_inicio")
    op.drop_column("rrhh_versiones_perfil_puesto", "fecha_fin")
    op.drop_column("rrhh_versiones_perfil_puesto", "estado")
    op.rename_table("rrhh_versiones_perfil_puesto", "rrhh_perfiles_puesto")
    op.execute(sa.text(
        "ALTER SEQUENCE IF EXISTS rrhh_versiones_perfil_puesto_id_seq "
        "RENAME TO rrhh_perfiles_puesto_id_seq"
    ))
    op.execute(sa.text(
        "ALTER TABLE rrhh_perfiles_puesto RENAME CONSTRAINT "
        "rrhh_versiones_perfil_puesto_puesto_id_fkey TO "
        "rrhh_perfiles_puesto_puesto_id_fkey"
    ))

    op.create_index(
        "ix_rrhh_perfiles_puesto_puesto_id",
        "rrhh_perfiles_puesto",
        ["puesto_id"],
    )
    op.create_unique_constraint(
        "uq_rrhh_perfil_puesto",
        "rrhh_perfiles_puesto",
        ["puesto_id"],
    )
    op.create_index(
        "ix_rrhh_perfil_puesto_competencias_perfil_puesto_id",
        "rrhh_perfil_puesto_competencias",
        ["perfil_puesto_id"],
    )
    op.create_unique_constraint(
        "uq_rrhh_perfil_competencia",
        "rrhh_perfil_puesto_competencias",
        ["perfil_puesto_id", "competencia_id"],
    )
    op.create_foreign_key(
        "rrhh_perfil_puesto_competencias_perfil_puesto_id_fkey",
        "rrhh_perfil_puesto_competencias",
        "rrhh_perfiles_puesto",
        ["perfil_puesto_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_column("rrhh_competencias_empleado", "activo")

    # Downgrade restores a single synthetic version per position. Historical
    # PDI snapshots remain available as JSON; no discarded version data returns.
    op.drop_constraint(
        "rrhh_perfil_puesto_competencias_perfil_puesto_id_fkey",
        "rrhh_perfil_puesto_competencias",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_rrhh_perfil_competencia",
        "rrhh_perfil_puesto_competencias",
        type_="unique",
    )
    op.drop_index(
        "ix_rrhh_perfil_puesto_competencias_perfil_puesto_id",
        table_name="rrhh_perfil_puesto_competencias",
    )
    op.alter_column(
        "rrhh_perfil_puesto_competencias",
        "perfil_puesto_id",
        new_column_name="version_perfil_id",
    )
    op.rename_table("rrhh_perfiles_puesto", "rrhh_versiones_perfil_puesto")
    op.execute(sa.text(
        "ALTER SEQUENCE IF EXISTS rrhh_perfiles_puesto_id_seq "
        "RENAME TO rrhh_versiones_perfil_puesto_id_seq"
    ))
    op.execute(sa.text(
        "ALTER TABLE rrhh_versiones_perfil_puesto RENAME CONSTRAINT "
        "rrhh_perfiles_puesto_puesto_id_fkey TO "
        "rrhh_versiones_perfil_puesto_puesto_id_fkey"
    ))
    op.add_column(
        "rrhh_versiones_perfil_puesto",
        sa.Column("numero_version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column("rrhh_versiones_perfil_puesto", sa.Column("fecha_inicio", sa.Date(), nullable=True))
    op.add_column("rrhh_versiones_perfil_puesto", sa.Column("fecha_fin", sa.Date(), nullable=True))
    op.add_column(
        "rrhh_versiones_perfil_puesto",
        sa.Column("estado", sa.String(20), nullable=False, server_default="VIGENTE"),
    )
    op.execute(sa.text(
        "UPDATE rrhh_versiones_perfil_puesto SET fecha_inicio = CURRENT_DATE "
        "WHERE fecha_inicio IS NULL"
    ))
    op.alter_column("rrhh_versiones_perfil_puesto", "fecha_inicio", nullable=False)
    op.create_check_constraint(
        "ck_rrhh_perfil_vigencia",
        "rrhh_versiones_perfil_puesto",
        "fecha_fin IS NULL OR fecha_fin >= fecha_inicio",
    )
    op.create_unique_constraint(
        "uq_rrhh_perfil_puesto_version",
        "rrhh_versiones_perfil_puesto",
        ["puesto_id", "numero_version"],
    )
    op.create_index(
        "ix_rrhh_versiones_perfil_puesto_puesto_id",
        "rrhh_versiones_perfil_puesto",
        ["puesto_id"],
    )
    op.create_index(
        "ix_rrhh_versiones_perfil_puesto_estado",
        "rrhh_versiones_perfil_puesto",
        ["estado"],
    )
    op.create_index(
        "ix_rrhh_perfil_puesto_competencias_version_perfil_id",
        "rrhh_perfil_puesto_competencias",
        ["version_perfil_id"],
    )
    op.create_unique_constraint(
        "uq_rrhh_perfil_competencia",
        "rrhh_perfil_puesto_competencias",
        ["version_perfil_id", "competencia_id"],
    )
    op.create_foreign_key(
        "rrhh_perfil_puesto_competencias_version_perfil_id_fkey",
        "rrhh_perfil_puesto_competencias",
        "rrhh_versiones_perfil_puesto",
        ["version_perfil_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.add_column(
        "rrhh_planes_desarrollo",
        sa.Column("version_perfil_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "rrhh_planes_desarrollo_version_perfil_id_fkey",
        "rrhh_planes_desarrollo",
        "rrhh_versiones_perfil_puesto",
        ["version_perfil_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.execute(sa.text("""
        UPDATE rrhh_planes_desarrollo AS p
        SET version_perfil_id = v.id
        FROM rrhh_versiones_perfil_puesto AS v
        WHERE p.perfil_puesto_snapshot IS NOT NULL
          AND v.puesto_id = (p.perfil_puesto_snapshot->>'puesto_id')::integer
    """))
    op.drop_column("rrhh_planes_desarrollo", "perfil_puesto_snapshot")
