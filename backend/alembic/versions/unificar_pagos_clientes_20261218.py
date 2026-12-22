"""Unifica los cobros de facturas generales y de servicios.

Revision ID: unificar_pagos_clientes_20261218
Revises: a0903f7c546a
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "unificar_pagos_clientes_20261218"
down_revision: Union[str, Sequence[str], None] = "a0903f7c546a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Las liquidaciones de RR. HH. no representan cobros a clientes.
    # Eliminar primero cualquier FK y después la referencia heredada.
    op.execute(
        """
        DO $$
        DECLARE
            constraint_name text;
        BEGIN
            IF to_regclass('persona_liquidacion') IS NOT NULL
               AND EXISTS (
                   SELECT 1
                   FROM information_schema.columns
                   WHERE table_schema = current_schema()
                     AND table_name = 'persona_liquidacion'
                     AND column_name = 'id_pago'
               )
            THEN
                FOR constraint_name IN
                    SELECT conname
                    FROM pg_constraint
                    WHERE conrelid = 'persona_liquidacion'::regclass
                      AND contype = 'f'
                      AND pg_get_constraintdef(oid) LIKE '%(id_pago)%'
                LOOP
                    EXECUTE format(
                        'ALTER TABLE persona_liquidacion DROP CONSTRAINT %I',
                        constraint_name
                    );
                END LOOP;
                ALTER TABLE persona_liquidacion DROP COLUMN id_pago;
            END IF;
        END
        $$;
        """
    )

    # Retirar el sistema exclusivo de proyectos y los dos sistemas antiguos
    # de pagos por factura. No se conservan pagos históricos por decisión
    # funcional: el nuevo registro comienza sin saldos heredados.
    op.execute("DROP TABLE IF EXISTS auditoria_pago_proyecto CASCADE")
    op.execute("DROP TABLE IF EXISTS distribucion_pago CASCADE")
    op.execute("DROP TABLE IF EXISTS pago_proyecto CASCADE")
    op.execute("DROP TABLE IF EXISTS pago_factura_servicio CASCADE")
    op.execute("DROP TABLE IF EXISTS pago CASCADE")

    # factura.id_cliente fue una desnormalización exclusiva del sistema
    # anterior de pagos de proyectos. El cliente se resuelve desde contrato.
    op.execute(
        "DROP TRIGGER IF EXISTS trg_factura_cliente_proyecto ON factura"
    )
    op.execute(
        "DROP FUNCTION IF EXISTS sincronizar_cliente_factura_proyecto()"
    )
    op.execute("ALTER TABLE factura DROP COLUMN IF EXISTS id_cliente")

    # Los contadores anteriores no tienen distribución verificable en el
    # nuevo modelo. Se reinician para que no existan cobros fantasma.
    op.execute("UPDATE factura SET pago_actual = 0")
    op.execute("UPDATE factura_servicio SET pagado = 0")

    # Antes de crear obligaciones cobrables, asegurar que toda factura de
    # servicio aprobada pueda resolver cliente y moneda por su etapa/proyecto.
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM factura_servicio fs
                LEFT JOIN certificacion c
                    ON c.id_certificacion = fs.id_certificacion
                LEFT JOIN etapas e
                    ON e.id_etapa = COALESCE(fs.id_etapa, c.id_etapa)
                LEFT JOIN proyectos_servicio ps
                    ON ps.id_proyecto_servicio = e.id_proyecto_servicio
                WHERE fs.tipo = 'FACTURA'
                  AND fs.estado = 'APROBADA'
                  AND (ps.id_cliente IS NULL OR fs.id_moneda IS NULL)
            ) THEN
                RAISE EXCEPTION
                    'Hay facturas de servicio aprobadas sin cliente resoluble o moneda; corríjalas antes de unificar los pagos';
            END IF;
        END
        $$;
        """
    )

    op.create_table(
        "pago",
        sa.Column("id_pago", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_cliente", sa.Integer(), nullable=False),
        sa.Column("id_moneda", sa.Integer(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("monto", sa.Numeric(15, 2), nullable=False),
        sa.Column(
            "tipo_pago",
            sa.String(50),
            nullable=False,
            server_default="TRANSFERENCIA",
        ),
        sa.Column("referencia", sa.String(100), nullable=False),
        sa.Column("referencia_normalizada", sa.String(100), nullable=False),
        sa.Column("clave_idempotencia", sa.String(100), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column(
            "estado",
            sa.String(20),
            nullable=False,
            server_default="APLICADO",
        ),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("monto > 0", name="ck_pago_monto_positivo"),
        sa.ForeignKeyConstraint(
            ["id_cliente"], ["clientes.id_cliente"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["id_moneda"], ["moneda.id_moneda"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["id_usuario"], ["usuarios.id_usuario"], ondelete="RESTRICT"
        ),
        sa.UniqueConstraint(
            "referencia_normalizada",
            name="uq_pago_referencia_normalizada",
        ),
        sa.UniqueConstraint(
            "clave_idempotencia",
            name="uq_pago_clave_idempotencia",
        ),
    )
    op.create_index(
        "idx_pago_cliente_moneda_fecha",
        "pago",
        ["id_cliente", "id_moneda", "fecha"],
    )

    op.create_table(
        "factura_cobro",
        sa.Column(
            "id_factura_cobro",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("tipo_origen", sa.String(30), nullable=False),
        sa.Column("id_factura", sa.Integer(), nullable=True),
        sa.Column("id_factura_servicio", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "(tipo_origen = 'FACTURA' AND id_factura IS NOT NULL "
            "AND id_factura_servicio IS NULL) OR "
            "(tipo_origen = 'FACTURA_SERVICIO' AND id_factura IS NULL "
            "AND id_factura_servicio IS NOT NULL)",
            name="ck_factura_cobro_origen_exclusivo",
        ),
        sa.ForeignKeyConstraint(
            ["id_factura"], ["factura.id_factura"]
        ),
        sa.ForeignKeyConstraint(
            ["id_factura_servicio"],
            ["factura_servicio.id_factura_servicio"],
        ),
        sa.UniqueConstraint(
            "id_factura",
            name="uq_factura_cobro_factura",
        ),
        sa.UniqueConstraint(
            "id_factura_servicio",
            name="uq_factura_cobro_factura_servicio",
        ),
    )

    op.create_table(
        "distribucion_pago",
        sa.Column(
            "id_distribucion",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("id_pago", sa.Integer(), nullable=False),
        sa.Column("id_factura_cobro", sa.Integer(), nullable=False),
        sa.Column("monto_aplicado", sa.Numeric(15, 2), nullable=False),
        sa.Column("fecha_aplicacion", sa.Date(), nullable=False),
        sa.Column("clave_idempotencia", sa.String(150), nullable=False),
        sa.Column("id_usuario", sa.Integer(), nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "monto_aplicado > 0",
            name="ck_distribucion_pago_monto_positivo",
        ),
        sa.ForeignKeyConstraint(["id_pago"], ["pago.id_pago"]),
        sa.ForeignKeyConstraint(
            ["id_factura_cobro"],
            ["factura_cobro.id_factura_cobro"],
        ),
        sa.ForeignKeyConstraint(
            ["id_usuario"], ["usuarios.id_usuario"]
        ),
        sa.UniqueConstraint(
            "id_pago",
            "id_factura_cobro",
            name="uq_distribucion_pago_pago_factura",
        ),
        sa.UniqueConstraint(
            "clave_idempotencia",
            name="uq_distribucion_pago_idempotencia",
        ),
    )
    op.create_index(
        "idx_distribucion_pago_factura_cobro",
        "distribucion_pago",
        ["id_factura_cobro"],
    )

    # Crear una obligación por cada factura actualmente cobrable.
    op.execute(
        """
        INSERT INTO factura_cobro (tipo_origen, id_factura)
        SELECT 'FACTURA', f.id_factura
        FROM factura f
        WHERE f.tipo = 'FACTURA'
          AND f.estado = 'ACTIVA'
        """
    )
    op.execute(
        """
        INSERT INTO factura_cobro (tipo_origen, id_factura_servicio)
        SELECT 'FACTURA_SERVICIO', fs.id_factura_servicio
        FROM factura_servicio fs
        WHERE fs.tipo = 'FACTURA'
          AND fs.estado = 'APROBADA'
        """
    )

    # Permisos del módulo nuevo. Si ya existen, se mantienen sin duplicarlos.
    op.execute(
        """
        INSERT INTO funcionalidad (nombre)
        VALUES ('pagos_consultar'), ('pagos_registrar')
        ON CONFLICT (nombre) DO NOTHING
        """
    )


def downgrade() -> None:
    raise RuntimeError(
        "Esta migración elimina deliberadamente los pagos históricos "
        "y reinicia los contadores antiguos; no existe un downgrade "
        "seguro que pueda reconstruir esos datos."
    )
