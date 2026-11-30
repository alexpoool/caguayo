"""Reglas comunes para redondeo de valores numéricos de negocio."""

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Union

DecimalInput = Union[Decimal, int, float, str]
CENT = Decimal("0.01")


def round_to_two_decimals(value: DecimalInput) -> Decimal:
    """Convierte a Decimal sin pasar por aritmética binaria y redondea a 2 dp."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def optional_round_to_two_decimals(
    value: Optional[DecimalInput],
) -> Optional[Decimal]:
    """Versión segura para campos opcionales."""
    if value is None:
        return None
    return round_to_two_decimals(value)
