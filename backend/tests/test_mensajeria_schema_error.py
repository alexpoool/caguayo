from fastapi import FastAPI, APIRouter
from fastapi.testclient import TestClient
from sqlalchemy.exc import ProgrammingError

from src.routes.mensajeria import MensajeriaRoute


class UndefinedTable(Exception):
    sqlstate = "42P01"


class OtherError(Exception):
    sqlstate = "42601"


def test_missing_schema_returns_actionable_503():
    router = APIRouter(route_class=MensajeriaRoute)

    @router.get("/missing")
    def missing():
        raise ProgrammingError("SELECT private_data", {}, UndefinedTable())

    @router.get("/other")
    def other():
        raise ProgrammingError("SELECT private_data", {}, OtherError())

    app = FastAPI()
    app.include_router(router)
    client = TestClient(app, raise_server_exceptions=False)
    result = client.get("/missing")
    assert result.status_code == 503
    assert "migraciones" in result.json()["detail"]
    assert "private_data" not in result.text
    assert client.get("/other").status_code == 500
