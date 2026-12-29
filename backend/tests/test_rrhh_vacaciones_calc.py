from datetime import date

from src.domain.rrhh_vacaciones_calc import dias_laborables_vacaciones


def test_cuenta_lunes_a_sabado_y_excluye_domingo():
    # Lunes 7 a domingo 13: seis jornadas laborables.
    assert dias_laborables_vacaciones(date(2026, 12, 7), date(2026, 12, 13)) == 6


def test_rango_de_un_solo_domingo_no_consumo_jornada():
    assert dias_laborables_vacaciones(date(2026, 12, 13), date(2026, 12, 13)) == 0


def test_rango_de_un_solo_sabado_cuenta_una_jornada():
    assert dias_laborables_vacaciones(date(2026, 12, 12), date(2026, 12, 12)) == 1


def test_rango_invertido_devuelve_cero():
    assert dias_laborables_vacaciones(date(2026, 12, 14), date(2026, 12, 13)) == 0


def test_dos_semanas_completas_cuentan_doce_jornadas():
    assert dias_laborables_vacaciones(date(2026, 12, 7), date(2026, 12, 20)) == 12
