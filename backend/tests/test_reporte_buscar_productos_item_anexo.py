"""Tests de integración para buscar_productos_item_anexo (SQL real en SQLite).

El buscador del reporte de movimientos por producto consulta `item_anexo`:
  - Devuelve productos ÚNICOS (varios items del mismo producto = 1 opción).
  - Busca por nombre, código de producto y código de item (ILIKE).
  - Incluye productos agotados (entrada - vendido = 0): el reporte es histórico.
  - Excluye productos sin ningún registro en item_anexo.
"""

import pytest
from sqlalchemy import Column, Integer, Table
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import CreateTable

from src.models.item_anexo import ItemAnexo
from src.models.movimiento import Movimiento
from src.models.producto import Productos
from src.services.reportes_service import buscar_productos_item_anexo


def _stub_fk_targets(tables):
    """Registra destinos de FK no cargados para configurar los mappers.

    La prueba ejercita solo ``Productos``, ``ItemAnexo`` y ``Movimiento``; no
    consulta ni crea las tablas referenciadas por sus claves foráneas.
    """
    metadata = tables[0].metadata
    for table in tables:
        for column in table.columns:
            for fk in column.foreign_keys:
                target_table, target_column = fk.target_fullname.rsplit(".", 1)
                if target_table not in metadata.tables:
                    Table(
                        target_table,
                        metadata,
                        Column(target_column, Integer, primary_key=True),
                    )


@pytest.fixture
async def db():
    model_tables = (
        Productos.__table__,
        ItemAnexo.__table__,
        Movimiento.__table__,
    )
    _stub_fk_targets(model_tables)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        # Crear solo las tablas necesarias para esta prueba, sin FKs hacia
        # tablas de otros módulos fuera del alcance de la prueba.
        for table in model_tables:
            await conn.execute(
                CreateTable(table, include_foreign_key_constraints=[])
            )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()


@pytest.fixture
async def datos_base(db):
    """3 productos: P001 y P002 tienen item_anexo, P003 no tiene ninguno."""
    db.add_all([
        Productos(id_producto=1, codigo="P001", nombre="Producto Uno",
                  id_subcategoria=1, moneda_compra=1, moneda_venta=1,
                  precio_compra=2, precio_venta=0, precio_minimo=0),
        Productos(id_producto=2, codigo="P002", nombre="Producto Dos",
                  id_subcategoria=1, moneda_compra=1, moneda_venta=1,
                  precio_compra=2, precio_venta=0, precio_minimo=0),
        Productos(id_producto=3, codigo="P003", nombre="Sin Item Propio",
                  id_subcategoria=1, moneda_compra=1, moneda_venta=1,
                  precio_compra=2, precio_venta=0, precio_minimo=0),
    ])
    await db.flush()
    db.add_all([
        # Agotado (entrada == vendido): debe seguir apareciendo en el histórico
        ItemAnexo(id_item_anexo=1, id_anexo=1, id_producto=1, entrada=10,
                  vendido=10, precio_compra=1, precio_venta=2, id_moneda=1,
                  codigo="001.001.9001", a_vender=False),
        ItemAnexo(id_item_anexo=2, id_anexo=1, id_producto=1, entrada=5,
                  vendido=1, precio_compra=1, precio_venta=2, id_moneda=1,
                  codigo="001.001.9002", a_vender=True),
        ItemAnexo(id_item_anexo=3, id_anexo=2, id_producto=2, entrada=3,
                  vendido=0, precio_compra=1, precio_venta=2, id_moneda=1,
                  codigo="001.002.9003", a_vender=True),
    ])
    db.add_all([
        Movimiento(id_movimiento=1, id_tipo_movimiento=1, id_dependencia=1,
                   id_producto=1, cantidad=1, estado="confirmado"),
        Movimiento(id_movimiento=2, id_tipo_movimiento=1, id_dependencia=1,
                   id_producto=2, cantidad=1, estado="confirmado"),
        Movimiento(id_movimiento=3, id_tipo_movimiento=1, id_dependencia=2,
                   id_producto=1, cantidad=1, estado="confirmado"),
    ])
    await db.commit()


async def test_devuelve_productos_unicos_y_excluye_sin_item(db, datos_base):
    """Dos items del mismo producto = 1 opción; P003 (sin item_anexo) no sale."""
    productos = await buscar_productos_item_anexo(db, 1)

    assert [p["id_producto"] for p in productos] == [2, 1]  # orden por nombre
    assert productos[0]["nombre"] == "Producto Dos"
    assert productos[1]["nombre"] == "Producto Uno"
    assert all(p["codigo"] for p in productos)


async def test_incluye_productos_agotados(db, datos_base):
    """P001 tiene un item con stock 0: el reporte es histórico, debe listarlos."""
    productos = await buscar_productos_item_anexo(db, 1, "Producto Uno")

    assert [p["id_producto"] for p in productos] == [1]


async def test_busca_por_nombre_case_insensitive(db, datos_base):
    assert [p["id_producto"] for p in await buscar_productos_item_anexo(db, 1, "uno")] == [1]
    assert [p["id_producto"] for p in await buscar_productos_item_anexo(db, 1, "UNO")] == [1]


async def test_busca_por_codigo_producto(db, datos_base):
    assert [p["id_producto"] for p in await buscar_productos_item_anexo(db, 1, "P002")] == [2]


async def test_busca_por_codigo_item(db, datos_base):
    """El código de item_anexo (001.002.9003) también es buscable."""
    assert [p["id_producto"] for p in await buscar_productos_item_anexo(db, 1, "9003")] == [2]


async def test_sin_coincidencias_devuelve_vacio(db, datos_base):
    assert await buscar_productos_item_anexo(db, 1, "no-existe-999") == []


async def test_respeta_el_limite(db, datos_base):
    productos = await buscar_productos_item_anexo(db, 1, limite=1)

    assert len(productos) == 1
    assert productos[0]["nombre"] == "Producto Dos"
