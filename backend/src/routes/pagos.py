from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession
from src.database.connection import get_session
from src.dto.pago_dto import PagoCreate
from src.services.pago_service import PagoService
from src.services.auth_service import get_current_user
from src.dto.auth_dto import UsuarioInfo
from fastapi import Header
from src.database.connection import get_auth_session

router = APIRouter(prefix="/pagos", tags=["pagos"], redirect_slashes=False)


async def _usuario_actual(authorization: Optional[str], db: AsyncSession) -> UsuarioInfo:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token de autenticación requerido")
    user = await get_current_user(db, authorization.removeprefix("Bearer "))
    if not user:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")
    return user


@router.get("/facturas-pendientes")
async def facturas_pendientes(id_cliente: int = Query(gt=0), id_moneda: int = Query(gt=0), db: AsyncSession = Depends(get_session)):
    return await PagoService.listar_facturas_pendientes(db, id_cliente, id_moneda)


@router.get("")
async def listar_pagos(id_cliente: Optional[int] = None, db: AsyncSession = Depends(get_session)):
    return await PagoService.list(db, id_cliente)


@router.get("/{id_pago}")
async def obtener_pago(id_pago: int, db: AsyncSession = Depends(get_session)):
    pago = await PagoService.get(db, id_pago)
    if not pago:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return pago


@router.post("", status_code=201)
async def crear_pago(data: PagoCreate, authorization: Optional[str] = Header(None), db: AsyncSession = Depends(get_session), db_auth: AsyncSession = Depends(get_auth_session)):
    user = await _usuario_actual(authorization, db_auth)
    try:
        return await PagoService.create(db, data, user.id_usuario)
    except ValueError as error:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(error))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Conflicto de integridad al registrar el pago.")
