"""Cálculo de jornadas disfrutadas en solicitudes de vacaciones."""

from datetime import date, timedelta


def dias_laborables_vacaciones(fecha_inicio: date, fecha_fin: date) -> int:
    """Cuenta jornadas de lunes a sábado; el domingo es descanso semanal.

    El rango es inclusivo. La jornada de referencia es de 8 horas:
    48 horas semanales equivalen a 6 jornadas laborables.
    """
    if fecha_fin < fecha_inicio:
        return 0

    total = 0
    dia = fecha_inicio
    while dia <= fecha_fin:
        if dia.weekday() != 6:
            total += 1
        dia += timedelta(days=1)
    return total


__all__ = ["dias_laborables_vacaciones"]
