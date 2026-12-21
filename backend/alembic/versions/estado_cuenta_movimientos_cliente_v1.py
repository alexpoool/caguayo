"""Base del estado de cuenta monetario de clientes para facturas de servicios.

Revision ID: estado_cuenta_movimientos_cliente_v1
Revises: facturacion_servicios_documental_v1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "estado_cuenta_movimientos_cliente_v1"
down_revision: Union[str, Sequence[str], None] = "facturacion_servicios_documental_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "movimiento_monetario_cliente",
        sa.Column("id_movimiento", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_cliente", sa.Integer(), sa.ForeignKey("clientes.id_cliente", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_moneda", sa.Integer(), sa.ForeignKey("moneda.id_moneda", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_factura_servicio", sa.Integer(), sa.ForeignKey("factura_servicio.id_factura_servicio", ondelete="RESTRICT"), nullable=True),
        sa.Column("id_pago", sa.Integer(), sa.ForeignKey("pago.id_pago", ondelete="RESTRICT"), nullable=True),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="PENDIENTE"),
        sa.Column("concepto", sa.Text(), nullable=False),
        sa.Column("monto", sa.Numeric(15, 2), nullable=False),
        sa.Column("fecha_efectiva", sa.Date(), nullable=False),
        sa.Column("fecha_prevista", sa.Date(), nullable=True),
        sa.Column("medio_pago", sa.String(50), nullable=False, server_default="TRANSFERENCIA"),
        sa.Column("referencia", sa.String(150), nullable=True),
        sa.Column("justificante", sa.Text(), nullable=False),
        sa.Column("origen", sa.Text(), nullable=True),
        sa.Column("destino", sa.Text(), nullable=True),
        sa.Column("clave_idempotencia", sa.String(120), nullable=False),
        sa.Column("id_usuario_creador", sa.Integer(), sa.ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=False),
        sa.Column("id_usuario_confirmador", sa.Integer(), sa.ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=True),
        sa.Column("confirmado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id_usuario_rechazo", sa.Integer(), sa.ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=True),
        sa.Column("rechazado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("motivo_rechazo", sa.Text(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("monto > 0", name="ck_mov_monetario_cliente_monto"),
        sa.CheckConstraint("tipo IN ('ENTRADA', 'SALIDA')", name="ck_mov_monetario_cliente_tipo"),
        sa.CheckConstraint("estado IN ('PENDIENTE', 'CONFIRMADO', 'RECHAZADO', 'ANULADO')", name="ck_mov_monetario_cliente_estado"),
        sa.CheckConstraint("tipo <> 'ENTRADA' OR id_factura_servicio IS NOT NULL", name="ck_mov_monetario_entrada_factura_servicio"),
        sa.UniqueConstraint("clave_idempotencia", name="uq_mov_monetario_cliente_idempotencia"),
    )
    op.create_index(
        "idx_mov_monetario_cliente_fecha",
        "movimiento_monetario_cliente",
        ["id_cliente", "fecha_efectiva", "creado_en"],
    )
    op.create_index(
        "idx_mov_monetario_cliente_estado",
        "movimiento_monetario_cliente",
        ["id_cliente", "estado", "tipo"],
    )
    op.execute("""
        INSERT INTO funcionalidad (nombre)
        VALUES
          ('clientes.movimientos.ver'),
          ('clientes.movimientos.crear'),
          ('clientes.movimientos.editar'),
          ('clientes.movimientos.confirmar'),
          ('clientes.movimientos.rechazar'),
          ('clientes.movimientos.anular'),
          ('clientes.movimientos.revertir'),
          ('clientes.movimientos.auditoria'),
          ('clientes.movimientos.exportar')
        ON CONFLICT (nombre) DO NOTHING
    """)


def downgrade() -> None:
    raise RuntimeError(
        "No se permite eliminar el historial monetario de clientes."
    )
