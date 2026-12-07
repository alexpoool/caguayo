from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from src.database.connection import get_session
from src.services.cuenta_service import cuenta_service
from src.services.usuario_service import GrupoService, UsuarioService
from src.models import Funcionalidad, Usuario
from src.dto import (
    CuentaCreate,
    CuentaRead,
    CuentaUpdate,
    GrupoCreate,
    GrupoRead,
    GrupoUpdate,
    FuncionalidadRead,
    UsuarioCreate,
    UsuarioRead,
    UsuarioUpdate,
)

router = APIRouter(
    prefix="/administracion", tags=["administracion"], redirect_slashes=False
)


@router.get("/cuentas", response_model=List[CuentaRead])
async def listar_cuentas(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_session),
):
    return await cuenta_service.get_all(db, skip=skip, limit=limit)


@router.post("/cuentas", response_model=CuentaRead, status_code=201)
async def crear_cuenta(
    data: CuentaCreate,
    db: AsyncSession = Depends(get_session),
):
    return await cuenta_service.create(db, data)


@router.get("/cuentas/{cuenta_id}", response_model=CuentaRead)
async def obtener_cuenta(
    cuenta_id: int,
    db: AsyncSession = Depends(get_session),
):
    result = await cuenta_service.get(db, cuenta_id)
    if not result:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return result


@router.put("/cuentas/{cuenta_id}", response_model=CuentaRead)
async def actualizar_cuenta(
    cuenta_id: int,
    data: CuentaUpdate,
    db: AsyncSession = Depends(get_session),
):
    result = await cuenta_service.update(db, cuenta_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return result


@router.delete("/cuentas/{cuenta_id}", status_code=204)
async def eliminar_cuenta(
    cuenta_id: int,
    db: AsyncSession = Depends(get_session),
):
    success = await cuenta_service.delete(db, cuenta_id)
    if not success:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")


@router.post("/funcionalidades/asegurar", response_model=List[FuncionalidadRead])
async def asegurar_funcionalidades(
    nombres: List[str],
    db: AsyncSession = Depends(get_session),
):
    """Registra de forma idempotente las funcionalidades declaradas por la aplicación."""
    normalizados = list(dict.fromkeys(
        nombre.strip() for nombre in nombres
        if isinstance(nombre, str) and nombre.strip() and len(nombre.strip()) <= 100
    ))
    if len(normalizados) != len(nombres):
        raise HTTPException(status_code=422, detail="Hay nombres de funcionalidades vacíos o inválidos")

    existentes = {}
    if normalizados:
        result = await db.exec(select(Funcionalidad).where(Funcionalidad.nombre.in_(normalizados)))
        existentes = {f.nombre: f for f in result.all()}

    for nombre in normalizados:
        if nombre not in existentes:
            funcionalidad = Funcionalidad(nombre=nombre)
            db.add(funcionalidad)
            existentes[nombre] = funcionalidad

    await db.commit()
    for funcionalidad in existentes.values():
        await db.refresh(funcionalidad)
    return sorted(existentes.values(), key=lambda f: f.nombre)


@router.get("/funcionalidades", response_model=List[FuncionalidadRead])
async def listar_funcionalidades(
    db: AsyncSession = Depends(get_session),
):
    statement = select(Funcionalidad).order_by(Funcionalidad.id_funcionalidad)
    result = await db.exec(statement)
    funcionalidades = result.all()
    return [FuncionalidadRead.model_validate(f) for f in funcionalidades]


@router.get("/grupos", response_model=List[GrupoRead])
async def listar_grupos(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_session),
):
    return await GrupoService.get_all(db, skip=skip, limit=limit)


@router.post("/grupos", response_model=GrupoRead, status_code=201)
async def crear_grupo(
    data: GrupoCreate,
    db: AsyncSession = Depends(get_session),
):
    return await GrupoService.create(db, data)


@router.get("/grupos/{grupo_id}", response_model=GrupoRead)
async def obtener_grupo(
    grupo_id: int,
    db: AsyncSession = Depends(get_session),
):
    result = await GrupoService.get(db, grupo_id)
    if not result:
        raise HTTPException(status_code=404, detail="Grupo no encontrado")
    return result


@router.put("/grupos/{grupo_id}", response_model=GrupoRead)
async def actualizar_grupo(
    grupo_id: int,
    data: GrupoUpdate,
    db: AsyncSession = Depends(get_session),
):
    result = await GrupoService.update(db, grupo_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Grupo no encontrado")
    return result


@router.delete("/grupos/{grupo_id}", status_code=204)
async def eliminar_grupo(
    grupo_id: int,
    db: AsyncSession = Depends(get_session),
):
    success = await GrupoService.delete(db, grupo_id)
    if not success:
        raise HTTPException(status_code=404, detail="Grupo no encontrado")


@router.get("/usuarios", response_model=List[UsuarioRead])
async def listar_usuarios(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_session),
):
    return await UsuarioService.get_all(db, skip=skip, limit=limit)


@router.post("/usuarios", response_model=UsuarioRead, status_code=201)
async def crear_usuario(
    data: UsuarioCreate,
    db: AsyncSession = Depends(get_session),
):
    statement = select(Usuario).where(Usuario.alias == data.alias)
    if (await db.exec(statement)).first():
        raise HTTPException(status_code=400, detail="El alias ya existe")

    statement = select(Usuario).where(Usuario.ci == data.ci)
    if (await db.exec(statement)).first():
        raise HTTPException(
            status_code=400, detail="La cédula de identidad ya existe"
        )

    return await UsuarioService.create(db, data)


@router.get("/usuarios/{usuario_id}", response_model=UsuarioRead)
async def obtener_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_session),
):
    result = await UsuarioService.get(db, usuario_id)
    if not result:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return result


@router.put("/usuarios/{usuario_id}", response_model=UsuarioRead)
async def actualizar_usuario(
    usuario_id: int,
    data: UsuarioUpdate,
    db: AsyncSession = Depends(get_session),
):
    if data.alias:
        statement = select(Usuario).where(
            Usuario.alias == data.alias, Usuario.id_usuario != usuario_id
        )
        if (await db.exec(statement)).first():
            raise HTTPException(status_code=400, detail="El alias ya existe")

    if data.ci:
        statement = select(Usuario).where(
            Usuario.ci == data.ci, Usuario.id_usuario != usuario_id
        )
        if (await db.exec(statement)).first():
            raise HTTPException(
                status_code=400, detail="La cédula de identidad ya existe"
            )

    result = await UsuarioService.update(db, usuario_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return result


@router.delete("/usuarios/{usuario_id}", status_code=204)
async def eliminar_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_session),
):
    success = await UsuarioService.delete(db, usuario_id)
    if not success:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
