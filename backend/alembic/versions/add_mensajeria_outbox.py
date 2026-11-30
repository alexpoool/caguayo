"""Outbox transaccional de mensajería.

Revision ID: add_mensajeria_outbox
Revises: add_mensajeria_tables
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "add_mensajeria_outbox"
down_revision = "add_mensajeria_tables"
branch_labels = None
depends_on = None


def upgrade():
    # Las revisiones anteriores reutilizaron el mismo ID con esquemas distintos.
    # Fallar sin tocar datos si esta BD tiene el esquema antiguo de enteros.
    tablas = set(sa.inspect(op.get_bind()).get_table_names())
    if not {"conversaciones", "conversacion_participantes", "mensajes"} <= tablas:
        raise RuntimeError("Esquema de mensajería incompatible; revisar antes de migrar")
    op.create_table(
        "mensajeria_outbox",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("id_conversacion", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("id_mensaje", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tipo_evento", sa.String(64), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("siguiente_intento_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("publicado_en", sa.DateTime(timezone=True)),
        sa.Column("intentos", sa.Integer(), nullable=False),
        sa.Column("ultimo_error", sa.Text()),
    )
    op.create_index("ix_mensajeria_outbox_pendiente", "mensajeria_outbox", ["publicado_en", "creado_en", "id"])


def downgrade():
    op.drop_index("ix_mensajeria_outbox_pendiente", table_name="mensajeria_outbox")
    op.drop_table("mensajeria_outbox")
