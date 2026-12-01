"""Visibilidad personal de conversaciones; no borra contenido.

Revision ID: hide_personal_chats_20261201
Revises: merge_all_heads_20261130
"""
from alembic import op
import sqlalchemy as sa

revision = "hide_personal_chats_20261201"
down_revision = "merge_all_heads_20261130"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("conversacion_participantes", sa.Column(
        "oculta", sa.Boolean(), nullable=False, server_default=sa.false(),
    ))


def downgrade():
    op.drop_column("conversacion_participantes", "oculta")
