"""Regresión de lecturas RRHH: las listas deben ser serializables.

`AsyncSession.exec()` de SQLModel devuelve escalares solo cuando la sentencia
se construye con `sqlmodel.select`. Con `sqlalchemy.select` devuelve `Row` y
FastAPI falla al serializar la respuesta (HTTP 500), dejando vacíos los
selectores de Capacitación y Competencias.
"""

import json
from decimal import Decimal

import pytest_asyncio
from fastapi.encoders import jsonable_encoder
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from src.models import (
    Funcionalidad,
    GrupoFuncionalidad,
    RrhhCompetencia,
    RrhhCurso,
    RrhhEscalaCompetencia,
    RrhhNivelEscala,
    Usuario,
)
from src.routes.rrhh_capacitacion import _department_scope, listar_cursos
from src.routes.rrhh_competencias import (
    listar_competencias,
    listar_escalas,
    listar_niveles,
)


@pytest_asyncio.fixture
async def sqlite_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    tables = [
        RrhhCompetencia.__table__,
        RrhhEscalaCompetencia.__table__,
        RrhhNivelEscala.__table__,
        RrhhCurso.__table__,
        Funcionalidad.__table__,
        GrupoFuncionalidad.__table__,
        Usuario.__table__,
    ]
    async with engine.begin() as conn:
        await conn.run_sync(RrhhCompetencia.metadata.create_all, tables=tables)
    async with AsyncSession(engine) as session:
        yield session
    await engine.dispose()


async def test_catalogo_competencias_escalas_y_niveles_serializan(sqlite_session):
    db = sqlite_session
    db.add(RrhhCompetencia(codigo="C-001", nombre="Comunicación efectiva"))
    db.add(RrhhEscalaCompetencia(nombre="Escala de prueba"))
    await db.commit()

    escala = (await db.exec(select(RrhhEscalaCompetencia))).one()
    db.add(
        RrhhNivelEscala(
            escala_id=escala.id,
            codigo="N1",
            etiqueta="Básico",
            valor=1,
            orden=1,
        )
    )
    await db.commit()

    competencias = jsonable_encoder(
        await listar_competencias(None, None, True, db)
    )
    escalas = jsonable_encoder(await listar_escalas(db))
    niveles = jsonable_encoder(await listar_niveles(escala.id, db))

    assert [c["nombre"] for c in competencias] == ["Comunicación efectiva"]
    assert [e["nombre"] for e in escalas] == ["Escala de prueba"]
    assert [n["codigo"] for n in niveles] == ["N1"]
    # Antes del fix, jsonable_encoder lanzaba ValueError al encontrar Row.
    json.dumps(competencias + escalas + niveles)


async def test_cursos_serializan(sqlite_session):
    db = sqlite_session
    db.add(
        RrhhCurso(
            codigo="CUR-01",
            nombre="Curso de prueba",
            modalidad="PRESENCIAL",
            duracion_horas=Decimal("10"),
        )
    )
    await db.commit()

    cursos = jsonable_encoder(await listar_cursos(None, True, None, db))
    assert [c["nombre"] for c in cursos] == ["Curso de prueba"]
    json.dumps(cursos)


async def test_department_scope_reconoce_admin(sqlite_session):
    db = sqlite_session
    funcionalidad = Funcionalidad(nombre="rrhh_capacitacion_admin")
    db.add(funcionalidad)
    await db.commit()
    await db.refresh(funcionalidad)

    db.add(
        GrupoFuncionalidad(
            id_grupo=1, id_funcionalidad=funcionalidad.id_funcionalidad
        )
    )
    db.add(
        Usuario(
            ci="1",
            nombre="Admin",
            primer_apellido="Prueba",
            cargo="Administrador",
            alias="admin-prueba",
            contrasenia="x",
            id_grupo=1,
            id_dependencia=1,
        )
    )
    await db.commit()

    scope = await _department_scope(
        db, {"id_usuario": 1}, "rrhh_capacitacion_admin"
    )
    assert scope is None
