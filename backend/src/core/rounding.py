"""Reglas comunes para redondeo de valores numéricos de negocio.

Vive en ``src.core`` a propósito: ``src.utils.__init__`` importa ``auth`` (y con
él servicios y repositorios), así que importar la utilidad desde ``src.utils``
en los DTO provocaba un import circular. ``src.core`` no tiene ``__init__``
pesado.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Union

DecimalInput = Union[Decimal, int, float, str]
CENT = Decimal("0.01")


def round_to_two_decimals(value: DecimalInput) -> Decimal:
    """Convierte a Decimal sin pasar por aritmética binaria y redondea a 2 dp.

    Rechaza NaN e infinito: ``Decimal('NaN').quantize()`` no falla y
    propagaría un valor inválido hasta la base de datos.
    """
    decimal_value = Decimal(str(value))
    if not decimal_value.is_finite():
        raise ValueError(f"valor no finito: {value!r}")
    return decimal_value.quantize(CENT, rounding=ROUND_HALF_UP)


def optional_round_to_two_decimals(
    value: Optional[DecimalInput],
) -> Optional[Decimal]:
    """Versión segura para campos opcionales."""
    if value is None:
        return None
    return round_to_two_decimals(value)
