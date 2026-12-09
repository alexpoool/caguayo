from types import SimpleNamespace

from src.dto import DependenciaUpdate
from src.routes import dependencias as dependencias_route


class _Result:
    def __init__(self, obj):
        self._obj = obj

    def first(self):
        return self._obj


class _FakeDB:
    def __init__(self, obj):
        self._obj = obj

    async def exec(self, statement):
        return _Result(self._obj)


class _FakeRepo:
    def __init__(self, obj):
        self._obj = obj

    async def get(self, db, id):
        return self._obj

    async def update(self, db, *, db_obj, obj_in):
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        return db_obj


def _dependencia(**overrides):
    data = dict(
        id_dependencia=1,
        id_tipo_dependencia=1,
        codigo_padre=None,
        nombre="Caguayo S.A",
        denominacion="CSA",
        nit=None,
        reeup=None,
        direccion="Calle 1",
        telefono="+53 7 1234567",
        email=None,
        web=None,
        base_datos=None,
        host="localhost",
        puerto=5432,
        id_provincia=None,
        id_municipio=None,
        descripcion=None,
        tipo_dependencia=None,
        provincia=None,
        municipio=None,
        cuentas=[],
        cuentas_dependencias=[],
        tablas_creadas=None,
    )
    data.update(overrides)
    return SimpleNamespace(**data)


async def test_actualizar_dependencia_replica_el_telefono(monkeypatch):
    dependencia = _dependencia()
    llamadas = []

    def fake_replicar(datos, operacion="INSERT", condicion=None):
        llamadas.append((datos, operacion, condicion))

    monkeypatch.setattr(
        "src.services.replicacion_service.ReplicacionService.replicar_dependencia",
        staticmethod(fake_replicar),
    )
    monkeypatch.setattr(
        dependencias_route,
        "dependencia_repo",
        _FakeRepo(dependencia),
    )

    resultado = await dependencias_route.actualizar_dependencia(
        1,
        DependenciaUpdate(telefono="+53 7 1234567"),
        db=_FakeDB(dependencia),
    )

    assert resultado.telefono == "+53 7 1234567"
    assert len(llamadas) == 1

    datos, operacion, condicion = llamadas[0]
    assert operacion == "UPDATE"
    assert condicion == {"id_dependencia": 1}
    assert datos["id_dependencia"] == 1
    assert datos["telefono"] == "+53 7 1234567"
