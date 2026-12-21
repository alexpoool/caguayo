"""Pruebas de integración dedicadas a la idempotencia de pagos.

Los escenarios IDEMP-01..IDEMP-09 están especificados en
"tests a realizar/README.md". Se implementarán con fixtures de base de datos
desechable antes de habilitar su ejecución. No conectar este módulo a datos reales.
"""

import pytest


@pytest.mark.skip(
    reason=(
        "Pendiente: preparar fixtures aislados y datos desechables para "
        "los escenarios IDEMP-01..IDEMP-09."
    )
)
def test_suite_idempotencia_pendiente_de_fixtures():
    """Evita confundir la existencia del plan con una validación aprobada."""
    pytest.fail("La suite de integración aún no está implementada.")
