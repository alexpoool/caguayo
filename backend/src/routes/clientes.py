from typing import List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from sqlalchemy.exc import IntegrityError
from src.database.connection import get_session
from src.services.cliente_service import ClienteService, ClienteConReferenciasError
from src.dto import ClienteCreate, ClienteRead, ClienteUpdate
from src.models.cliente_natural import ClienteNatural
from src.models.cliente import Cliente

router = APIRouter(prefix="/clientes", tags=["clientes"], redirect_slashes=False)


@router.get("", response_model=List[ClienteRead])
async def listar_clientes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    tipo_relacion: Optional[str] = Query(
        None, description="Filtrar por tipo_relacion (CLIENTE, PROVEEDOR, AMBAS)"
    ),
    search: Optional[str] = Query(
        None, description="Buscar por código, nombre, NIT, teléfono o email"
    ),
    tipo_persona: Optional[Literal["NATURAL", "JURIDICA", "TCP"]] = Query(
        None,
        description="Filtrar por tipo de persona (NATURAL, JURIDICA, TCP)",
    ),
    id_tipo_entidad: Optional[int] = Query(
        None, ge=1, description="Filtrar jurídicas por tipo de entidad"
    ),
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    """Listar todos los clientes con paginación y filtros opcionales."""
    response.headers["X-Total-Count"] = str(
        await ClienteService.count_clientes(
            db,
            tipo_relacion=tipo_relacion,
            search=search,
            tipo_persona=tipo_persona,
            id_tipo_entidad=id_tipo_entidad,
        )
    )
    return await ClienteService.get_clientes(
        db,
        skip=skip,
        limit=limit,
        tipo_relacion=tipo_relacion,
        search=search,
        tipo_persona=tipo_persona,
        id_tipo_entidad=id_tipo_entidad,
    )


@router.post("", response_model=ClienteRead, status_code=201)
async def crear_cliente(
    cliente: ClienteCreate,
    db: AsyncSession = Depends(get_session),
):
    """Crear un nuevo cliente."""
    try:
        return await ClienteService.create_cliente(db, cliente)
    except IntegrityError as e:
        error_msg = str(e.orig)
        if "clientes_codigo_key" in error_msg:
            raise HTTPException(
                status_code=409, detail="El código de cliente ya está registrado"
            )
        if "clientes_persona_juridica_codigo_reup_key" in error_msg:
            raise HTTPException(
                status_code=409, detail="El código REUP ya está registrado"
            )
        if "clientes_persona_natural_carnet_identidad_key" in error_msg:
            raise HTTPException(
                status_code=409, detail="El carnet de identidad ya está registrado"
            )
        raise HTTPException(
            status_code=409,
            detail="Conflicto al crear el cliente: el registro ya existe",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al crear cliente: {str(e)}")


@router.get("/search", response_model=List[ClienteRead])
async def buscar_clientes(
    db: AsyncSession = Depends(get_session),
):
    """Buscar todos los clientes."""
    return await ClienteService.get_clientes(db)


@router.get("/naturales")
async def listar_clientes_naturales(
    db: AsyncSession = Depends(get_session),
):
    """Listar clientes persona natural con tipo_relacion CLIENTE o AMBAS."""
    stmt = (
        select(
            Cliente.id_cliente,
            Cliente.nombre,
            ClienteNatural.primer_apellido,
            ClienteNatural.segundo_apellido,
            ClienteNatural.carnet_identidad,
        )
        .outerjoin(ClienteNatural, ClienteNatural.id_cliente == Cliente.id_cliente)
        .where(
            Cliente.tipo_persona == "NATURAL",
            Cliente.tipo_relacion.in_(["CLIENTE", "AMBAS"]),
        )
        .order_by(Cliente.nombre, ClienteNatural.primer_apellido)
    )
    result = await db.exec(stmt)
    rows = result.all()
    return [
        {
            "id_cliente": row.id_cliente,
            "nombre": row.nombre,
            "primer_apellido": row.primer_apellido or "",
            "segundo_apellido": row.segundo_apellido or "",
            "carnet_identidad": row.carnet_identidad or "",
        }
        for row in rows
    ]




@router.get("/por-ids", response_model=List[ClienteRead])
async def listar_clientes_por_ids(
    ids: List[int] = Query(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_session),
):
    return await ClienteService.get_clientes_by_ids(db, ids)


@router.get("/{cliente_id}", response_model=ClienteRead)
async def obtener_cliente(
    cliente_id: int,
    db: AsyncSession = Depends(get_session),
):
    """Obtener un cliente específico por ID."""
    cliente = await ClienteService.get_cliente(db, cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente


@router.put("/{cliente_id}", response_model=ClienteRead)
async def actualizar_cliente(
    cliente_id: int,
    cliente_update: ClienteUpdate,
    db: AsyncSession = Depends(get_session),
):
    """Actualizar un cliente existente."""
    try:
        cliente = await ClienteService.update_cliente(db, cliente_id, cliente_update)
        if not cliente:
            raise HTTPException(status_code=404, detail="Cliente no encontrado")
        return cliente
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se pudo actualizar: el código, NIT o carnet ya está registrado",
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=500, detail=f"Error al actualizar cliente: {str(e)}"
        )


@router.delete("/{cliente_id}", status_code=204)
async def eliminar_cliente(
    cliente_id: int,
    db: AsyncSession = Depends(get_session),
):
    """Eliminar un cliente."""
    try:
        success = await ClienteService.delete_cliente(db, cliente_id)
    except ClienteConReferenciasError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="No se puede eliminar: el registro tiene datos asociados",
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=500, detail=f"Error al eliminar cliente: {str(e)}"
        )
    if not success:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
