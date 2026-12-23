"""Crea tablas legadas que el historial Alembic asumía existentes.

Estas tablas provienen del esquema legado (schema.sql) y eran referenciadas por
revisiones posteriores sin que ninguna migración las creara en una base vacía.
Se crean en el punto del historial donde ya existen sus tablas padre.

Revision ID: legacy_base_tables_int_20261222
Revises: 71dfb26e6097
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "legacy_base_tables_int_20261222"
down_revision: Union[str, None] = "71dfb26e6097"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    existing = set(inspect(conn).get_table_names())

    def missing(table: str) -> bool:
        return table not in existing

    if missing("tipo_movimiento"):
        op.create_table(
            "tipo_movimiento",
            sa.Column("id_tipo_movimiento", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("tipo", sa.String(length=20), nullable=False),
            sa.Column("factor", sa.Integer(), nullable=False),
            sa.UniqueConstraint("tipo", name="tipo_movimiento_tipo_key"),
        )

    if missing("especialidades_artisticas"):
        op.create_table(
            "especialidades_artisticas",
            sa.Column("id_especialidad", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("nombre", sa.String(length=100), nullable=False),
            sa.Column("descripcion", sa.Text(), nullable=True),
            sa.Column("categoria", sa.String(length=50), nullable=True),
            sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.UniqueConstraint("nombre", name="especialidades_artisticas_nombre_key"),
        )

    if missing("ventas"):
        op.create_table(
            "ventas",
            sa.Column("id_venta", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("id_cliente", sa.Integer(), nullable=False),
            sa.Column("fecha", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("total", sa.Numeric(15, 2), nullable=False, server_default="0"),
            sa.Column("estado", sa.String(length=20), nullable=False, server_default="PENDIENTE"),
            sa.Column("observacion", sa.Text(), nullable=True),
            sa.Column("fecha_registro", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("fecha_actualizacion", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["id_cliente"], ["clientes.id_cliente"], name="ventas_id_cliente_fkey", ondelete="CASCADE"),
        )
        op.create_index("idx_ventas_estado", "ventas", ["estado"])
        op.create_index("idx_ventas_fecha", "ventas", ["fecha"])
        op.create_index("idx_ventas_cliente", "ventas", ["id_cliente"])

    if missing("detalle_ventas"):
        op.create_table(
            "detalle_ventas",
            sa.Column("id_detalle", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("id_venta", sa.Integer(), nullable=False),
            sa.Column("id_producto", sa.Integer(), nullable=False),
            sa.Column("cantidad", sa.Numeric(15, 2), nullable=False),
            sa.Column("precio_unitario", sa.Numeric(15, 2), nullable=False),
            sa.Column("subtotal", sa.Numeric(15, 2), nullable=False),
            sa.ForeignKeyConstraint(["id_venta"], ["ventas.id_venta"], name="detalle_ventas_id_venta_fkey"),
            sa.ForeignKeyConstraint(["id_producto"], ["productos.id_producto"], name="detalle_ventas_id_producto_fkey"),
        )
        op.create_index("idx_detalle_venta_producto", "detalle_ventas", ["id_producto"])
        op.create_index("idx_detalle_venta_venta", "detalle_ventas", ["id_venta"])

    if missing("cuenta"):
        op.create_table(
            "cuenta",
            sa.Column("id_cuenta", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("id_cliente", sa.Integer(), nullable=True),
            sa.Column("id_dependencia", sa.Integer(), nullable=True),
            sa.Column("id_moneda", sa.Integer(), nullable=True),
            sa.Column("titular", sa.String(length=150), nullable=False),
            sa.Column("banco", sa.String(length=100), nullable=False),
            sa.Column("sucursal", sa.Integer(), nullable=True),
            sa.Column("numero_cuenta", sa.String(length=50), nullable=False),
            sa.Column("direccion", sa.String(length=255), nullable=False),
            sa.ForeignKeyConstraint(["id_cliente"], ["clientes.id_cliente"], name="cuenta_id_cliente_fkey"),
            sa.ForeignKeyConstraint(["id_dependencia"], ["dependencia.id_dependencia"], name="cuenta_id_dependencia_fkey"),
            sa.ForeignKeyConstraint(["id_moneda"], ["moneda.id_moneda"], name="cuenta_id_moneda_fkey"),
        )
        op.create_index("idx_cuenta_cliente", "cuenta", ["id_cliente"])
        op.create_index("idx_cuenta_dependencia", "cuenta", ["id_dependencia"])

    if missing("movimiento"):
        op.create_table(
            "movimiento",
            sa.Column("id_movimiento", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("id_tipo_movimiento", sa.Integer(), nullable=False),
            sa.Column("id_dependencia", sa.Integer(), nullable=False),
            sa.Column("id_anexo", sa.Integer(), nullable=True),
            sa.Column("id_producto", sa.Integer(), nullable=False),
            sa.Column("cantidad", sa.Numeric(15, 2), nullable=False),
            sa.Column("fecha", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("observacion", sa.Text(), nullable=True),
            sa.Column("id_liquidacion", sa.Integer(), nullable=True),
            sa.Column("estado", sa.String(length=20), nullable=False, server_default="pendiente"),
            sa.Column("codigo", sa.String(length=100), nullable=True),
            sa.Column("id_convenio", sa.Integer(), nullable=True),
            sa.Column("id_cliente", sa.Integer(), nullable=True),
            sa.Column("precio_compra", sa.Numeric(15, 2), nullable=True),
            sa.Column("moneda_compra", sa.Integer(), nullable=True),
            sa.Column("precio_venta", sa.Numeric(15, 2), nullable=True),
            sa.Column("moneda_venta", sa.Integer(), nullable=True),
            sa.Column("id_factura", sa.Integer(), nullable=True),
            sa.Column("id_venta_efectivo", sa.Integer(), nullable=True),
            sa.Column("id_contrato", sa.Integer(), nullable=True),
            sa.ForeignKeyConstraint(["id_tipo_movimiento"], ["tipo_movimiento.id_tipo_movimiento"], name="movimiento_id_tipo_movimiento_fkey"),
            sa.ForeignKeyConstraint(["id_dependencia"], ["dependencia.id_dependencia"], name="movimiento_id_dependencia_fkey"),
            sa.ForeignKeyConstraint(["id_anexo"], ["anexo.id_anexo"], name="movimiento_id_anexo_fkey"),
            sa.ForeignKeyConstraint(["id_producto"], ["productos.id_producto"], name="movimiento_id_producto_fkey"),
            sa.ForeignKeyConstraint(["id_liquidacion"], ["liquidacion.id_liquidacion"], name="movimiento_id_liquidacion_fkey"),
            sa.ForeignKeyConstraint(["id_convenio"], ["convenio.id_convenio"], name="movimiento_id_convenio_fkey"),
            sa.ForeignKeyConstraint(["id_cliente"], ["clientes.id_cliente"], name="movimiento_id_cliente_fkey"),
            sa.ForeignKeyConstraint(["moneda_compra"], ["moneda.id_moneda"], name="movimiento_moneda_compra_fkey"),
            sa.ForeignKeyConstraint(["moneda_venta"], ["moneda.id_moneda"], name="movimiento_moneda_venta_fkey"),
            sa.ForeignKeyConstraint(["id_factura"], ["factura.id_factura"], name="movimiento_id_factura_fkey"),
            sa.ForeignKeyConstraint(["id_venta_efectivo"], ["venta_efectivo.id_venta_efectivo"], name="movimiento_id_venta_efectivo_fkey"),
            sa.ForeignKeyConstraint(["id_contrato"], ["contrato.id_contrato"], name="movimiento_id_contrato_fkey"),
        )
        op.create_index("idx_movimiento_tipo", "movimiento", ["id_tipo_movimiento"])
        op.create_index("idx_movimiento_estado", "movimiento", ["estado"])
        op.create_index("idx_movimiento_codigo", "movimiento", ["codigo"])
        op.create_index("idx_movimiento_convenio", "movimiento", ["id_convenio"])
        op.create_index("idx_movimiento_fecha", "movimiento", ["fecha"])
        op.create_index("idx_movimiento_producto", "movimiento", ["id_producto"])
        op.create_index("idx_movimiento_cliente", "movimiento", ["id_cliente"])
        op.create_index("idx_movimiento_dependencia", "movimiento", ["id_dependencia"])

    if missing("productos_en_liquidacion"):
        op.create_table(
            "productos_en_liquidacion",
            sa.Column("id_producto_en_liquidacion", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("codigo", sa.String(length=50), nullable=False),
            sa.Column("id_producto", sa.Integer(), nullable=False),
            sa.Column("cantidad", sa.Numeric(15, 2), nullable=False),
            sa.Column("precio", sa.Numeric(15, 2), nullable=False),
            sa.Column("id_moneda", sa.Integer(), nullable=False),
            sa.Column("tipo_compra", sa.String(length=20), nullable=False),
            sa.Column("id_factura", sa.Integer(), nullable=True),
            sa.Column("id_venta_efectivo", sa.Integer(), nullable=True),
            sa.Column("id_anexo", sa.Integer(), nullable=True),
            sa.Column("id_liquidacion", sa.Integer(), nullable=True),
            sa.Column("liquidada", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("fecha", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("fecha_liquidacion", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("codigo", name="productos_en_liquidacion_codigo_key"),
            sa.ForeignKeyConstraint(["id_producto"], ["productos.id_producto"], name="productos_en_liquidacion_id_producto_fkey"),
            sa.ForeignKeyConstraint(["id_moneda"], ["moneda.id_moneda"], name="productos_en_liquidacion_id_moneda_fkey"),
            sa.ForeignKeyConstraint(["id_factura"], ["factura.id_factura"], name="productos_en_liquidacion_id_factura_fkey"),
            sa.ForeignKeyConstraint(["id_venta_efectivo"], ["venta_efectivo.id_venta_efectivo"], name="productos_en_liquidacion_id_venta_efectivo_fkey"),
            sa.ForeignKeyConstraint(["id_anexo"], ["anexo.id_anexo"], name="productos_en_liquidacion_id_anexo_fkey"),
            sa.ForeignKeyConstraint(["id_liquidacion"], ["liquidacion.id_liquidacion"], name="productos_en_liquidacion_id_liquidacion_fkey"),
        )


def downgrade() -> None:
    # No destructivo: en instalaciones existentes estas tablas pueden contener
    # datos históricos. La revisión solo repone tablas ausentes en bases nuevas.
    pass
