from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.models.stock import Stock
from src.services.stock_service import StockService


class _Result:
    def __init__(self, row=None):
        self.row = row

    def first(self):
        return self.row


class _Session:
    def __init__(self, row=None):
        self.row = row
        self.added = []
        self.flushed = False

    def get_bind(self):
        return SimpleNamespace(dialect=SimpleNamespace(name="sqlite"))

    async def exec(self, statement):
        return _Result(self.row)

    def add(self, row):
        self.added.append(row)

    async def flush(self):
        self.flushed = True


def _movement(factor=1, cantidad="4.00", id_anexo=None, id_item_anexo=None):
    return SimpleNamespace(
        id_producto=12,
        id_dependencia=3,
        id_anexo=id_anexo,
        id_item_anexo=id_item_anexo,
        cantidad=Decimal(cantidad),
        tipo_movimiento=SimpleNamespace(factor=factor),
    )


@pytest.mark.asyncio
async def test_aplicar_entrada_crea_stock_en_anexo_interno_por_defecto():
    db = _Session()

    result = await StockService.aplicar_movimiento(db, _movement())

    assert result == Decimal("4.00")
    assert len(db.added) == 1
    stock = db.added[0]
    assert isinstance(stock, Stock)
    assert stock.id_producto == 12
    assert stock.id_dependencia == 3
    assert stock.id_anexo == 1
    assert stock.id_item_anexo is None
    assert stock.cantidad == Decimal("4.00")
    assert db.flushed


@pytest.mark.asyncio
async def test_aplicar_salida_impide_stock_negativo():
    db = _Session()

    with pytest.raises(ValueError, match="Stock insuficiente"):
        await StockService.aplicar_movimiento(db, _movement(factor=-1))

    assert db.added == []


@pytest.mark.asyncio
async def test_aplicar_salida_actualiza_saldo_existente():
    stock = Stock(
        id_producto=12,
        id_dependencia=3,
        id_anexo=8,
        cantidad=Decimal("7.00"),
    )
    db = _Session(stock)

    result = await StockService.aplicar_movimiento(
        db, _movement(factor=-1, cantidad="2.50", id_anexo=8)
    )

    assert result == Decimal("4.50")
    assert stock.cantidad == Decimal("4.50")
    assert db.added == [stock]


@pytest.mark.asyncio
async def test_reverso_invierte_el_delta_sin_cambiar_origen():
    db = _Session()

    result = await StockService.aplicar_movimiento(
        db, _movement(factor=-1, cantidad="2.00", id_anexo=9, id_item_anexo=44),
        reverso=True,
    )

    assert result == Decimal("2.00")
    stock = db.added[0]
    assert stock.id_anexo == 9
    assert stock.id_item_anexo == 44
    assert stock.cantidad == Decimal("2.00")
