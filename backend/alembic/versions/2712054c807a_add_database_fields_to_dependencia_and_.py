"""add database fields to dependencia and create sesion table

Revision ID: 2712054c807a
Revises: a9d239ce0765
Create Date: 2026-03-01 12:24:01.451108
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "2712054c807a"
down_revision: Union[str, None] = "a9d239ce0765"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Algunas ramas históricas ya crean host, puerto y base_datos en
    # 26bae45686ea; otras llegan aquí desde un esquema legado que no los tiene.
    # Comprobar cada columna evita duplicados sin omitir los campos restantes.
    inspector = sa.inspect(op.get_bind())
    columnas = {columna["name"] for columna in inspector.get_columns("dependencia")}
    columnas_nuevas = (
        ("host", sa.String(length=100), "localhost"),
        ("puerto", sa.Integer(), "5432"),
        ("usuario", sa.String(length=100), None),
        ("contrasenia", sa.String(length=255), None),
        ("base_datos", sa.String(length=100), None),
    )
    for nombre, tipo, valor_defecto in columnas_nuevas:
        if nombre not in columnas:
            op.add_column(
                "dependencia",
                sa.Column(
                    nombre,
                    tipo,
                    nullable=True,
                    server_default=valor_defecto,
                ),
            )

    op.execute(
        "UPDATE dependencia SET base_datos = 'caguayo_inventario' "
        "WHERE base_datos IS NULL"
    )
    op.alter_column("dependencia", "base_datos", nullable=False)

    # Crear sesiones solo si todavía no existen en el esquema de origen.
    if not sa.inspect(op.get_bind()).has_table("sesion"):
        op.create_table(
            "sesion",
            sa.Column("id_sesion", sa.Integer(), nullable=False),
            sa.Column("id_usuario", sa.Integer(), nullable=False),
            sa.Column("token", sa.String(length=500), nullable=False),
            sa.Column("base_datos", sa.String(length=100), nullable=False),
            sa.Column("fecha_login", sa.DateTime(), nullable=False),
            sa.Column("fecha_expiracion", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"]),
            sa.PrimaryKeyConstraint("id_sesion"),
            sa.UniqueConstraint("token"),
        )


def downgrade() -> None:
    # host, puerto y base_datos también forman parte del esquema creado por
    # 26bae45686ea; no se eliminan aquí porque no pertenecen exclusivamente
    # a esta revisión. La tabla sesion sí se revierte junto con sus campos
    # auxiliares cuando se hace downgrade de esta revisión.
    if sa.inspect(op.get_bind()).has_table("sesion"):
        op.drop_table("sesion")

    columnas = {
        columna["name"]
        for columna in sa.inspect(op.get_bind()).get_columns("dependencia")
    }
    for nombre in ("contrasenia", "usuario"):
        if nombre in columnas:
            op.drop_column("dependencia", nombre)
