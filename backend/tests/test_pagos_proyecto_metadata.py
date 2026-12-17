from src.models.contrato import Factura
from src.models.pagos_proyecto import (
    AuditoriaPagoProyecto,
    DistribucionPago,
    PagoProyecto,
)


def test_modelos_de_pago_estan_registrados_en_metadata():
    assert PagoProyecto.__tablename__ == "pago_proyecto"
    assert DistribucionPago.__tablename__ == "distribucion_pago"
    assert AuditoriaPagoProyecto.__tablename__ == "auditoria_pago_proyecto"


def test_factura_tiene_cliente_derivado_y_distribucion_es_idempotente():
    assert "id_cliente" in Factura.__table__.c
    assert "clave_idempotencia" in DistribucionPago.__table__.c
