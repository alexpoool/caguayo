from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.dto.rrhh_ausencias_dto import (
    RrhhAusenciaBase,
    RrhhAusenciaEmpleadoCreate,
)


def test_motivo_ausencia_acepta_porcentaje_entre_cero_y_cien():
    item = RrhhAusenciaBase(
        id_tipo_ausencia=1,
        nombre="Enfermedad",
        porciento_a_descontar_default=Decimal("0.00"),
    )
    assert item.porciento_a_descontar_default == Decimal("0.00")


@pytest.mark.parametrize("porcentaje", ["-0.01", "100.01"])
def test_motivo_ausencia_rechaza_porcentaje_fuera_de_rango(porcentaje):
    with pytest.raises(ValidationError):
        RrhhAusenciaBase(
            id_tipo_ausencia=1,
            nombre="Enfermedad",
            porciento_a_descontar_default=Decimal(porcentaje),
        )


def test_registro_ausencia_rechaza_fecha_final_anterior():
    with pytest.raises(ValidationError):
        RrhhAusenciaEmpleadoCreate(
            id_empleado=1,
            id_ausencia=1,
            fecha_inicio=date(2026, 12, 20),
            fecha_fin=date(2026, 12, 19),
        )


def test_registro_ausencia_acepta_rango_y_porcentaje_ajustado():
    item = RrhhAusenciaEmpleadoCreate(
        id_empleado=10,
        id_ausencia=3,
        fecha_inicio=date(2026, 12, 20),
        fecha_fin=date(2026, 12, 22),
        porciento_a_descontar=Decimal("25.00"),
    )
    assert item.porciento_a_descontar == Decimal("25.00")
