"""Añade versionado de ofertas y trazabilidad documental de facturación de servicios.

Revision ID: facturacion_servicios_documental_v1
Revises: devoluciones_pagos_20261218, pagos_proyecto_fase1, rrhh_perfil_puesto_sin_versiones
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "facturacion_servicios_documental_v1"
down_revision: Union[str, Sequence[str], None] = (
    "devoluciones_pagos_20261218",
    "pagos_proyecto_fase1",
    "rrhh_perfil_puesto_sin_versiones",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    # El id de esta revisión (35 caracteres) supera VARCHAR(32), longitud por
    # defecto de alembic_version en bases creadas solo con Alembic. Se amplía
    # antes de que Alembic registre la revisión; ensanchar no altera datos.
    op.execute(
        "ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(255)"
    )

    op.create_table(
        "oferta_version",
        sa.Column("id_oferta_version", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_oferta", sa.Integer(), sa.ForeignKey("oferta.id_oferta", ondelete="RESTRICT"), nullable=False),
        sa.Column("numero_version", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("usuarios.id_usuario"), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("id_oferta", "numero_version", name="uq_oferta_version_numero"),
    )
    op.create_index("idx_oferta_version_oferta", "oferta_version", ["id_oferta"])

    op.create_table(
        "items_oferta_version",
        sa.Column("id_item_oferta_version", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_oferta_version", sa.Integer(), sa.ForeignKey("oferta_version.id_oferta_version", ondelete="CASCADE"), nullable=False),
        sa.Column("numero_partida", sa.Integer(), nullable=False),
        sa.Column("id_tarea_etapa_origen", sa.Integer(), nullable=True),
        sa.Column("codigo_extendido", sa.String(100), nullable=True),
        sa.Column("concepto", sa.Text(), nullable=True),
        sa.Column("unidad_medida", sa.String(20), nullable=True),
        sa.Column("cantidad", sa.Numeric(38, 2), nullable=False, server_default="0"),
        sa.Column("precio", sa.Numeric(38, 2), nullable=False, server_default="0"),
        sa.Column("ajuste_porciento", sa.Numeric(38, 2), nullable=False, server_default="0"),
        sa.Column("ajuste_valor", sa.Numeric(38, 2), nullable=False, server_default="0"),
        sa.UniqueConstraint("id_oferta_version", "numero_partida", name="uq_item_oferta_version_numero"),
    )

    op.create_table(
        "auditoria_documental",
        sa.Column("id_auditoria", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("entidad_tipo", sa.String(40), nullable=False),
        sa.Column("entidad_id", sa.Integer(), nullable=False),
        sa.Column("evento", sa.String(60), nullable=False),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("usuarios.id_usuario"), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("valores_anteriores", sa.JSON(), nullable=True),
        sa.Column("valores_nuevos", sa.JSON(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "idx_auditoria_documental_entidad",
        "auditoria_documental",
        ["entidad_tipo", "entidad_id", "creado_en"],
    )

    op.execute("""
        CREATE OR REPLACE FUNCTION impedir_mutacion_historial_documental()
        RETURNS trigger AS $function$
        BEGIN
            RAISE EXCEPTION 'El historial documental es append-only';
        END;
        $function$ LANGUAGE plpgsql
    """)
    for tabla in ("oferta_version", "items_oferta_version", "auditoria_documental"):
        op.execute(f"""
            CREATE TRIGGER trg_{tabla}_append_only
            BEFORE UPDATE OR DELETE ON {tabla}
            FOR EACH ROW EXECUTE FUNCTION impedir_mutacion_historial_documental()
        """)

    op.add_column(
        "etapas",
        sa.Column("trabajo_concluido", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    # Las partidas de oferta también sobreviven a la eliminación de tareas.
    op.add_column("items_oferta", sa.Column("id_tarea_etapa_origen", sa.Integer(), nullable=True))
    op.execute("""
        UPDATE items_oferta
        SET id_tarea_etapa_origen = id_tarea_etapa
        WHERE id_tarea_etapa_origen IS NULL
    """)
    op.drop_constraint(
        "items_oferta_id_tarea_etapa_fkey",
        "items_oferta",
        type_="foreignkey",
    )
    op.alter_column("items_oferta", "id_tarea_etapa", nullable=True)
    op.create_foreign_key(
        "fk_items_oferta_tarea_etapa",
        "items_oferta", "tareas_etapa",
        ["id_tarea_etapa"], ["id_tarea_etapa"], ondelete="SET NULL",
    )

    # Las partidas emitidas conservan su snapshot aunque se elimine la tarea de origen.
    op.add_column("items_factura_servicio", sa.Column("id_tarea_etapa_origen", sa.Integer(), nullable=True))
    op.execute("""
        UPDATE items_factura_servicio
        SET id_tarea_etapa_origen = id_tarea_etapa
        WHERE id_tarea_etapa_origen IS NULL
    """)
    op.drop_constraint(
        "items_factura_servicio_id_tarea_etapa_fkey",
        "items_factura_servicio",
        type_="foreignkey",
    )
    op.alter_column("items_factura_servicio", "id_tarea_etapa", nullable=True)
    op.create_foreign_key(
        "fk_items_factura_servicio_tarea_etapa",
        "items_factura_servicio", "tareas_etapa",
        ["id_tarea_etapa"], ["id_tarea_etapa"], ondelete="SET NULL",
    )

    op.add_column("factura_servicio", sa.Column("id_oferta", sa.Integer(), nullable=True))
    op.add_column("factura_servicio", sa.Column("id_oferta_version", sa.Integer(), nullable=True))
    op.add_column("factura_servicio", sa.Column("id_prefactura_origen", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_factura_servicio_oferta", "factura_servicio", "oferta",
        ["id_oferta"], ["id_oferta"], ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_factura_servicio_oferta_version", "factura_servicio", "oferta_version",
        ["id_oferta_version"], ["id_oferta_version"], ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_factura_servicio_prefactura_origen", "factura_servicio", "factura_servicio",
        ["id_prefactura_origen"], ["id_factura_servicio"], ondelete="RESTRICT",
    )
    op.create_unique_constraint(
        "uq_factura_servicio_prefactura_origen", "factura_servicio",
        ["id_prefactura_origen"],
    )
    op.create_index(
        "uq_factura_servicio_oferta_emitida",
        "factura_servicio",
        ["id_oferta"],
        unique=True,
        postgresql_where=sa.text("id_oferta IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_column("etapas", "trabajo_concluido")
    op.drop_constraint("fk_items_oferta_tarea_etapa", "items_oferta", type_="foreignkey")
    bind = op.get_bind()
    existen_ofertas_sin_tarea = bind.execute(sa.text(
        "SELECT EXISTS (SELECT 1 FROM items_oferta WHERE id_tarea_etapa IS NULL)"
    )).scalar()
    if existen_ofertas_sin_tarea:
        raise RuntimeError(
            "No se puede revertir: existen partidas de oferta cuyo vínculo con la tarea fue eliminado."
        )
    op.alter_column("items_oferta", "id_tarea_etapa", nullable=False)
    op.create_foreign_key(
        "items_oferta_id_tarea_etapa_fkey",
        "items_oferta", "tareas_etapa",
        ["id_tarea_etapa"], ["id_tarea_etapa"], ondelete="CASCADE",
    )
    op.drop_column("items_oferta", "id_tarea_etapa_origen")
    op.drop_index("uq_factura_servicio_oferta_emitida", table_name="factura_servicio")
    op.drop_constraint("fk_items_factura_servicio_tarea_etapa", "items_factura_servicio", type_="foreignkey")
    bind = op.get_bind()
    existen_partidas_sin_tarea = bind.execute(sa.text(
        "SELECT EXISTS (SELECT 1 FROM items_factura_servicio WHERE id_tarea_etapa IS NULL)"
    )).scalar()
    if existen_partidas_sin_tarea:
        raise RuntimeError(
            "No se puede revertir: existen partidas cuyo vínculo con la tarea fue eliminado."
        )
    op.alter_column("items_factura_servicio", "id_tarea_etapa", nullable=False)
    op.create_foreign_key(
        "items_factura_servicio_id_tarea_etapa_fkey",
        "items_factura_servicio", "tareas_etapa",
        ["id_tarea_etapa"], ["id_tarea_etapa"], ondelete="CASCADE",
    )
    op.drop_column("items_factura_servicio", "id_tarea_etapa_origen")
    op.drop_constraint("uq_factura_servicio_prefactura_origen", "factura_servicio", type_="unique")
    op.drop_constraint("fk_factura_servicio_prefactura_origen", "factura_servicio", type_="foreignkey")
    op.drop_constraint("fk_factura_servicio_oferta_version", "factura_servicio", type_="foreignkey")
    op.drop_constraint("fk_factura_servicio_oferta", "factura_servicio", type_="foreignkey")
    op.drop_column("factura_servicio", "id_prefactura_origen")
    op.drop_column("factura_servicio", "id_oferta_version")
    op.drop_column("factura_servicio", "id_oferta")
    op.drop_index("idx_auditoria_documental_entidad", table_name="auditoria_documental")
    for tabla in ("oferta_version", "items_oferta_version", "auditoria_documental"):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{tabla}_append_only ON {tabla}")
    op.drop_table("auditoria_documental")
    op.execute("DROP FUNCTION IF EXISTS impedir_mutacion_historial_documental()")
    op.drop_table("items_oferta_version")
    op.drop_index("idx_oferta_version_oferta", table_name="oferta_version")
    op.drop_table("oferta_version")
