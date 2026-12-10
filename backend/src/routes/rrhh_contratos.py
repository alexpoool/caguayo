"""API de contratos laborales, historial y renovaciones."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlmodel.ext.asyncio.session import AsyncSession

from src.database.connection import get_session
from src.utils.auth import verify_auth
from src.dto.rrhh_contrato_dto import RrhhContratoCreate, RrhhContratoUpdate, RrhhContratoRead, RrhhContratoListado
from src.services.rrhh_contrato_service import rrhh_contrato_service

rrhh_contratos_router = APIRouter(
    prefix="/rrhh/contratos", tags=["rrhh-contratos"], dependencies=[Depends(verify_auth)]
)


@rrhh_contratos_router.get("", response_model=list[RrhhContratoListado])
async def listar_contratos(
    empleado_id: Optional[int] = None, estado: Optional[str] = None,
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_session),
):
    return await rrhh_contrato_service.listar(db, empleado_id, estado, skip, limit)


@rrhh_contratos_router.get("/{contrato_id}", response_model=RrhhContratoRead)
async def obtener_contrato(contrato_id: int, db: AsyncSession = Depends(get_session)):
    return await rrhh_contrato_service.obtener(db, contrato_id)


@rrhh_contratos_router.post("/empleado/{empleado_id}", response_model=RrhhContratoRead, status_code=201)
async def crear_contrato(empleado_id: int, datos: RrhhContratoCreate, db: AsyncSession = Depends(get_session)):
    return await rrhh_contrato_service.crear(db, empleado_id, datos)


@rrhh_contratos_router.put("/{contrato_id}", response_model=RrhhContratoRead)
async def actualizar_contrato(contrato_id: int, datos: RrhhContratoUpdate, db: AsyncSession = Depends(get_session)):
    return await rrhh_contrato_service.actualizar(db, contrato_id, datos)
