"""Regresión: el número de una liquidación no cambia al editarla."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.mark.asyncio
async def test_actualizar_liquidacion_conserva_numero_original():
    from src.dto.servicio_dto import PersonaLiquidacionUpdateInput
    from src.services.servicio_service import PersonaLiquidacionService

    liquidacion = SimpleNamespace(
        numero="FT.26.116", importe=Decimal("100.00"), id_pago=None,
        porcentaje_agencia=Decimal("10.00"), tributario=Decimal("5.00"),
        gasto_empresa=Decimal("0.00"), comision_bancaria=Decimal("0.00"),
        factura=None, referencia_bancaria=None, id_etapa=10, id_persona=20,
        id_moneda=1, fecha_emision=None, fecha_liquidacion=None,
        descripcion=None, tipo_pago="TRANSFERENCIA",
        doc_pago_liquidacion=None, observacion=None,
    )
    updated = MagicMock()
    updated.model_dump.return_value = {"numero": "FT.26.116", "id_liquidacion": 7}
    db = AsyncMock()
    data = PersonaLiquidacionUpdateInput(numero="NUMERO-MODIFICADO")

    with patch(
        "src.services.servicio_service.persona_liquidacion_repo.get",
        new=AsyncMock(return_value=liquidacion),
    ), patch(
        "src.services.servicio_service.persona_liquidacion_repo.update",
        new=AsyncMock(return_value=updated),
    ) as update_repo, patch(
        "src.services.servicio_service.PersonaLiquidacionRead",
        side_effect=lambda **kwargs: kwargs,
    ):
        result = await PersonaLiquidacionService.update(db, 7, data)

    update_repo.assert_awaited_once()
    update_payload = update_repo.await_args.kwargs["obj_in"]
    assert update_payload.numero == "FT.26.116"
    assert result["numero"] == "FT.26.116"
