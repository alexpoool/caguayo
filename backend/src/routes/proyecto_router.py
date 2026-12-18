import logging
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.connection import get_auth_session, get_session
from src.dto.auth_dto import UsuarioInfo
from src.dto.pagos_proyecto_dto import PagoProyectoCreate, DistribucionPagoCreate
from src.services.auth_service import get_current_user
from src.services.pagos_proyecto_service import (
    buscar_clientes,
    listar_monedas,
    obtener_facturas_pendientes,
    listar_pagos,
    crear_pago,
    distribuir_pago,
    obtener_detalle_distribucion,
)
from src.services.reportes_service import get_registro_creadores
from src.utils.logger import AppLogger
from src.utils.pdf_generator import generar_pdf_creadores

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/proyecto", tags=["proyecto"])


def _paginate_preview(items, limit: Optional[int], offset: int):
    """Paginate only when a client explicitly requests it; preserve web defaults."""
    return items if limit is None else items[offset:offset + limit]


async def get_current_user_required(
    authorization: Optional[str] = Header(None),
    db_auth: AsyncSession = Depends(get_auth_session),
) -> UsuarioInfo:
    """Auth obligatoria para las operaciones del módulo de proyectos."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401, detail="Token de autenticación requerido"
        )
    token = authorization.replace("Bearer ", "")
    usuario = await get_current_user(db_auth, token)
    if not usuario:
        raise HTTPException(
            status_code=401, detail="Token inválido o expirado"
        )
    return usuario


async def get_current_user_required_proyectos(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_session),
) -> UsuarioInfo:
    """Auth y grupo del usuario en la base de datos seleccionada."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401, detail="Token de autenticación requerido"
        )
    token = authorization.replace("Bearer ", "")
    usuario = await get_current_user(db, token)
    if not usuario:
        raise HTTPException(
            status_code=401, detail="Token inválido o expirado"
        )
    return usuario


async def _exigir_funcionalidad(
    db: AsyncSession, usuario: UsuarioInfo, funcionalidad: str
) -> None:
    id_grupo = usuario.grupo.id_grupo if usuario.grupo else None
    if id_grupo is None:
        raise HTTPException(status_code=403, detail="El usuario no tiene grupo asignado.")
    existe = (
        await db.execute(
            text(
                """
                SELECT 1
                FROM grupo_funcionalidad AS gf
                JOIN funcionalidad AS f
                  ON f.id_funcionalidad = gf.id_funcionalidad
                WHERE gf.id_grupo = :id_grupo
                  AND f.nombre = :funcionalidad
                """
            ),
            {"id_grupo": id_grupo, "funcionalidad": funcionalidad},
        )
    ).scalar_one_or_none()
    if not existe:
        raise HTTPException(
            status_code=403,
            detail="No tiene autorización para " + funcionalidad + ".",
        )


@router.get("/pagos/clientes")
async def obtener_clientes_pago(
    q: str = Query("", max_length=100),
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required_proyectos),
):
    await _exigir_funcionalidad(db, current_user, "pagos_consultar")
    return await buscar_clientes(db, q)


@router.get("/pagos/monedas")
async def obtener_monedas_pago(
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required_proyectos),
):
    await _exigir_funcionalidad(db, current_user, "pagos_consultar")
    return await listar_monedas(db)


@router.get("/pagos/pendientes")
async def obtener_facturas_pendientes_pago(
    id_cliente: int = Query(gt=0),
    id_moneda: int = Query(gt=0),
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required_proyectos),
):
    await _exigir_funcionalidad(db, current_user, "pagos_consultar")
    return await obtener_facturas_pendientes(db, id_cliente, id_moneda)


@router.get("/pagos")
async def obtener_pagos_proyecto(
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required_proyectos),
):
    await _exigir_funcionalidad(db, current_user, "pagos_consultar")
    return await listar_pagos(db)


@router.get("/pagos/{id_pago_proyecto}/distribuciones")
async def obtener_detalle_pago_proyecto(
    id_pago_proyecto: int,
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required_proyectos),
):
    await _exigir_funcionalidad(db, current_user, "pagos_consultar")
    try:
        return await obtener_detalle_distribucion(db, id_pago_proyecto)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.post("/pagos", status_code=201)
async def registrar_pago_proyecto(
    data: PagoProyectoCreate,
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required_proyectos),
):
    await _exigir_funcionalidad(db, current_user, "pagos_registrar")
    try:
        payload = data.model_dump()
        payload["clave_idempotencia"] = str(payload["clave_idempotencia"])
        return await crear_pago(db, payload, current_user.id_usuario)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="La referencia o la clave de idempotencia ya fue utilizada.",
        )


@router.post("/pagos/{id_pago_proyecto}/distribuciones")
async def registrar_distribucion_pago(
    id_pago_proyecto: int,
    data: DistribucionPagoCreate,
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required_proyectos),
):
    await _exigir_funcionalidad(db, current_user, "pagos_registrar")
    try:
        payload = data.model_dump()
        return await distribuir_pago(
            db,
            id_pago_proyecto,
            payload["fecha_aplicacion"],
            str(payload["clave_idempotencia"]),
            payload["aplicaciones"],
            current_user.id_usuario,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se pudo registrar la distribución por un conflicto de integridad.",
        )


@router.get("/")
async def obtener_reporte_creadores(
    id_provincia: Optional[int] = Query(None, description="Filtrar por provincia"),
    id_municipio: Optional[int] = Query(None, description="Filtrar por municipio"),
    vigencia: Optional[str] = Query(None, description="Vigencia (activo/inactivo)"),
    texto_busqueda: Optional[str] = Query(None, description="Texto de búsqueda"),
    aprobado_por_nombre: str = Query("", description="Nombre de quien aprueba"),
    aprobado_por_cargo: str = Query("", description="Cargo de quien aprueba"),
    notas: str = Query("", description="Observaciones para incluir en el PDF"),
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required),
):
    try:
        data, meta = await get_registro_creadores(
            db, id_provincia, id_municipio, vigencia, texto_busqueda
        )
        usuario_actual = f"{current_user.nombre} {current_user.primer_apellido}"

        await AppLogger.log_action(
            modulo="reportes",
            accion="export_creadores",
            detalle={
                "total": len(data),
                "id_provincia": id_provincia,
                "id_municipio": id_municipio,
                "vigencia": vigencia,
            },
            usuario_id=current_user.id_usuario,
            usuario_nombre=usuario_actual,
        )

        pdf_buffer = generar_pdf_creadores(
            data,
            meta,
            usuario_actual,
            aprobado_por_nombre,
            aprobado_por_cargo,
            notas=notas,
        )

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=registro_creadores.pdf"
            },
        )
    except Exception as e:
        logger.error(f"Error en reporte creadores: {e}")
        raise HTTPException(
            status_code=500, detail="Error interno al generar el reporte"
        )


@router.get("/preview")
async def preview_creadores(
    id_provincia: Optional[int] = Query(None, description="Filtrar por provincia"),
    id_municipio: Optional[int] = Query(None, description="Filtrar por municipio"),
    vigencia: Optional[str] = Query(None, description="Vigencia (activo/inactivo)"),
    texto_busqueda: Optional[str] = Query(None, description="Texto de búsqueda"),
    db: AsyncSession = Depends(get_session),
    current_user: UsuarioInfo = Depends(get_current_user_required),
    limit: Optional[int] = Query(None, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    try:
        data, meta = await get_registro_creadores(
            db, id_provincia, id_municipio, vigencia, texto_busqueda
        )

        usuario_actual = f"{current_user.nombre} {current_user.primer_apellido}"
        await AppLogger.log_action(
            modulo="reportes",
            accion="preview_creadores",
            detalle={
                "total_items": len(data),
                "id_provincia": id_provincia,
                "id_municipio": id_municipio,
            },
            usuario_id=current_user.id_usuario,
            usuario_nombre=usuario_actual,
        )

        return {
            "items": _paginate_preview(data, limit, offset),
            "total_items": len(data),
            "grupos_municipio": meta.get("grupos_municipio", {}),
        }
    except Exception as e:
        logger.error(f"Error en preview creadores: {e}")
        raise HTTPException(
            status_code=500, detail="Error interno al generar el reporte"
        )
