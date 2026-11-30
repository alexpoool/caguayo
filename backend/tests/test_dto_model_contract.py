"""Contrato DTO ↔ modelo: lo que el modelo guarda como ``Decimal`` no puede
volver a declararse ``int`` en un DTO.

La migración ``round_business_numeric_2dp`` pasa las columnas de negocio a
``NUMERIC(38, 2)``. Un DTO ``int`` sobre esa columna rechaza valores
fraccionarios (1.50) al leer y al escribir, y rompe la API con un 500.
"""

from decimal import Decimal
from typing import Any, Union, get_args, get_origin

import pytest

from src.dto.compras_dto import DetalleCompraCreate, DetalleCompraRead
from src.dto.contratos_dto import (
    ItemAnexoDisponible,
    ItemFacturaCreate,
    ItemFacturaRead,
    ItemVentaEfectivoCreate,
    ItemVentaEfectivoRead,
)
from src.dto.convenios_dto import DevolucionAnexo, ItemAnexoCreate, ItemAnexoRead
from src.dto.movimientos_dto import (
    DestinoAjuste,
    MovimientoAjusteRead,
    MovimientoCreate,
    MovimientoRead,
    MovimientoUpdate,
    TipoMovimientoCreate,
    TipoMovimientoRead,
    TipoMovimientoUpdate,
)
from src.dto.oferta_tienda_dto import ItemOfertaTiendaCreate, ItemOfertaTiendaRead
from src.dto.productos_en_liquidacion_dto import (
    ProductosEnLiquidacionCreate,
    ProductosEnLiquidacionRead,
    ProductosEnLiquidacionUpdate,
)
from src.dto.rrhh_empleado_dto import RrhhEmpleadoRead, RrhhEmpleadoUpdate
from src.dto.rrhh_evaluacion_dto import (
    RrhhEvaluacionObjetivoCalificar,
    RrhhEvaluacionObjetivoRead,
)
from src.dto.rrhh_nomina_dto import RrhhNominaCreate, RrhhNominaRead, RrhhNominaUpdate
from src.dto.rrhh_pago_resultado_dto import (
    RrhhPagoResultadoCreate,
    RrhhPagoResultadoEmpleadoRead,
    RrhhPagoResultadoRead,
)
from src.dto.ventas_dto import DetalleVentaCreate, DetalleVentaRead

# (DTO, campos que deben ser Decimal)
CAMPOS_DECIMALES = [
    (DetalleVentaCreate, ("cantidad",)),
    (DetalleVentaRead, ("cantidad",)),
    (DetalleCompraCreate, ("cantidad",)),
    (DetalleCompraRead, ("cantidad",)),
    (MovimientoCreate, ("cantidad",)),
    (MovimientoRead, ("cantidad",)),
    (MovimientoUpdate, ("cantidad",)),
    (MovimientoAjusteRead, ("cantidad",)),
    (TipoMovimientoCreate, ("factor",)),
    (TipoMovimientoRead, ("factor",)),
    (TipoMovimientoUpdate, ("factor",)),
    (DestinoAjuste, ("cantidad",)),
    (ItemAnexoCreate, ("entrada", "vendido")),
    (ItemAnexoRead, ("entrada", "vendido")),
    (ItemAnexoDisponible, ("entrada", "vendido")),
    (DevolucionAnexo, ("cantidad",)),
    (ItemFacturaCreate, ("cantidad",)),
    (ItemFacturaRead, ("cantidad",)),
    (ItemVentaEfectivoCreate, ("cantidad",)),
    (ItemVentaEfectivoRead, ("cantidad",)),
    (ItemOfertaTiendaCreate, ("cantidad",)),
    (ItemOfertaTiendaRead, ("cantidad",)),
    (ProductosEnLiquidacionCreate, ("cantidad",)),
    (ProductosEnLiquidacionRead, ("cantidad",)),
    (ProductosEnLiquidacionUpdate, ("cantidad",)),
    (RrhhEmpleadoRead, ("horas_a_trabajar", "dias_a_trabajar")),
    (RrhhEmpleadoUpdate, ("horas_a_trabajar", "dias_a_trabajar")),
    (RrhhEvaluacionObjetivoRead, ("resultado",)),
    (RrhhEvaluacionObjetivoCalificar, ("resultado",)),
    (RrhhNominaCreate, ("tasa",)),
    (RrhhNominaRead, ("tasa",)),
    (RrhhNominaUpdate, ("tasa",)),
    (RrhhPagoResultadoCreate, ("monto", "porcentaje_impuesto")),
    (RrhhPagoResultadoRead, ("monto", "promedio_general", "suma_coeficientes_empleados")),
    (RrhhPagoResultadoEmpleadoRead, ("puntuacion", "coeficiente", "devengado")),
]


def _es_decimal(annotation: Any) -> bool:
    if annotation is Decimal:
        return True
    origin = get_origin(annotation)
    if origin in (Union, getattr(__import__("types"), "UnionType")):
        return any(_es_decimal(arg) for arg in get_args(annotation))
    return False


@pytest.mark.parametrize(("dto", "campos"), CAMPOS_DECIMALES)
def test_campo_dto_es_decimal(dto, campos):
    for campo in campos:
        field = dto.model_fields[campo]
        assert _es_decimal(field.annotation), (
            f"{dto.__name__}.{campo} es {field.annotation}; el modelo/migración "
            "lo guarda como Decimal"
        )
