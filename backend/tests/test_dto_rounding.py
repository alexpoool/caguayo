"""Contrato de redondeo y serialización de los DTO de negocio.

Todo campo monetario o de cantidad debe llegar cuantizado a dos decimales
(HALF_UP) y salir en JSON como cadena decimal ("2.50"), que es el formato que
produce Pydantic v2 para ``Decimal``.
"""

from datetime import date
from decimal import Decimal

import pytest

from src.dto.compras_dto import DetalleCompraCreate
from src.dto.convenios_dto import DevolucionAnexo, ItemAnexoCreate
from src.dto.movimientos_dto import DestinoAjuste, MovimientoCreate, TipoMovimientoCreate
from src.dto.oferta_tienda_dto import ItemOfertaTiendaCreate
from src.dto.productos_en_liquidacion_dto import ProductosEnLiquidacionCreate
from src.dto.rrhh_empleado_dto import RrhhEmpleadoUpdate
from src.dto.rrhh_evaluacion_dto import RrhhEvaluacionObjetivoCalificar
from src.dto.rrhh_nomina_dto import RrhhNominaUpdate
from src.dto.rrhh_pago_resultado_dto import RrhhPagoResultadoCreate
from src.dto.ventas_dto import DetalleVentaCreate


def _casos():
    return {
        "detalle_venta.cantidad": (
            DetalleVentaCreate(
                id_producto=1, cantidad="2.505", precio_unitario="9.999"
            ),
            "cantidad",
            "2.51",
        ),
        "detalle_venta.precio_unitario": (
            DetalleVentaCreate(
                id_producto=1, cantidad=1, precio_unitario="9.999"
            ),
            "precio_unitario",
            "10.00",
        ),
        "detalle_compra.cantidad": (
            DetalleCompraCreate(
                id_producto=1, cantidad=0.1 + 0.2, precio_unitario=1, subtotal=1
            ),
            "cantidad",
            "0.30",
        ),
        "movimiento.cantidad": (
            MovimientoCreate(
                id_tipo_movimiento=1,
                id_dependencia=1,
                id_producto=1,
                cantidad="1.005",
            ),
            "cantidad",
            "1.01",
        ),
        "destino_ajuste.cantidad": (
            DestinoAjuste(id_dependencia=1, cantidad="3.333"),
            "cantidad",
            "3.33",
        ),
        "item_anexo.entrada": (
            ItemAnexoCreate(
                id_producto=1,
                entrada="2.675",
                precio_venta="1.0",
                id_moneda=1,
            ),
            "entrada",
            "2.68",
        ),
        "devolucion_anexo.cantidad": (
            DevolucionAnexo(id_item_anexo=1, cantidad="0.005"),
            "cantidad",
            "0.01",
        ),
        "item_oferta.cantidad": (
            ItemOfertaTiendaCreate(
                id_producto=1, cantidad="1.234", precio_venta="2.0", id_moneda=1
            ),
            "cantidad",
            "1.23",
        ),
        "producto_liquidacion.cantidad": (
            ProductosEnLiquidacionCreate(
                id_producto=1,
                cantidad="4.999",
                precio="1.0",
                id_moneda=1,
                tipo_compra="FACTURA",
            ),
            "cantidad",
            "5.00",
        ),
        "rrhh_empleado.horas": (
            RrhhEmpleadoUpdate(horas_a_trabajar="8.125"),
            "horas_a_trabajar",
            "8.13",
        ),
        "rrhh_evaluacion.resultado": (
            RrhhEvaluacionObjetivoCalificar(resultado="4.345"),
            "resultado",
            "4.35",
        ),
        "rrhh_nomina.tasa": (
            RrhhNominaUpdate(tasa="1.2349"),
            "tasa",
            "1.23",
        ),
        "rrhh_pago.monto": (
            RrhhPagoResultadoCreate(
                nomina_id=1,
                periodo_evaluacion_id=1,
                inicio_periodo=date(2026, 1, 1),
                fin_periodo=date(2026, 1, 31),
                monto="100.005",
                empleado_ids=[1],
            ),
            "monto",
            "100.01",
        ),
    }


@pytest.mark.parametrize("nombre", sorted(_casos()))
def test_campo_cuantizado_a_dos_decimales(nombre):
    instancia, campo, esperado = _casos()[nombre]
    assert getattr(instancia, campo) == Decimal(esperado)


@pytest.mark.parametrize("nombre", sorted(_casos()))
def test_campo_serializa_como_cadena(nombre):
    instancia, campo, esperado = _casos()[nombre]
    assert instancia.model_dump(mode="json")[campo] == esperado


@pytest.mark.parametrize("factor", [-1, 1])
def test_tipo_movimiento_factor_conserva_signo_entero(factor):
    """El factor representa el signo del movimiento, no una cantidad decimal."""
    instancia = TipoMovimientoCreate(tipo="MOVIMIENTO", factor=factor)

    assert instancia.factor == factor
    assert isinstance(instancia.factor, int)
    assert instancia.model_dump(mode="json")["factor"] == factor
