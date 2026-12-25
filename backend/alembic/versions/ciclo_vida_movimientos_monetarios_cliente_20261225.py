"""Ciclo de vida transaccional y auditoría de movimientos monetarios de clientes.

Revision ID: ciclo_movimientos_cliente_20261225
Revises: vencimientos_facturas_servicio_20261225
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "ciclo_movimientos_cliente_20261225"
down_revision: Union[str, Sequence[str], None] = "vencimientos_facturas_servicio_20261225"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("movimiento_monetario_cliente", sa.Column(
        "id_devolucion", sa.Integer(),
        sa.ForeignKey("devolucion_pago.id_devolucion", ondelete="RESTRICT"),
        nullable=True,
    ))
    op.add_column("movimiento_monetario_cliente", sa.Column(
        "id_pago_compensatorio", sa.Integer(),
        sa.ForeignKey("pago.id_pago", ondelete="RESTRICT"),
        nullable=True,
    ))
    op.add_column("movimiento_monetario_cliente", sa.Column(
        "id_usuario_anulador", sa.Integer(),
        sa.ForeignKey("usuarios.id_usuario"), nullable=True,
    ))
    op.add_column("movimiento_monetario_cliente", sa.Column(
        "anulado_en", sa.DateTime(timezone=True), nullable=True,
    ))
    op.add_column("movimiento_monetario_cliente", sa.Column(
        "motivo_anulacion", sa.Text(), nullable=True,
    ))
    op.create_table(
        "movimiento_monetario_cliente_evento",
        sa.Column("id_evento", sa.Integer(), primary_key=True),
        sa.Column("id_movimiento", sa.Integer(),
                  sa.ForeignKey("movimiento_monetario_cliente.id_movimiento"), nullable=False),
        sa.Column("evento", sa.String(20), nullable=False),
        sa.Column("estado_anterior", sa.String(20), nullable=False),
        sa.Column("estado_nuevo", sa.String(20), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("id_pago_generado", sa.Integer(), sa.ForeignKey("pago.id_pago"), nullable=True),
        sa.Column("id_devolucion_generada", sa.Integer(), sa.ForeignKey("devolucion_pago.id_devolucion"), nullable=True),
        sa.Column("id_pago_compensatorio", sa.Integer(), sa.ForeignKey("pago.id_pago"), nullable=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("usuarios.id_usuario"), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index(
        "idx_mov_cliente_evento_movimiento",
        "movimiento_monetario_cliente_evento",
        ["id_movimiento", "creado_en"],
    )
    op.execute("""
        INSERT INTO movimiento_monetario_cliente_evento
            (id_movimiento, evento, estado_anterior, estado_nuevo, motivo, id_usuario, creado_en)
        SELECT id_movimiento, 'MIGRADO', estado, estado,
               'Estado existente al habilitar el historial; no se reconstruyen eventos anteriores.',
               id_usuario_creador, creado_en
        FROM movimiento_monetario_cliente
    """)
    op.execute(sa.text("""
        INSERT INTO funcionalidad (nombre)
        VALUES
            ('clientes.movimientos.registrar'),
            ('clientes.movimientos.confirmar'),
            ('clientes.movimientos.rechazar'),
            ('clientes.movimientos.anular')
        ON CONFLICT (nombre) DO NOTHING
    """))

    op.execute("""
        CREATE OR REPLACE FUNCTION impedir_mutacion_historial_movimiento_cliente()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $function$
        BEGIN
            RAISE EXCEPTION 'El historial de movimientos monetarios es append-only.';
        END;
        $function$
    """)
    op.execute("""
        CREATE TRIGGER trg_historial_movimiento_cliente_append_only
        BEFORE UPDATE OR DELETE ON movimiento_monetario_cliente_evento
        FOR EACH ROW EXECUTE FUNCTION impedir_mutacion_historial_movimiento_cliente()
    """)
    op.execute("""
        CREATE TRIGGER trg_historial_movimiento_cliente_no_truncate
        BEFORE TRUNCATE ON movimiento_monetario_cliente_evento
        FOR EACH STATEMENT EXECUTE FUNCTION impedir_mutacion_historial_movimiento_cliente()
    """)


def downgrade() -> None:
    raise RuntimeError(
        "No se permite revertir esta migración: eliminaría el historial "
        "append-only de operaciones monetarias de clientes."
    )
