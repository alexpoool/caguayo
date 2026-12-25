from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.connection import get_session
from src.dto.auth_dto import UsuarioInfo
from src.services.auth_service import get_current_user
from src.routes.pagos import _exigir_funcionalidad
from src.services.estado_cuenta_servicios_service import EstadoCuentaServiciosService

router = APIRouter(prefix="/clientes", tags=["estado-cuenta-clientes"])


async def _usuario_actual(authorization: Optional[str], db: AsyncSession) -> UsuarioInfo:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token de autenticación requerido")
    user = await get_current_user(db, authorization.removeprefix("Bearer "))
    if not user:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")
    return user


@router.get("/{id_cliente}/estado-cuenta/servicios")
async def estado_cuenta_servicios(
    id_cliente: int,
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    id_moneda: Optional[int] = Query(None, gt=0),
    situacion: Optional[str] = Query(None, pattern="^(PENDIENTE|PARCIAL|PAGADA)$"),
    tramo_antiguedad: Optional[str] = Query(
        None,
        pattern="^(SIN_VENCIMIENTO|NO_VENCIDO|TRAMO_1|TRAMO_2|TRAMO_3|MAS_3|SALDADA)$",
    ),
    fecha_corte: Optional[date] = Query(None),
    dias_tramo_1: int = Query(30, gt=0, le=3650),
    dias_tramo_2: int = Query(60, gt=0, le=3650),
    dias_tramo_3: int = Query(90, gt=0, le=3650),
    tipo_movimiento: Optional[str] = Query(None, pattern="^(ENTRADA|SALIDA)$"),
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_session),
):
    user = await _usuario_actual(authorization, db)
    await _exigir_funcionalidad(db, user, "clientes.movimientos.ver")
    try:
        return await EstadoCuentaServiciosService.consultar(
            db,
            id_cliente=id_cliente,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            id_moneda=id_moneda,
            situacion=situacion,
            tramo_antiguedad=tramo_antiguedad,
            fecha_corte=fecha_corte,
            dias_tramo_1=dias_tramo_1,
            dias_tramo_2=dias_tramo_2,
            dias_tramo_3=dias_tramo_3,
            tipo_movimiento=tipo_movimiento,
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
