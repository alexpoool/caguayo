"""Contracts for the unified stock table model (no database required)."""

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, UniqueConstraint

from src.models import Stock


def test_stock_origin_is_the_annex_and_item_is_optional():
    table = Stock.__table__

    assert table.c.id_anexo.nullable is False
    assert table.c.id_item_anexo.nullable is True


def test_stock_has_product_dependency_and_annex_foreign_keys():
    table = Stock.__table__
    foreign_keys = {
        (fk.parent.name, fk.target_fullname)
        for constraint in table.foreign_key_constraints
        for fk in constraint.elements
    }

    assert ("id_producto", "productos.id_producto") in foreign_keys
    assert ("id_dependencia", "dependencia.id_dependencia") in foreign_keys
    assert ("id_anexo", "anexo.id_anexo") in foreign_keys


def test_item_anexo_reference_is_optional_but_must_match_product_and_annex():
    table = Stock.__table__
    composite = next(
        constraint
        for constraint in table.foreign_key_constraints
        if constraint.name == "fk_stock_item_anexo_producto_anexo"
    )

    assert [column.name for column in composite.columns] == [
        "id_item_anexo",
        "id_producto",
        "id_anexo",
    ]
    assert [element.target_fullname for element in composite.elements] == [
        "item_anexo.id_item_anexo",
        "item_anexo.id_producto",
        "item_anexo.id_anexo",
    ]


def test_stock_prevents_negative_quantities_and_duplicate_origin_rows():
    table = Stock.__table__
    checks = [c for c in table.constraints if isinstance(c, CheckConstraint)]
    indexes = {index.name: index for index in table.indexes}

    assert any("cantidad >= 0" in str(check.sqltext) for check in checks)
    assert indexes["uq_stock_producto_dependencia_anexo_sin_item"].unique
    assert indexes["uq_stock_producto_dependencia_item_anexo"].unique
    assert "id_item_anexo IS NULL" in str(
        indexes["uq_stock_producto_dependencia_anexo_sin_item"].dialect_options[
            "postgresql"
        ]["where"]
    )
    assert "id_item_anexo IS NOT NULL" in str(
        indexes["uq_stock_producto_dependencia_item_anexo"].dialect_options[
            "postgresql"
        ]["where"]
    )
