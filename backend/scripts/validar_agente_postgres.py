"""Integración PostgreSQL aislada del agente. No usa datos ni migraciones reales.

Ejecutar desde backend: uv run --no-sync python -m scripts.validar_agente_postgres
Requiere un rol local con CONNECT a postgres y CREATEDB. Crea dos bases nuevas
desde template0 y solo elimina las que esta ejecución creó correctamente.
"""
import asyncio
import os
import secrets
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import asyncpg
from dotenv import dotenv_values
from sqlalchemy.engine import make_url


DDL = """
CREATE TABLE grupo (id_grupo integer PRIMARY KEY, nombre varchar(100) NOT NULL);
CREATE TABLE usuarios (
    id_usuario integer PRIMARY KEY, id_grupo integer NOT NULL REFERENCES grupo,
    nombre varchar(100) NOT NULL, contrasenia varchar(255) NOT NULL
);
CREATE TABLE funcionalidad (
    id_funcionalidad integer PRIMARY KEY, nombre varchar(100) NOT NULL UNIQUE
);
CREATE TABLE grupo_funcionalidad (
    id_grupo integer REFERENCES grupo, id_funcionalidad integer REFERENCES funcionalidad,
    PRIMARY KEY (id_grupo, id_funcionalidad)
);
CREATE TABLE sesion (
    id_sesion integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usuario integer REFERENCES usuarios, token varchar(500) NOT NULL UNIQUE,
    base_datos varchar(100) NOT NULL, fecha_expiracion timestamp NOT NULL
);
CREATE TABLE clientes (
    id_cliente integer PRIMARY KEY, codigo varchar(50), nombre varchar(200) NOT NULL,
    tipo_persona varchar(20), tipo_relacion varchar(20) NOT NULL,
    estado varchar(20) NOT NULL, valido boolean NOT NULL, nit varchar(20), email varchar(100)
);
CREATE TABLE moneda (
    id_moneda integer PRIMARY KEY, denominacion varchar(100) NOT NULL
);
CREATE TABLE estado_contrato (
    id_estado_contrato integer PRIMARY KEY, nombre varchar(100) NOT NULL
);
CREATE TABLE contrato (
    id_contrato integer PRIMARY KEY, codigo varchar(50), nombre varchar(300) NOT NULL,
    id_cliente integer REFERENCES clientes, id_estado integer REFERENCES estado_contrato,
    fecha date NOT NULL, vigencia date NOT NULL, monto numeric(38,2) NOT NULL,
    id_moneda integer REFERENCES moneda, texto_contrato text
);
CREATE TABLE productos (
    id_producto integer PRIMARY KEY, codigo varchar(50), nombre varchar(150) NOT NULL,
    id_subcategoria integer NOT NULL, precio_venta numeric(38,2) NOT NULL,
    moneda_venta integer REFERENCES moneda, precio_compra numeric(38,2)
);
CREATE TABLE item_anexo (
    id_item_anexo integer PRIMARY KEY, id_producto integer REFERENCES productos,
    entrada numeric(15,2) NOT NULL, vendido numeric(15,2) NOT NULL
);
CREATE TABLE tipo_movimiento (id_tipo_movimiento integer PRIMARY KEY, factor integer NOT NULL);
CREATE TABLE movimiento (
    id_movimiento integer PRIMARY KEY, id_producto integer REFERENCES productos,
    id_tipo_movimiento integer REFERENCES tipo_movimiento,
    cantidad numeric(15,2) NOT NULL, estado varchar(20) NOT NULL
);
"""

SEED = """
INSERT INTO grupo VALUES (1,'completo'),(2,'solo_productos'),(3,'sin_permisos');
INSERT INTO usuarios VALUES
    (1,1,'Usuario ficticio','!'),(2,2,'Usuario limitado','!'),(3,3,'Usuario sin permisos','!');
INSERT INTO funcionalidad VALUES
    (1,'clientes'),(2,'contratos'),(3,'productos'),(4,'reporte_existencias');
INSERT INTO grupo_funcionalidad VALUES (1,1),(1,2),(1,3),(1,4),(2,3);
INSERT INTO moneda VALUES (1,'CUP'),(2,'USD'),(3,'EUR');
INSERT INTO estado_contrato VALUES (1,'VIGENTE'),(2,'CANCELADO');
INSERT INTO productos VALUES
    (1,'P-01','Lienzo',4,10.50,1,5.00),
    (2,'P-02','Marco',4,20.00,1,8.00),
    (3,'P-03','Pincel',4,5.25,1,2.00);
INSERT INTO item_anexo VALUES (1,1,10.50,2.25);
INSERT INTO tipo_movimiento VALUES (1,1),(2,-1);
INSERT INTO movimiento VALUES
    (1,1,1,100,'confirmado'),
    (2,2,1,10.50,'confirmado'),(3,2,2,2.25,'confirmado'),
    (4,2,2,1,'pendiente');
"""

SEED_A = """
INSERT INTO clientes VALUES
    (1,'C-01','Arte A','JURIDICA','CLIENTE','ACTIVO',true,'NIT-SINTETICO','no@invalid.test'),
    (2,'C-02','Arte B','JURIDICA','AMBAS','ACTIVO',true,'NIT-SINTETICO','no@invalid.test'),
    (3,'C-03','Arte C','JURIDICA','CLIENTE','INACTIVO',true,'NIT-SINTETICO','no@invalid.test'),
    (4,'C-04','Arte proveedor','JURIDICA','PROVEEDOR','ACTIVO',true,'NIT-SINTETICO','no@invalid.test'),
    (5,'C-05','Arte %_ literal','JURIDICA','CLIENTE','ACTIVO',true,'NIT-SINTETICO','no@invalid.test');
INSERT INTO contrato VALUES
    (1,'CT-01','Contrato uno',1,1,'2026-01-01','2026-12-01',100.10,1,'TEXTO-SINTETICO'),
    (2,'CT-02','Contrato dos',1,1,'2026-01-01','2026-12-31',200.20,1,'TEXTO-SINTETICO'),
    (3,'CT-03','Contrato USD',2,1,'2026-01-01','2026-12-31',900.00,2,'TEXTO-SINTETICO'),
    (4,'CT-04','Cancelado',2,2,'2026-01-01','2026-12-31',999.00,1,'TEXTO-SINTETICO'),
    (5,'CT-05','Vencido',1,1,'2026-01-01','2026-11-30',888.00,1,'TEXTO-SINTETICO'),
    (6,'CT-06','Futuro',1,1,'2027-01-01','2027-12-31',777.00,1,'TEXTO-SINTETICO');
"""

SEED_B = """
INSERT INTO clientes VALUES
    (1,'B-01','Registro exclusivo B','JURIDICA','CLIENTE','ACTIVO',true,'NIT-SINTETICO','no@invalid.test');
"""


def configuration():
    # No se abre la base de negocio indicada por DATABASE_URL.
    raw = os.getenv("AGENT_TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not raw:
        raw = dotenv_values(".env", interpolate=False).get("DATABASE_URL")
    if not raw:
        raise RuntimeError("Configure AGENT_TEST_DATABASE_URL o DATABASE_URL local.")
    url = make_url(raw)
    if (url.get_backend_name() != "postgresql"
            or url.host not in {"localhost", "127.0.0.1", "::1"}
            or url.query or not url.username):
        raise RuntimeError("Se requiere URL PostgreSQL local sin parámetros adicionales.")
    return url.set(drivername="postgresql+asyncpg", database="postgres")


async def connect(url, database):
    return await asyncpg.connect(
        host=url.host, port=url.port or 5432, user=url.username,
        password=url.password, database=database, timeout=5, command_timeout=15,
    )


async def seed(url, database, *, first):
    conn = await connect(url, database)
    try:
        assert await conn.fetchval("SELECT current_database()") == database
        assert await conn.fetchval(
            "SELECT count(*) FROM pg_tables WHERE schemaname='public'"
        ) == 0
        async with conn.transaction():
            await conn.execute(DDL)
            await conn.execute(SEED)
            await conn.execute(SEED_A if first else SEED_B)
    finally:
        await conn.close()


async def session_token(url, tenant, user_id, *, expired=False, jwt_expired=False):
    from src.services.auth_service import create_access_token

    token = create_access_token(
        {"sub": str(user_id), "base_datos": tenant, "test_nonce": uuid4().hex},
        expires_delta=timedelta(minutes=-5 if jwt_expired else 10),
    )
    expiration = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(
        minutes=-5 if expired else 10,
    )
    conn = await connect(url, tenant)
    try:
        await conn.execute(
            "INSERT INTO sesion (id_usuario,token,base_datos,fecha_expiracion) VALUES ($1,$2,$3,$4)",
            user_id, token, tenant, expiration,
        )
    finally:
        await conn.close()
    return token


async def denied(awaitable):
    from src.agent.domain.tools import ToolDenied

    try:
        await awaitable
    except ToolDenied:
        return
    raise AssertionError("Se esperaba denegación.")


def passed(name):
    print("PASS: " + name, flush=True)


async def validate(url, a, b):
    from src.agent.application.grounded_orchestrator import GroundedOrchestrator
    from src.agent.application.tool_catalog import ToolCatalog
    from src.agent.domain.contracts import LLMResponse, TokenUsage
    from src.agent.domain.grounded import GroundedReason, GroundedStatus
    from src.agent.infrastructure.erp_tool_source import ErpToolSource
    from src.database import connection
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    token_a = await session_token(url, a, 1)
    token_b = await session_token(url, b, 1)
    limited = await session_token(url, a, 2)
    empty = await session_token(url, a, 3)
    expired = await session_token(url, a, 1, expired=True)
    jwt_expired = await session_token(url, a, 1, jwt_expired=True)
    connection.set_current_db(a)
    source = ErpToolSource(token=token_a, tenant_id=a, user_id=1)
    catalog = ToolCatalog(source)

    assert len(await catalog.available()) == 11
    limited_catalog = ToolCatalog(ErpToolSource(token=limited, tenant_id=a, user_id=2))
    assert {x["name"] for x in await limited_catalog.available()} == {
        "consultar_producto", "buscar_productos",
    }
    await denied(limited_catalog.invoke("consultar_cliente", {"id": 1}))
    await denied(limited_catalog.invoke("contar_clientes", {}))
    await denied(limited_catalog.invoke("consultar_stock_producto", {"id_producto": 1}))
    assert await ToolCatalog(ErpToolSource(token=empty, tenant_id=a, user_id=3)).available() == []
    passed("permisos por grupo, incluyendo stock con permiso doble")

    assert await ToolCatalog(ErpToolSource(token=expired, tenant_id=a, user_id=1)).available() == []
    await denied(ErpToolSource(token=jwt_expired, tenant_id=a, user_id=1).permissions())
    await denied(ErpToolSource(token=token_a, tenant_id=a, user_id=2).permissions())
    await denied(ErpToolSource(token="no-es-un-jwt", tenant_id=a, user_id=1).permissions())
    passed("JWT inválido o expirado, sesión expirada e identidad incorrecta")

    result = await catalog.invoke("consultar_cliente", {"id": 1})
    assert result.evidence.reference == "clientes:1"
    assert result.evidence.facts.nombre == "Arte A"
    assert not {"nit", "email"} & result.evidence.facts.model_dump().keys()
    assert (await catalog.invoke("consultar_cliente", {"id": 4})).evidence is None
    assert (await catalog.invoke("consultar_cliente", {"id": 999})).evidence is None
    contract = (await catalog.invoke("consultar_contrato", {"id": 1})).evidence
    assert contract.facts.monto == "100.10"
    assert "texto_contrato" not in contract.facts.model_dump()
    product = (await catalog.invoke("consultar_producto", {"id": 1})).evidence
    assert product.facts.precio_venta == "10.50"
    assert "precio_compra" not in product.facts.model_dump()
    passed("consultas puntuales y proyecciones mínimas")

    result = await catalog.invoke("buscar_clientes", {"query": "ARTE", "limit": 2})
    assert [x.record_id for x in result.matches] == [1, 2] and result.truncated
    literal = await catalog.invoke("buscar_clientes", {"query": "%_"})
    assert [x.record_id for x in literal.matches] == [5]
    injection = await catalog.invoke("buscar_clientes", {"query": "' OR 1=1 --"})
    assert not injection.matches
    exact = await catalog.invoke("buscar_productos", {"query": "p-01", "field": "codigo"})
    assert [x.record_id for x in exact.matches] == [1]
    contracts = await catalog.invoke("buscar_contratos", {"id_cliente": 1})
    assert [x.record_id for x in contracts.matches] == [1, 2, 5, 6]
    dates = {"desde": "2026-12-01", "hasta": "2026-12-31"}
    expiry = await catalog.invoke("contratos_por_vencer", dates)
    assert [x.record_id for x in expiry.matches] == [1, 2, 3, 4]
    passed("búsquedas, límites, comodines literales, parámetros e intervalo inclusivo")

    count = await catalog.invoke("contar_clientes", {"estado": "ACTIVO"})
    assert count.aggregate.facts.cantidad == 3
    assert (await catalog.invoke("contar_clientes", {"estado": "TODOS"})).aggregate.facts.cantidad == 4
    assert (await catalog.invoke("contar_contratos_por_vencer", dates)).aggregate.facts.cantidad == 4
    args = {"id_moneda": 1, "estado": "VIGENTE", "en_fecha": "2026-12-01"}
    total = (await catalog.invoke("total_contratos", args)).aggregate
    assert total.facts.cantidad == 2 and Decimal(total.facts.monto_total) == Decimal("300.30")
    assert total.facts.moneda == "CUP"
    zero = (await catalog.invoke("total_contratos", {**args, "id_moneda": 3})).aggregate
    assert zero.facts.cantidad == 0 and Decimal(zero.facts.monto_total) == 0
    assert (await catalog.invoke("total_contratos", {**args, "id_moneda": 999})).aggregate is None
    passed("conteos exactos, montos decimales por moneda y cero frente a inexistencia")

    for product_id, expected in ((1, "8.25"), (2, "8.25"), (3, "0")):
        stock = (await catalog.invoke("consultar_stock_producto", {"id_producto": product_id})).aggregate
        assert Decimal(stock.facts.stock_fisico) == Decimal(expected)
    assert (await catalog.invoke("consultar_stock_producto", {"id_producto": 999})).aggregate is None
    passed("stock de consignación sin doble conteo, movimientos confirmados y stock cero")

    # Ambas bases tienen el mismo ID de usuario y registro, pero datos distintos.
    connection.set_current_db(b)
    await denied(source.permissions())
    await denied(ErpToolSource(token=token_a, tenant_id=b, user_id=1).permissions())
    catalog_b = ToolCatalog(ErpToolSource(token=token_b, tenant_id=b, user_id=1))
    assert (await catalog_b.invoke("consultar_cliente", {"id": 1})).evidence.facts.nombre == "Registro exclusivo B"
    assert (await catalog_b.invoke("contar_clientes", {})).aggregate.facts.cantidad == 1
    connection.set_current_db(a)
    assert (await catalog.invoke("consultar_cliente", {"id": 1})).evidence.facts.nombre == "Arte A"
    # Simular un error de enrutamiento interno exclusivamente entre las dos bases temporales.
    old_engine = connection._engines[a]
    connection._engines[a] = connection._engines[b]
    try:
        await denied(source.permissions())
    finally:
        connection._engines[a] = old_engine
    passed("aislamiento entre bases, identidad JWT y comprobación de current_database()")

    try:
        async with source._authorized_transaction() as (db, permissions):
            assert "clientes" in permissions
            assert (await db.execute(text("SHOW transaction_read_only"))).scalar_one() == "on"
            assert (await db.execute(text("SHOW transaction_isolation"))).scalar_one() == "repeatable read"
            await db.execute(text("UPDATE clientes SET nombre='ESCRITURA NO PERMITIDA' WHERE id_cliente=1"))
    except DBAPIError as exc:
        assert getattr(exc.orig, "sqlstate", None) == "25006"
    else:
        raise AssertionError("PostgreSQL permitió escribir en transacción de lectura.")
    assert (await catalog.invoke("consultar_cliente", {"id": 1})).evidence.facts.nombre == "Arte A"
    passed("PostgreSQL rechaza escritura real, SQLSTATE 25006; datos intactos")

    class Provider:
        def __init__(self, *, revoke=False):
            self.calls = 0
            self.revoke = revoke

        async def generate(self, messages, options):
            self.calls += 1
            if self.calls == 1:
                answer = '{"action":"call","tool":"contar_clientes","arguments":{"estado":"ACTIVO"}}'
            else:
                if self.revoke:
                    conn = await connect(url, a)
                    try:
                        await conn.execute(
                            "DELETE FROM grupo_funcionalidad WHERE id_grupo=1 AND id_funcionalidad=1"
                        )
                    finally:
                        await conn.close()
                answer = '{"action":"answer","answer":"Hay 3 clientes activos.","citations":["E1"]}'
            return LLMResponse(
                content=answer, finish_reason="stop", latency_ms=0,
                usage=TokenUsage(prompt_tokens=0, completion_tokens=0),
            )

    model = Provider()
    result = await GroundedOrchestrator(provider=model).run(
        "¿Cuántos clientes activos tenemos?", source=source, reference_date=date(2026, 12, 1),
    )
    assert model.calls == 2 and result.status == GroundedStatus.ANSWERED
    assert result.citations[0].evidence.facts.cantidad == 3
    assert result.citations[0].evidence.reference.startswith("aggregate:")
    passed("flujo fundamentado con PostgreSQL real y modelo simulado")

    model = Provider(revoke=True)
    result = await GroundedOrchestrator(provider=model).run(
        "¿Cuántos clientes activos tenemos?", source=source, reference_date=date(2026, 12, 1),
    )
    assert result.reason == GroundedReason.ACCESS_DENIED and not result.citations
    assert "3 clientes" not in result.answer
    await denied(catalog.invoke("contar_clientes", {}))
    passed("revocación real de permisos durante la segunda inferencia")

    conn = await connect(url, a)
    try:
        await conn.execute("DELETE FROM sesion WHERE token=$1", token_a)
    finally:
        await conn.close()
    assert await catalog.available() == []
    await denied(catalog.invoke("consultar_producto", {"id": 1}))
    passed("revocación de sesión, sin reutilizar permisos en caché")


async def main():
    if not __debug__:
        raise RuntimeError("No ejecutar con Python optimizado: desactiva las aserciones.")
    url = configuration()
    suffix = uuid4().hex
    names = (f"agent_tesis_{suffix}_a", f"agent_tesis_{suffix}_b")
    created = []
    admin = await connect(url, "postgres")
    cleanup_failed = False
    try:
        assert await admin.fetchval("SELECT current_database()") == "postgres"
        for name in names:
            # Nombre generado internamente; no admite entrada de usuario.
            await admin.execute(f'CREATE DATABASE "{name}" TEMPLATE template0')
            created.append(name)
            print(f"Base temporal creada: {name}", flush=True)
        await seed(url, names[0], first=True)
        await seed(url, names[1], first=False)
        os.environ["DATABASE_URL"] = url.set(database=names[0]).render_as_string(hide_password=False)
        os.environ["AUTH_DATABASE"] = names[0]
        os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)
        os.environ["SQL_ECHO"] = "false"
        os.environ["KAFKA_ENABLED"] = "false"
        await validate(url, *names)
    finally:
        # Cerrar solo motores de las bases creadas por esta ejecución.
        connection = sys.modules.get("src.database.connection")
        if connection is not None:
            for name in created:
                engine = connection._engines.get(name)
                if engine is not None:
                    await engine.dispose()
        for name in reversed(created):
            try:
                await admin.execute(f'DROP DATABASE "{name}"')
                print(f"Base temporal eliminada: {name}", flush=True)
            except Exception:
                cleanup_failed = True
                print(f"AVISO: no se pudo eliminar la base temporal {name}", file=sys.stderr)
        await admin.close()
        if cleanup_failed:
            raise RuntimeError("Limpieza incompleta de bases temporales.")
    print("AGENT POSTGRES OK | 11 grupos de comprobaciones | modelo simulado", flush=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        # No imprimir URL, credenciales, tokens, SQL con parámetros ni trazas.
        print(f"AGENT POSTGRES FAIL | {type(exc).__name__}", file=sys.stderr)
        sys.exit(1)
