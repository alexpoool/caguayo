"""Mensajería: conversaciones, participantes y mensajes

Crea las tres tablas de la Fase 1 del módulo de mensajería:

- `conversaciones`: cabecera (canal, título, autor, último mensaje).
- `conversacion_participantes`: quién participa y hasta dónde leyó.
- `mensajes`: contenido persistido con marcas de entrega y lectura.

Las claves primarias son UUID porque viajan en los eventos de Kafka y no
deben colisionar entre tenants. El tenant no se guarda: cada tenant es una
base de datos distinta y la sesión ya viene resuelta por el middleware.

Revision ID: add_mensajeria_tables
Revises: merge_heads_mensajeria
Create Date: 2026-11-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "add_mensajeria_tables"
down_revision: Union[str, None] = "merge_heads_mensajeria"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "conversaciones",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=True),
        sa.Column(
            "canal", sa.String(length=32), nullable=False, server_default="person_to_person"
        ),
        sa.Column("creada_por", sa.Integer(), nullable=True),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "actualizada_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("ultimo_mensaje_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archivada", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.ForeignKeyConstraint(
            ["creada_por"], ["usuarios.id_usuario"], ondelete="SET NULL"
        ),
    )
    op.create_index("ix_conversaciones_canal", "conversaciones", ["canal"])
    op.create_index(
        "ix_conversaciones_ultimo_mensaje", "conversaciones", ["ultimo_mensaje_en"]
    )

    op.create_table(
        "conversacion_participantes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("id_conversacion", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("rol", sa.String(length=20), nullable=False, server_default="miembro"),
        sa.Column(
            "unido_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("ultima_lectura_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_conversacion"], ["conversaciones.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "id_conversacion", "id_usuario", name="uq_conversacion_participante"
        ),
    )
    op.create_index(
        "ix_conversacion_participantes_id_conversacion",
        "conversacion_participantes",
        ["id_conversacion"],
    )
    op.create_index(
        "ix_participantes_usuario", "conversacion_participantes", ["id_usuario"]
    )

    op.create_table(
        "mensajes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("id_conversacion", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("id_remitente", sa.Integer(), nullable=True),
        sa.Column("tipo", sa.String(length=20), nullable=False, server_default="usuario"),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column(
            "datos_extra",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("entregado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("leido_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_conversacion"], ["conversaciones.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["id_remitente"], ["usuarios.id_usuario"], ondelete="SET NULL"),
    )
    op.create_index(
        "ix_mensajes_conversacion_fecha", "mensajes", ["id_conversacion", "creado_en"]
    )


def downgrade() -> None:
    op.drop_index("ix_mensajes_conversacion_fecha", table_name="mensajes")
    op.drop_table("mensajes")
    op.drop_index("ix_participantes_usuario", table_name="conversacion_participantes")
    op.drop_index(
        "ix_conversacion_participantes_id_conversacion",
        table_name="conversacion_participantes",
    )
    op.drop_table("conversacion_participantes")
    op.drop_index("ix_conversaciones_ultimo_mensaje", table_name="conversaciones")
    op.drop_index("ix_conversaciones_canal", table_name="conversaciones")
    op.drop_table("conversaciones")
