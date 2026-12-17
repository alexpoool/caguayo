"""Pagos de proyectos y cliente denormalizado en factura.

Revision ID: pagos_proyecto_fase1
Revises: rrhh_turnos_nocturnos
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision: str = "pagos_proyecto_fase1"
down_revision: Union[str, Sequence[str], None] = "rrhh_turnos_nocturnos"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("factura", sa.Column("id_cliente", sa.Integer(), nullable=True))
    op.execute(
        """
        UPDATE factura AS f
        SET id_cliente = c.id_cliente
        FROM contrato AS c
        WHERE c.id_contrato = f.id_contrato
          AND f.id_cliente IS NULL
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM factura WHERE id_cliente IS NULL) THEN
                RAISE EXCEPTION 'No se pudo derivar id_cliente para todas las facturas';
            END IF;
        END
        $$
        """
    )
    op.alter_column("factura", "id_cliente", nullable=False)
    op.create_foreign_key(
        "fk_factura_cliente_proyecto",
        "factura",
        "clientes",
        ["id_cliente"],
        ["id_cliente"],
        ondelete="RESTRICT",
    )
    op.create_index("idx_factura_cliente_proyecto", "factura", ["id_cliente"])

    op.execute(
        """
        CREATE OR REPLACE FUNCTION sincronizar_cliente_factura_proyecto()
        RETURNS trigger AS $$
        BEGIN
            SELECT id_cliente INTO NEW.id_cliente
            FROM contrato WHERE id_contrato = NEW.id_contrato;
            IF NEW.id_cliente IS NULL THEN
                RAISE EXCEPTION 'No se pudo obtener el cliente del contrato';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_factura_cliente_proyecto
        BEFORE INSERT OR UPDATE OF id_contrato, id_cliente ON factura
        FOR EACH ROW EXECUTE FUNCTION sincronizar_cliente_factura_proyecto()
        """
    )

    op.create_table(
        "pago_proyecto",
        sa.Column("id_pago_proyecto", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_cliente", sa.Integer(), nullable=False),
        sa.Column("id_moneda", sa.Integer(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("monto", sa.Numeric(15, 2), nullable=False),
        sa.Column("tipo_pago", sa.String(50), nullable=False, server_default="TRANSFERENCIA"),
        sa.Column("referencia", sa.String(100), nullable=False),
        sa.Column("referencia_normalizada", sa.String(100), nullable=False),
        sa.Column("clave_idempotencia", sa.String(100), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("estado", sa.String(30), nullable=False, server_default="PENDIENTE_DISTRIBUCION"),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("monto > 0", name="ck_pago_proyecto_monto_positivo"),
        sa.CheckConstraint(
            "estado IN ('PENDIENTE_DISTRIBUCION', 'APLICADO', 'ANULADO')",
            name="ck_pago_proyecto_estado",
        ),
        sa.ForeignKeyConstraint(["id_cliente"], ["clientes.id_cliente"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["id_moneda"], ["moneda.id_moneda"]),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
        sa.UniqueConstraint("referencia_normalizada", name="uq_pago_proyecto_referencia_normalizada"),
        sa.UniqueConstraint("clave_idempotencia", name="uq_pago_proyecto_idempotencia"),
    )
    op.create_index(
        "idx_pago_proyecto_cliente_moneda",
        "pago_proyecto",
        ["id_cliente", "id_moneda"],
    )

    op.create_table(
        "distribucion_pago",
        sa.Column("id_distribucion", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_pago_proyecto", sa.Integer(), nullable=False),
        sa.Column("id_factura", sa.Integer(), nullable=False),
        sa.Column("monto_aplicado", sa.Numeric(15, 2), nullable=False),
        sa.Column("fecha_aplicacion", sa.Date(), nullable=False),
        sa.Column("clave_idempotencia", sa.String(150), nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("monto_aplicado > 0", name="ck_distribucion_pago_monto_positivo"),
        sa.ForeignKeyConstraint(
            ["id_pago_proyecto"],
            ["pago_proyecto.id_pago_proyecto"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["id_factura"], ["factura.id_factura"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
        sa.UniqueConstraint("clave_idempotencia", name="uq_distribucion_pago_idempotencia"),
    )
    op.create_index("idx_distribucion_pago_factura", "distribucion_pago", ["id_factura"])
    op.create_index("idx_distribucion_pago_pago", "distribucion_pago", ["id_pago_proyecto"])

    op.create_table(
        "auditoria_pago_proyecto",
        sa.Column("id_auditoria", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_pago_proyecto", sa.Integer(), nullable=False),
        sa.Column("accion", sa.String(40), nullable=False),
        sa.Column("detalle", JSONB(), nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(
            ["id_pago_proyecto"],
            ["pago_proyecto.id_pago_proyecto"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
    )
    op.create_index(
        "idx_auditoria_pago_proyecto_pago",
        "auditoria_pago_proyecto",
        ["id_pago_proyecto"],
    )
    op.create_index(
        "idx_auditoria_pago_proyecto_fecha",
        "auditoria_pago_proyecto",
        ["creado_en"],
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION impedir_cambio_auditoria_pago_proyecto()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'La auditoría de pagos es inmutable';
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_auditoria_pago_proyecto_inmutable
        BEFORE UPDATE OR DELETE ON auditoria_pago_proyecto
        FOR EACH ROW EXECUTE FUNCTION impedir_cambio_auditoria_pago_proyecto()
        """
    )

    op.execute(
        """
        INSERT INTO funcionalidad (nombre)
        VALUES ('pagos_consultar'), ('pagos_registrar')
        ON CONFLICT (nombre) DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_auditoria_pago_proyecto_inmutable ON auditoria_pago_proyecto")
    op.execute("DROP FUNCTION IF EXISTS impedir_cambio_auditoria_pago_proyecto()")
    op.drop_index("idx_auditoria_pago_proyecto_fecha", table_name="auditoria_pago_proyecto")
    op.drop_index("idx_auditoria_pago_proyecto_pago", table_name="auditoria_pago_proyecto")
    op.drop_table("auditoria_pago_proyecto")
    op.execute("DELETE FROM grupo_funcionalidad WHERE id_funcionalidad IN (SELECT id_funcionalidad FROM funcionalidad WHERE nombre IN ('pagos_consultar', 'pagos_registrar'))")
    op.execute("DELETE FROM funcionalidad WHERE nombre IN ('pagos_consultar', 'pagos_registrar')")
    op.drop_index("idx_distribucion_pago_pago", table_name="distribucion_pago")
    op.drop_index("idx_distribucion_pago_factura", table_name="distribucion_pago")
    op.drop_table("distribucion_pago")
    op.drop_index("idx_pago_proyecto_cliente_moneda", table_name="pago_proyecto")
    op.drop_table("pago_proyecto")
    op.execute("DROP TRIGGER IF EXISTS trg_factura_cliente_proyecto ON factura")
    op.execute("DROP FUNCTION IF EXISTS sincronizar_cliente_factura_proyecto()")
    op.drop_index("idx_factura_cliente_proyecto", table_name="factura")
    op.drop_constraint("fk_factura_cliente_proyecto", "factura", type_="foreignkey")
    op.drop_column("factura", "id_cliente")
