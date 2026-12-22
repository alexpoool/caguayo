from src.core.funcionalidades import (
    FUNCIONALIDADES_CATALOGO,
    FUNCIONALIDADES_POR_MODULO,
)


def test_catalogo_tiene_claves_unicas_y_no_vacias():
    declaradas = [
        nombre
        for funcionalidades in FUNCIONALIDADES_POR_MODULO.values()
        for nombre in funcionalidades
    ]

    assert all(
        len(funcionalidades) == len(set(funcionalidades))
        for funcionalidades in FUNCIONALIDADES_POR_MODULO.values()
    )
    assert all(nombre == nombre.strip() and nombre for nombre in declaradas)
    assert FUNCIONALIDADES_CATALOGO == frozenset(declaradas)


def test_catalogo_incluye_funcionalidades_de_rutas_y_modulos():
    assert "grupos" in FUNCIONALIDADES_CATALOGO
    assert "backups" in FUNCIONALIDADES_CATALOGO
    assert "solicitudes" in FUNCIONALIDADES_CATALOGO
    assert "rrhh_empleados" in FUNCIONALIDADES_CATALOGO
    assert "reporte_onat" in FUNCIONALIDADES_CATALOGO
    assert "pagos_devolver" in FUNCIONALIDADES_POR_MODULO["proyecto"]
    assert "pagos_anular" in FUNCIONALIDADES_POR_MODULO["proyecto"]


def test_clientes_y_proveedores_solo_pertenecen_a_terceros():
    assert "clientes" in FUNCIONALIDADES_POR_MODULO["terceros"]
    assert "proveedores" in FUNCIONALIDADES_POR_MODULO["terceros"]
    assert "clientes" not in FUNCIONALIDADES_POR_MODULO["venta"]
    assert "proveedores" not in FUNCIONALIDADES_POR_MODULO["compra"]
