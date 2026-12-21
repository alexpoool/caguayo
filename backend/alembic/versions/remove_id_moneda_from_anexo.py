"""Remove id_moneda from anexo table

Revision ID: remove_id_moneda_from_anexo
Revises: add_precio_item_anexo_table
Create Date: 2026-06-17

"""

from alembic import op
import sqlalchemy as sa


revision = "remove_id_moneda_from_anexo"
down_revision = "add_precio_item_anexo_table"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())

    if not inspector.has_table("anexo"):
        return

    columns = {column["name"] for column in inspector.get_columns("anexo")}
    if "id_moneda" not in columns:
        # En una base nueva, la revisión inicial crea anexo sin id_moneda.
        # La columna solo se incorporaba en la ruta de actualización legacy.
        return

    # No asumir el nombre de la FK: en la ruta legacy se creó sin nombre
    # explícito y PostgreSQL pudo asignarle el nombre por convención.
    foreign_keys = inspector.get_foreign_keys("anexo")
    for foreign_key in foreign_keys:
        constrained = set(foreign_key.get("constrained_columns") or [])
        if "id_moneda" in constrained:
            constraint_name = foreign_key.get("name")
            if not constraint_name:
                raise RuntimeError(
                    "No se puede eliminar la FK de anexo.id_moneda: "
                    "el inspector no devolvió su nombre."
                )
            op.drop_constraint(
                constraint_name,
                "anexo",
                type_="foreignkey",
            )

    op.drop_column("anexo", "id_moneda")


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())

    if not inspector.has_table("anexo"):
        return

    columns = {column["name"] for column in inspector.get_columns("anexo")}
    if "id_moneda" in columns:
        return

    op.add_column("anexo", sa.Column("id_moneda", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "anexo_id_moneda_fkey",
        "anexo",
        "moneda",
        ["id_moneda"],
        ["id_moneda"],
    )
