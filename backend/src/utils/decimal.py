"""Compatibilidad: el redondeo de negocio vive en ``src.core.rounding``.

Se mantiene este módulo para no romper imports históricos, pero los DTO deben
importar de ``src.core.rounding`` para no arrastrar ``src.utils.__init__``.
"""

from src.core.rounding import (  # noqa: F401
    CENT,
    DecimalInput,
    optional_round_to_two_decimals,
    round_to_two_decimals,
)

__all__ = [
    "CENT",
    "DecimalInput",
    "optional_round_to_two_decimals",
    "round_to_two_decimals",
]
