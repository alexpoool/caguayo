from src.core.funcionalidades import FUNCIONALIDADES_CATALOGO
from src.models.movimiento_monetario_cliente import MovimientoMonetarioCliente


def test_movimiento_monetario_cliente_esta_en_metadata():
    assert MovimientoMonetarioCliente.__tablename__ == "movimiento_monetario_cliente"
    assert "id_cliente" in MovimientoMonetarioCliente.__table__.columns
    assert "id_moneda" in MovimientoMonetarioCliente.__table__.columns
    assert "fecha_efectiva" in MovimientoMonetarioCliente.__table__.columns
    assert "fecha_prevista" in MovimientoMonetarioCliente.__table__.columns


def test_entrada_pendiente_exige_factura_de_servicio_en_base_de_datos():
    constraints = {
        constraint.name: str(constraint.sqltext)
        for constraint in MovimientoMonetarioCliente.__table__.constraints
        if getattr(constraint, "sqltext", None) is not None
    }
    assert "ck_mov_monetario_entrada_factura_servicio" in constraints
    assert "id_factura_servicio IS NOT NULL" in constraints[
        "ck_mov_monetario_entrada_factura_servicio"
    ]


def test_permisos_de_movimientos_estan_catalogados():
    expected = {
        "clientes.movimientos.ver",
        "clientes.movimientos.crear",
        "clientes.movimientos.editar",
        "clientes.movimientos.confirmar",
        "clientes.movimientos.rechazar",
        "clientes.movimientos.anular",
        "clientes.movimientos.revertir",
        "clientes.movimientos.auditoria",
        "clientes.movimientos.exportar",
    }
    assert expected.issubset(FUNCIONALIDADES_CATALOGO)
