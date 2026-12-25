"""Fixtures aisladas para pruebas contables PostgreSQL.

Toda escritura queda dentro de una transacción externa revertida. Solo se
admite la base desechable caguayo_documental_test.
"""
from __future__ import annotations

import os
from datetime import date
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool


@pytest_asyncio.fixture
async def contabilidad_db():
    raw = os.environ.get("DATABASE_URL")
    if not raw:
        pytest.skip("DATABASE_URL no configurada")
    url = make_url(raw)
    if url.get_backend_name() != "postgresql" or url.database != "caguayo_documental_test":
        pytest.fail("Solo se permite PostgreSQL caguayo_documental_test")

    engine = create_async_engine(raw, poolclass=NullPool)
    try:
        async with engine.connect() as conn:
            outer = await conn.begin()
            try:
                async with AsyncSession(
                    bind=conn,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                ) as db:
                    token = uuid4().hex
                    hoy = date.today()
                    grupo_id = (await db.execute(text("""
                        INSERT INTO grupo (nombre, descripcion)
                        VALUES (:nombre, 'Grupo temporal de validación contable')
                        RETURNING id_grupo
                    """), {"nombre": "pytest-contabilidad-" + token})).scalar_one()
                    usuario_id = (await db.execute(text("""
                        INSERT INTO usuarios
                            (ci, nombre, primer_apellido, cargo, alias, contrasenia, id_grupo)
                        VALUES (:ci, 'Usuario', 'Contabilidad', 'Pruebas', :alias,
                                'hash-no-utilizable', :grupo)
                        RETURNING id_usuario
                    """), {
                        "ci": "T" + token[:18],
                        "alias": "pytest-cont-" + token[:35],
                        "grupo": grupo_id,
                    })).scalar_one()
                    moneda_id = (await db.execute(text("""
                        INSERT INTO moneda (nombre, denominacion, simbolo)
                        VALUES (:nombre, 'Moneda de pruebas', 'PC')
                        RETURNING id_moneda
                    """), {"nombre": "pytest-cont-" + token[:35]})).scalar_one()
                    cliente_id = (await db.execute(text("""
                        INSERT INTO clientes
                            (nombre, nit, fecha_registro, codigo, tipo_relacion, estado)
                        VALUES (:nombre, :nit, :fecha, :codigo, 'CLIENTE', 'ACTIVO')
                        RETURNING id_cliente
                    """), {
                        "nombre": "Cliente pytest " + token[:8],
                        "nit": "T" + token[:18],
                        "fecha": hoy,
                        "codigo": "PCT-" + token[:30],
                    })).scalar_one()
                    yield db, usuario_id, cliente_id, moneda_id
            finally:
                if outer.is_active:
                    await outer.rollback()
    finally:
        await engine.dispose()
