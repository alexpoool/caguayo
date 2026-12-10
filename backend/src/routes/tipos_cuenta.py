from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession
from src.database.connection import get_session
from src.services.tipo_cuenta_service import tipo_cuenta_service
from src.dto import TipoCuentaCreate, TipoCuentaRead, TipoCuentaUpdate

router = APIRouter(prefix="/tipos-cuenta", tags=["tipos-cuenta"], redirect_slashes=False)


@router.get("", response_model=List[TipoCuentaRead])
async def listar_tipos_cuenta(db: AsyncSession = Depends(get_session)):
    return await tipo_cuenta_service.get_all(db)


@router.post("", response_model=TipoCuentaRead, status_code=201)
async def crear_tipo_cuenta(data: TipoCuentaCreate, db: AsyncSession = Depends(get_session)):
    try:
        return await tipo_cuenta_service.create(db, data)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Ya existe un tipo de cuenta con ese nombre")


@router.put("/{tipo_id}", response_model=TipoCuentaRead)
async def actualizar_tipo_cuenta(tipo_id: int, data: TipoCuentaUpdate, db: AsyncSession = Depends(get_session)):
    try:
        result = await tipo_cuenta_service.update(db, tipo_id, data)
        if not result:
            raise HTTPException(status_code=404, detail="Tipo de cuenta no encontrado")
        return result
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Ya existe un tipo de cuenta con ese nombre")


@router.delete("/{tipo_id}", status_code=204)
async def eliminar_tipo_cuenta(tipo_id: int, db: AsyncSession = Depends(get_session)):
    try:
        # GenericService.delete lanza 404 si no existe y devuelve None si elimina correctamente.
        await tipo_cuenta_service.delete(db, tipo_id)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="No se puede eliminar: hay cuentas que usan este tipo")
