"""API independiente para nóminas de vacaciones."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session
from src.utils.auth import verify_auth
from src.dto.rrhh_nomina_vacaciones_dto import (
    RrhhNominaVacacionesCreate, RrhhNominaVacacionesUpdate,
    RrhhNominaVacacionesConceptosUpdate, RrhhNominaVacacionesSeleccion,
    RrhhNominaVacacionesPagosEntrada, RrhhNominaVacacionesListado,
    RrhhNominaVacacionesDetalle, RrhhNominaVacacionesCandidato,\n    RrhhNominaVacacionesCondicionExtraRead,
)
from src.services.rrhh_nomina_vacaciones_service import rrhh_nomina_vacaciones_service

rrhh_nomina_vacaciones_router = APIRouter(
    prefix="/rrhh/nomina-vacaciones",
    tags=["rrhh-nomina-vacaciones"],
    dependencies=[Depends(verify_auth)],
)


@rrhh_nomina_vacaciones_router.get("", response_model=list[RrhhNominaVacacionesListado])
async def listar(
    estado: Optional[str] = None,
    buscar: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
):
    return await rrhh_nomina_vacaciones_service.listar(db, estado, buscar)


@rrhh_nomina_vacaciones_router.post("", response_model=RrhhNominaVacacionesDetalle, status_code=201)
async def crear(datos: RrhhNominaVacacionesCreate, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.create(db, datos)


@rrhh_nomina_vacaciones_router.get("/{nomina_id}", response_model=RrhhNominaVacacionesDetalle)
async def obtener(nomina_id: int, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.get(db, nomina_id)


@rrhh_nomina_vacaciones_router.put("/{nomina_id}", response_model=RrhhNominaVacacionesDetalle)
async def actualizar(nomina_id: int, datos: RrhhNominaVacacionesUpdate, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.update(db, nomina_id, datos)


@rrhh_nomina_vacaciones_router.delete("/{nomina_id}")
async def eliminar(nomina_id: int, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.eliminar(db, nomina_id)


@rrhh_nomina_vacaciones_router.get("/{nomina_id}/candidatos", response_model=list[RrhhNominaVacacionesCandidato])
async def candidatos(nomina_id: int, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.candidatos(db, nomina_id)


@rrhh_nomina_vacaciones_router.put("/{nomina_id}/empleados", response_model=RrhhNominaVacacionesDetalle)
async def guardar_empleados(nomina_id: int, datos: RrhhNominaVacacionesSeleccion, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.guardar_empleados(db, nomina_id, datos)



@rrhh_nomina_vacaciones_router.get(
    "/{nomina_id}/empleados/{empleado_id}/condiciones-extra",
    response_model=list[RrhhNominaVacacionesCondicionExtraRead],
)
async def listar_condiciones_extra(nomina_id: int, empleado_id: int, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.listar_condiciones_extra_empleado(
        db, nomina_id, empleado_id
    )

@rrhh_nomina_vacaciones_router.put("/{nomina_id}/empleados/{empleado_id}/conceptos", response_model=RrhhNominaVacacionesDetalle)
async def actualizar_conceptos(nomina_id: int, empleado_id: int, datos: RrhhNominaVacacionesConceptosUpdate, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.actualizar_conceptos(db, nomina_id, empleado_id, datos)


@rrhh_nomina_vacaciones_router.post("/{nomina_id}/confirmar", response_model=RrhhNominaVacacionesDetalle)
async def confirmar(nomina_id: int, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.confirmar(db, nomina_id)


@rrhh_nomina_vacaciones_router.put("/{nomina_id}/pagos", response_model=RrhhNominaVacacionesDetalle)
async def guardar_pagos(nomina_id: int, datos: RrhhNominaVacacionesPagosEntrada, db: AsyncSession = Depends(get_session)):
    return await rrhh_nomina_vacaciones_service.guardar_pagos(db, nomina_id, datos)
