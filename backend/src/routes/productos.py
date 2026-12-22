from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import List, Optional
import logging
from src.database.connection import get_session
from src.services import ProductosService
from src.services.movimiento_service import MovimientoService
from src.dto import ProductosCreate, ProductosRead, ProductosUpdate

router = APIRouter(prefix="/productos", tags=["productos"])
logger = logging.getLogger(__name__)


@router.post("", response_model=ProductosRead)
async def create_producto(
    producto: ProductosCreate, db: AsyncSession = Depends(get_session)
):
    try:
        return await ProductosService.create_producto(db, producto)
    except Exception as e:
        error_msg = str(e)
        if "IntegrityError" in type(e).__name__ or "violates" in error_msg:
            logger.error(f"Integrity Error creating product: {e}")
            raise HTTPException(
                status_code=400,
                detail="Error de datos: Verifique que la subcategoría y monedas seleccionadas existan.",
            )
        logger.error(f"Error creating product: {e}")
        raise HTTPException(status_code=400, detail=error_msg)


@router.get("", response_model=List[ProductosRead])
async def read_productos(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_session),
    response: Response = None,
):
    try:
        response.headers["X-Total-Count"] = str(
            await ProductosService.count_productos(db, search=search)
        )
        return await ProductosService.get_productos(
            db, skip=skip, limit=limit, search=search
        )
    except Exception as e:
        logger.error("Error al listar productos", exc_info=True)
        raise HTTPException(
            status_code=500, detail=f"Error al listar productos: {str(e)}"
        )


@router.get("/search/{nombre}", response_model=List[ProductosRead])
async def search_productos(nombre: str, db: AsyncSession = Depends(get_session)):
    return await ProductosService.search_productos(db, nombre=nombre)


@router.get("/anexo/{anexo_id}")
async def get_productos_by_anexo(
    anexo_id: int,
    db: AsyncSession = Depends(get_session),
):
    """Obtener productos disponibles en un anexo específico.

    Retorna productos únicos con su cantidad total disponible en ese anexo.
    """
    try:
        productos = await MovimientoService.get_productos_by_anexo(db, anexo_id)
        return productos
    except Exception as e:
        logger.error(f"Error al obtener productos por anexo: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error al obtener productos: {str(e)}"
        )


@router.get("/factura/{factura_id}")
async def get_productos_by_factura(
    factura_id: int,
    db: AsyncSession = Depends(get_session),
):
    """Obtener productos disponibles en una factura específica.

    Retorna productos únicos con su cantidad total disponible en esa factura.
    """
    try:
        productos = await MovimientoService.get_productos_by_factura(db, factura_id)
        return productos
    except Exception as e:
        logger.error(f"Error al obtener productos por factura: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error al obtener productos: {str(e)}"
        )


@router.get("/con-stock")
async def get_productos_con_stock(
    db: AsyncSession = Depends(get_session),
):
    """Obtener productos que tienen stock disponible.

    Retorna productos únicos con su cantidad total disponible
    (suma de movimientos confirmados).
    """
    try:
        productos = await MovimientoService.get_productos_con_stock(db)
        return productos
    except Exception as e:
        logger.error(f"Error al obtener productos con stock: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error al obtener productos: {str(e)}"
        )


@router.get("/next-codigo/{id_subcategoria}")
async def next_codigo_producto(
    id_subcategoria: int, db: AsyncSession = Depends(get_session)
):
    """Obtener el próximo código de producto para una subcategoría (XX.YY.ZZZZ)."""
    try:
        codigo = await ProductosService.next_codigo(db, id_subcategoria)
        return {"codigo": codigo}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/con-stock-item-anexo")
async def get_productos_con_stock_item_anexo(
    db: AsyncSession = Depends(get_session),
):
    """Obtener productos con stock desde item_anexo.

    Retorna cada item_anexo como opción individual con stock > 0,
    incluyendo precios, moneda y origen (anexo/convenio).
    """
    try:
        productos = await MovimientoService.get_productos_con_stock_item_anexo(db)
        return productos
    except Exception as e:
        logger.error(f"Error al obtener orígenes vendibles desde stock: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error al obtener productos: {str(e)}"
        )


@router.get("/{producto_id}", response_model=ProductosRead)
async def read_producto(producto_id: int, db: AsyncSession = Depends(get_session)):
    producto = await ProductosService.get_producto(db, producto_id)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@router.put("/{producto_id}", response_model=ProductosRead)
async def update_producto(
    producto_id: int, producto: ProductosUpdate, db: AsyncSession = Depends(get_session)
):
    updated_producto = await ProductosService.update_producto(db, producto_id, producto)
    if not updated_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return updated_producto


@router.delete("/{producto_id}")
async def delete_producto(producto_id: int, db: AsyncSession = Depends(get_session)):
    try:
        deleted = await ProductosService.delete_producto(db, producto_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Producto no encontrado")
        return {"message": "Producto eliminado correctamente"}
    except Exception as e:
        error_msg = str(e)
        if (
            "IntegrityError" in type(e).__name__
            or "violates foreign key constraint" in error_msg
        ):
            logger.error(f"Integrity Error deleting product: {e}")
            raise HTTPException(
                status_code=400,
                detail="No se puede eliminar el producto porque tiene ventas o movimientos asociados.",
            )
        logger.error(f"Error deleting product: {e}")
        raise HTTPException(status_code=500, detail=error_msg)
