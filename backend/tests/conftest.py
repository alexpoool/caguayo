import os

# Los tests que importan src.services arrastran auth_service, que exige
# SECRET_KEY al importarse. Default solo para el entorno de pruebas.
os.environ.setdefault("SECRET_KEY", "test-secret")

import pytest
import pytest_asyncio
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from src.database.connection import DATABASE_URL, get_session, get_auth_session


@pytest.fixture(scope="session", autouse=True)
def preparar_admin_de_pruebas_en_bd_desechable():
    """Prepara credenciales reproducibles solo en la BD desechable del runner.

    No toca instalaciones normales: exige simultáneamente el nombre de BD
    canónico en DATABASE_URL y CAGUAYO_TEST_DB_NAME.
    """
    from uuid import uuid4
    import asyncio
    import bcrypt
    from sqlalchemy import text
    from sqlalchemy.engine import make_url

    esperado = "caguayo_documental_test"
    url = make_url(DATABASE_URL)
    if (
        os.environ.get("CAGUAYO_TEST_DB_NAME") != esperado
        or url.get_backend_name() != "postgresql"
        or url.database != esperado
        or os.environ.get("AUTH_DATABASE") != esperado
    ):
        yield
        return

    async def _preparar():
        engine = create_async_engine(DATABASE_URL, poolclass=NullPool)
        try:
            async with engine.begin() as conn:
                grupo_id = (await conn.execute(text(
                    "SELECT id_grupo FROM grupo ORDER BY id_grupo LIMIT 1"
                ))).scalar_one_or_none()
                if grupo_id is None:
                    grupo_id = (await conn.execute(text("""
                        INSERT INTO grupo (nombre, descripcion)
                        VALUES ('pytest-admin', 'Grupo temporal de pruebas automatizadas')
                        RETURNING id_grupo
                    """))).scalar_one()

                password_hash = bcrypt.hashpw(
                    b"admin123", bcrypt.gensalt()
                ).decode("utf-8")
                admin_id = (await conn.execute(text(
                    "SELECT id_usuario FROM usuarios WHERE alias = 'admin'"
                ))).scalar_one_or_none()
                if admin_id is None:
                    token = uuid4().hex[:18].upper()
                    admin_id = (await conn.execute(text("""
                        INSERT INTO usuarios
                            (ci, nombre, primer_apellido, cargo, alias,
                             contrasenia, id_grupo)
                        VALUES (:ci, 'Administrador', 'Pruebas',
                                'Administrador de pruebas', 'admin',
                                :password, :grupo)
                        RETURNING id_usuario
                    """), {
                        "ci": "PT" + token,
                        "password": password_hash,
                        "grupo": grupo_id,
                    })).scalar_one()
                else:
                    await conn.execute(text("""
                        UPDATE usuarios
                        SET contrasenia = :password, id_grupo = :grupo
                        WHERE id_usuario = :id
                    """), {
                        "password": password_hash,
                        "grupo": grupo_id,
                        "id": admin_id,
                    })

                # El admin de pruebas recibe el catálogo completo de permisos
                # únicamente dentro de la BD desechable.
                await conn.execute(text("""
                    INSERT INTO grupo_funcionalidad (id_grupo, id_funcionalidad)
                    SELECT :grupo, id_funcionalidad FROM funcionalidad
                    ON CONFLICT DO NOTHING
                """), {"grupo": grupo_id})
        finally:
            await engine.dispose()

    asyncio.run(_preparar())
    yield


@pytest_asyncio.fixture
async def db_session():
    """Async DB session conectada al DATABASE_URL real."""
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        future=True,
        connect_args={"server_settings": {"client_encoding": "utf8"}},
    )
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session
    await engine.dispose()


@pytest.fixture(scope="function")
def client():
    """TestClient fixture para tests de endpoints HTTP.

    - Sobrescribe get_session y get_auth_session para conectar a la BD real.
    - Usa `with TestClient(app)`: todas las peticiones del test corren en un
      único event loop (portal), así las conexiones en pool de la app
      (src.database.connection._engines) no saltan de un loop a otro
      ("future attached to a different loop").
    - Resetea `_engines` al inicio y al final del test: las conexiones creadas
      en el portal (event loop) de otro test no pueden reutilizarse aquí.
    """
    from fastapi.testclient import TestClient
    from main import app
    from src.database import connection as db_connection

    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        future=True,
        # Sin pool: la sesión override se crea/descarta dentro de un mismo
        # request sin arrastrar conexiones entre peticiones.
        poolclass=NullPool,
        connect_args={"server_settings": {"client_encoding": "utf8"}},
    )
    AsyncSessionLocal = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async def override_get_session():
        async with AsyncSessionLocal() as session:
            yield session

    async def override_get_auth_session():
        async with AsyncSessionLocal() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_auth_session] = override_get_auth_session

    # No se hace dispose(): las conexiones nuevas se crean dentro del portal
    # (mismo event loop) que abrirá el TestClient de este test.
    db_connection._engines.clear()

    with TestClient(app) as tc:
        yield tc

    app.dependency_overrides.clear()
    db_connection._engines.clear()

    # Cleanup engine
    import asyncio

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.ensure_future(engine.dispose())
        else:
            loop.run_until_complete(engine.dispose())
    except Exception:
        pass


# Hook global de limpieza de tablas de RRHH eliminado de la suite incluida.
# RRHH está fuera de alcance y sus tablas no deben tocarse en pruebas.


@pytest.fixture
def auth_headers(client):
    """Headers Authorization con token de admin para endpoints con verify_auth.

    Reutiliza sesiones vigentes de `sesion` para evitar el UNIQUE del token
    cuando dos logins del admin caen en el mismo segundo (mismo patrón que
    test_eliminaciones_compra_venta_proyectos._login).
    """
    candidatos = [
        r[0]
        for r in _sql_sesion(
            "SELECT token FROM sesion WHERE fecha_expiracion > now()"
            " ORDER BY id_sesion DESC LIMIT 3"
        )
    ]
    for token in candidatos:
        probe = client.delete(
            "/api/v1/etapas/999999999", headers={"Authorization": f"Bearer {token}"}
        )
        if probe.status_code != 401:
            return {"Authorization": f"Bearer {token}"}

    conexiones = client.get("/api/v1/conexiones").json()
    nombre_db = conexiones[0]["nombre_database"]
    r = client.post(
        "/api/v1/auth/login",
        json={"alias": "admin", "contrasenia": "admin123", "base_datos": nombre_db},
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _sql_sesion(sql: str) -> list:
    """SELECT simple contra la BD de auth, fuera del loop del TestClient."""
    import asyncio

    from sqlalchemy import text

    async def _go() -> list:
        engine = create_async_engine(DATABASE_URL, poolclass=NullPool)
        async with engine.connect() as conn:
            rows = (await conn.execute(text(sql))).fetchall()
        await engine.dispose()
        return rows

    return asyncio.run(_go())


# Informe automático para CUALQUIER ejecución de pytest que cargue esta suite.
# Se genera incluso si hay fallos, errores o tests omitidos.
def pytest_terminal_summary(terminalreporter, exitstatus, config):
    from datetime import datetime
    from pathlib import Path

    report_dir = Path(__file__).resolve().parent / "resultados"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "resultado_ultima_ejecucion.md"

    stats = terminalreporter.stats
    categories = {
        "Correctas": stats.get("passed", []),
        "Fallidas": stats.get("failed", []),
        "Errores de ejecución/colección": stats.get("error", []),
        "Omitidas": stats.get("skipped", []),
        "XFAIL": stats.get("xfailed", []),
        "XPASS": stats.get("xpassed", []),
    }

    total = sum(len(items) for items in categories.values())
    duration = getattr(terminalreporter._session, "testscollected", 0)
    lines = [
        "# Informe automático de pruebas — Caguayo",
        "",
        f"- **Fecha:** {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"- **Directorio:** {Path.cwd()}",
        f"- **Comando/argumentos:** `{' '.join(str(x) for x in config.invocation_params.args)}`",
        f"- **Código de salida de pytest:** {exitstatus}",
        f"- **Tests recogidos:** {duration}",
        f"- **Resultados registrados:** {total}",
        "",
        "## Resumen",
        "",
        "| Resultado | Cantidad |",
        "|---|---:|",
    ]
    for label, items in categories.items():
        lines.append(f"| {label} | {len(items)} |")

    lines.extend(["", "## Detalle por prueba", ""])
    for label, items in categories.items():
        if not items:
            continue
        lines.extend([f"### {label}", ""])
        for item in items:
            nodeid = getattr(item, "nodeid", "(identificador no disponible)")
            report = item[-1] if isinstance(item, tuple) else item
            elapsed = getattr(report, "duration", None)
            suffix = f" — {elapsed:.3f} s" if isinstance(elapsed, (int, float)) else ""
            lines.append(f"- `{nodeid}`{suffix}")
            if label in ("Fallidas", "Errores de ejecución/colección"):
                detail = getattr(report, "longreprtext", None)
                if detail:
                    # Evita informes desmesurados; el TXT del lanzador conserva
                    # la salida completa de pytest para diagnósticos profundos.
                    detail = detail.strip()
                    if len(detail) > 5000:
                        detail = detail[:5000] + "\\n… (detalle truncado; consultar la salida completa)"
                    lines.extend(["", "  ```text", *[f"  {line}" for line in detail.splitlines()], "  ```"])

    if not any(categories.values()):
        lines.extend(["", "No se registraron resultados individuales. Puede haber ocurrido un error antes de iniciar la ejecución de pruebas."])

    lines.extend([
        "",
        "## Cómo compartir",
        "",
        "Comparte este archivo junto con la salida completa de pytest si hubo errores.",
        "El informe no incluye variables de entorno ni la URL de conexión.",
        "",
    ])
    report_path.write_text("\\n".join(lines), encoding="utf-8")
    terminalreporter.write_sep("=", f"Informe Markdown guardado en: {report_path}")
