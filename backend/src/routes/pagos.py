from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text
from sqlmodel.ext.asyncio.session import AsyncSession
from src.database.connection import get_session
from src.dto.pago_dto import PagoCreate, PagoFacturaCreate
from src.services.pago_service import PagoService
from src.services.auth_service import get_current_user
from src.dto.auth_dto import UsuarioInfo
from fastapi import Header

router = APIRouter(prefix="/pagos", tags=["pagos"], redirect_slashes=False)


async def _usuario_actual(authorization: Optional[str], db: AsyncSession) -> UsuarioInfo:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token de autenticación requerido")
    user = await get_current_user(db, authorization.removeprefix("Bearer "))
    if not user:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")
    return user


async def _exigir_funcionalidad(db: AsyncSession, user: UsuarioInfo, nombre: str) -> None:
    id_grupo = user.grupo.id_grupo if user.grupo else None
    if id_grupo is None:
        raise HTTPException(status_code=403, detail="El usuario no tiene grupo asignado.")
    allowed = (await db.execute(text("""
        SELECT 1 FROM grupo_funcionalidad gf
        JOIN funcionalidad f ON f.id_funcionalidad = gf.id_funcionalidad
        WHERE gf.id_grupo = :id_grupo AND f.nombre = :nombre
    """), {"id_grupo": id_grupo, "nombre": nombre})).scalar_one_or_none()
    if not allowed:
        raise HTTPException(status_code=403, detail=f"No tiene autorización para {nombre}.")



@router.get("/factura/{tipo_origen}/{factura_id}/pagos")
async def listar_pagos_factura(tipo_origen: str, factura_id: int, authorization: Optional[str] = Header(None), db: AsyncSession = Depends(get_session)):
    user = await _usuario_actual(authorization, db)
    await _exigir_funcionalidad(db, user, "pagos_consultar")
    try:
        return await PagoService.listar_pagos_factura(db, tipo_origen, factura_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/factura/{tipo_origen}/{factura_id}/pagos", status_code=201)
async def crear_pago_factura(tipo_origen: str, factura_id: int, data: PagoFacturaCreate, authorization: Optional[str] = Header(None), db: AsyncSession = Depends(get_session)):
    user = await _usuario_actual(authorization, db)
    await _exigir_funcionalidad(db, user, "pagos_registrar")
    try:
        return await PagoService.crear_pago_factura(db, tipo_origen, factura_id, data, user.id_usuario)
    except ValueError as error:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(error))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Conflicto de integridad al registrar el pago.")


@router.get("/facturas-pendientes")
async def facturas_pendientes(id_cliente: int = Query(gt=0), id_moneda: int = Query(gt=0), authorization: Optional[str] = Header(None), db: AsyncSession = Depends(get_session)):
    user = await _usuario_actual(authorization, db)
    await _exigir_funcionalidad(db, user, "pagos_consultar")
    return await PagoService.listar_facturas_pendientes(db, id_cliente, id_moneda)


@router.get("")
async def listar_pagos(id_cliente: Optional[int] = None, authorization: Optional[str] = Header(None), db: AsyncSession = Depends(get_session)):
    user = await _usuario_actual(authorization, db)
    await _exigir_funcionalidad(db, user, "pagos_consultar")
    return await PagoService.list(db, id_cliente)


@router.get("/{id_pago}")
async def obtener_pago(id_pago: int, authorization: Optional[str] = Header(None), db: AsyncSession = Depends(get_session)):
    user = await _usuario_actual(authorization, db)
    await _exigir_funcionalidad(db, user, "pagos_consultar")
    pago = await PagoService.get(db, id_pago)
    if not pago:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return pago


@router.post("", status_code=201)
async def crear_pago(data: PagoCreate, authorization: Optional[str] = Header(None), db: AsyncSession = Depends(get_session)):
    user = await _usuario_actual(authorization, db)
    await _exigir_funcionalidad(db, user, "pagos_registrar")
    try:
        return await PagoService.create(db, data, user.id_usuario)
    except ValueError as error:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(error))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Conflicto de integridad al registrar el pago.")
