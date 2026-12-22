from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.models import TipoMovimiento
from src.services import documento_stock_service as service


class _Result:
    def __init__(self, row):
        self.row = row

    def first(self):
        return self.row


class _Session:
    def __init__(self, tipo, records):
        self.tipo = tipo
        self.records = records
        self.added = []
        self.flushes = 0

    async def exec(self, statement):
        return _Result(self.tipo)

    async def get(self, model, record_id):
        return self.records.get((model.__name__, record_id))

    def add(self, value):
        self.added.append(value)

    async def flush(self):
        self.flushes += 1


def _detail(detail_id, product, dependency, annex, item=None):
    return SimpleNamespace(
        id_detalle=detail_id,
        id_producto=product,
        id_dependencia=dependency,
        id_anexo=annex,
        id_item_anexo=item,
        cantidad=Decimal("2.00"),
        precio_unitario=Decimal("8.50"),
    )


@pytest.mark.asyncio
async def test_compra_registra_una_entrada_por_linea_y_respeta_origen(monkeypatch):
    tipo = TipoMovimiento(id_tipo_movimiento=1, tipo="compra", factor=1)
    records = {
        ("Dependencia", 10): SimpleNamespace(id_dependencia=10),
        ("Dependencia", 20): SimpleNamespace(id_dependencia=20),
        ("Anexo", 1): SimpleNamespace(id_anexo=1),
        ("Anexo", 7): SimpleNamespace(id_anexo=7),
        ("ItemAnexo", 909): SimpleNamespace(
            id_item_anexo=909, id_producto=202, id_anexo=7
        ),
    }
    db = _Session(tipo, records)
    applied = []
    snapshots = []

    async def apply(db_arg, movimiento):
        applied.append(movimiento)

    async def snapshot(db_arg, movimiento, factor):
        snapshots.append((movimiento, factor))

    monkeypatch.setattr(service.StockService, "aplicar_movimiento", apply)
    monkeypatch.setattr(service.SaldoService, "registrar_confirmacion", snapshot)

    await service.registrar_lineas_en_stock(
        db,
        detalles=[
            _detail(11, 101, 10, 1),
            _detail(12, 202, 20, 7, 909),
        ],
        tipo="compra",
        id_cliente=55,
        fecha=None,
        codigo_documento="COMPRA-3",
    )

    assert len(applied) == 2
    assert [(m.id_producto, m.id_dependencia, m.id_anexo, m.id_item_anexo) for m in applied] == [
        (101, 10, 1, None),
        (202, 20, 7, 909),
    ]
    assert all(m.estado == "confirmado" for m in applied)
    assert all(m.stock_aplicado for m in applied)
    assert [factor for _, factor in snapshots] == [1, 1]


@pytest.mark.asyncio
async def test_venta_sin_dependencia_no_crea_movimientos(monkeypatch):
    tipo = TipoMovimiento(id_tipo_movimiento=2, tipo="venta", factor=-1)
    db = _Session(tipo, {("Anexo", 1): SimpleNamespace(id_anexo=1)})

    async def unexpected(*args, **kwargs):
        raise AssertionError("No debe aplicar stock sin dependencia")

    monkeypatch.setattr(service.StockService, "aplicar_movimiento", unexpected)

    with pytest.raises(ValueError, match="no tiene dependencia"):
        await service.registrar_lineas_en_stock(
            db,
            detalles=[_detail(1, 101, None, 1)],
            tipo="venta",
            id_cliente=55,
            fecha=None,
            codigo_documento="VENTA-4",
        )

    assert db.added == []


@pytest.mark.asyncio
async def test_venta_valida_stock_del_origen_exacto(monkeypatch):
    tipo = TipoMovimiento(id_tipo_movimiento=2, tipo="venta", factor=-1)
    records = {
        ("Dependencia", 10): SimpleNamespace(id_dependencia=10),
        ("Anexo", 7): SimpleNamespace(id_anexo=7),
        ("ItemAnexo", 909): SimpleNamespace(
            id_item_anexo=909, id_producto=101, id_anexo=7
        ),
    }
    db = _Session(tipo, records)
    validated = []
    applied = []

    async def validate(db_arg, movimiento):
        validated.append(movimiento)
        return Decimal("1.00")

    async def apply(db_arg, movimiento):
        applied.append(movimiento)

    monkeypatch.setattr(service.StockService, "validar_salida", validate)
    monkeypatch.setattr(service.StockService, "aplicar_movimiento", apply)

    with pytest.raises(ValueError, match="Stock insuficiente"):
        await service.registrar_lineas_en_stock(
            db,
            detalles=[_detail(2, 101, 10, 7, 909)],
            tipo="venta",
            id_cliente=55,
            fecha=None,
            codigo_documento="VENTA-5",
        )

    assert len(validated) == 1
    assert applied == []
