"""Contratos de la API del expediente de acreditaciones."""
from src.models import RrhhAcreditacionEmpleado, RrhhTipoAcreditacion
from src.routes.rrhh_acreditaciones import router


def test_accreditation_routes_are_registered():
    routes = {(r.path, method) for r in router.routes
              for method in getattr(r, "methods", set())}
    assert ("/rrhh/acreditaciones/tipos", "GET") in routes
    assert ("/rrhh/acreditaciones/tipos", "POST") in routes
    assert ("/rrhh/acreditaciones/tipos/{tipo_id}", "PUT") in routes
    assert ("/rrhh/acreditaciones/tipos/{tipo_id}/desactivar", "POST") in routes
    assert ("/rrhh/acreditaciones/empleados/{empleado_id}", "GET") in routes
    assert ("/rrhh/acreditaciones/empleados/{empleado_id}", "POST") in routes
    assert ("/rrhh/acreditaciones/{acreditacion_id}", "PUT") in routes
    assert ("/rrhh/acreditaciones/{acreditacion_id}/validar", "POST") in routes
    assert ("/rrhh/acreditaciones/{acreditacion_id}/rechazar", "POST") in routes


def test_accreditation_models_use_employee_file_tables():
    assert RrhhAcreditacionEmpleado.__tablename__ == "rrhh_acreditaciones_empleado"
    assert RrhhTipoAcreditacion.__tablename__ == "rrhh_tipos_acreditacion"
    assert "empleado_id" in RrhhAcreditacionEmpleado.__table__.columns
    assert "legacy_certificacion_id" in RrhhAcreditacionEmpleado.__table__.columns
