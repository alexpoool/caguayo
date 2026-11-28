"""Add persistent messaging tables.

Revision ID: add_mensajeria_tables
Revises: add_liquidacion_referencias
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "add_mensajeria_tables"
down_revision: Union[str, Sequence[str], None] = "add_liquidacion_referencias"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "conversation" not in tables:
        op.create_table(
            "conversation",
            sa.Column(
                "id_conversation",
                sa.Integer(),
                autoincrement=True,
                nullable=False,
            ),
            sa.Column("tipo", sa.String(length=32), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id_conversation"),
        )
        op.create_index(
            "idx_conversation_updated_at",
            "conversation",
            ["updated_at"],
            unique=False,
        )

    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "conversation_participant" not in tables:
        op.create_table(
            "conversation_participant",
            sa.Column(
                "id_participant",
                sa.Integer(),
                autoincrement=True,
                nullable=False,
            ),
            sa.Column("id_conversation", sa.Integer(), nullable=False),
            sa.Column("id_usuario", sa.Integer(), nullable=False),
            sa.Column(
                "joined_at",
                sa.DateTime(timezone=True),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["id_conversation"],
                ["conversation.id_conversation"],
                ondelete="CASCADE",
            ),
            sa.ForeignKeyConstraint(
                ["id_usuario"],
                ["usuarios.id_usuario"],
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id_participant"),
            sa.UniqueConstraint(
                "id_conversation",
                "id_usuario",
                name="uq_conversation_participant_user",
            ),
        )
        op.create_index(
            "idx_conversation_participant_user",
            "conversation_participant",
            ["id_usuario"],
            unique=False,
        )
        op.create_index(
            "ix_conversation_participant_id_conversation",
            "conversation_participant",
            ["id_conversation"],
            unique=False,
        )
        op.create_index(
            "ix_conversation_participant_id_usuario",
            "conversation_participant",
            ["id_usuario"],
            unique=False,
        )

    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "message" not in tables:
        op.create_table(
            "message",
            sa.Column(
                "id_message",
                sa.Integer(),
                autoincrement=True,
                nullable=False,
            ),
            sa.Column("id_conversation", sa.Integer(), nullable=False),
            sa.Column("sender_id", sa.Integer(), nullable=True),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
            ),
            sa.Column(
                "delivered_at",
                sa.DateTime(timezone=True),
                nullable=True,
            ),
            sa.Column(
                "read_at",
                sa.DateTime(timezone=True),
                nullable=True,
            ),
            sa.ForeignKeyConstraint(
                ["id_conversation"],
                ["conversation.id_conversation"],
                ondelete="CASCADE",
            ),
            sa.ForeignKeyConstraint(
                ["sender_id"],
                ["usuarios.id_usuario"],
                ondelete="SET NULL",
            ),
            sa.PrimaryKeyConstraint("id_message"),
        )
        op.create_index(
            "idx_message_conversation_created",
            "message",
            ["id_conversation", "created_at"],
            unique=False,
        )
        op.create_index(
            "ix_message_id_conversation",
            "message",
            ["id_conversation"],
            unique=False,
        )
        op.create_index(
            "ix_message_sender_id",
            "message",
            ["sender_id"],
            unique=False,
        )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "message" in tables:
        op.drop_table("message")
    if "conversation_participant" in tables:
        op.drop_table("conversation_participant")
    if "conversation" in tables:
        op.drop_table("conversation")
