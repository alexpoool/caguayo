"""
Tests de correcciones de Venta en Efectivo:
- VentaEfectivoUpdate acepta items (antes se ignoraban silenciosamente)
- ItemVentaEfectivoCreate acepta id_anexo (round-trip al editar)
- _calcular_monto_items (monto desde items)
- ExistenciaRepository.validar_disponibilidad acepta id_venta_efectivo
- HTTP: validación de items en PUT, auth, endpoint validar-multiples
"""
import asyncio
from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from src.database.connection import DATABASE_URL


class TestVentaEfectivoDTOs:
    def test_update_acepta_items(self):
        from src.dto.contratos_dto import VentaEfectivoUpdate

        u = VentaEfectivoUpdate(
            slip="S1",
            fecha=date.today(),
            items=[
                {"id_producto": 1, "cantidad": 2, "precio_venta": 10.5, "id_moneda": 1},
                {"id_producto": 2, "cantidad": 1, "precio_venta": 3, "id_moneda": 1},
            ],
        )
        dump = u.model_dump(exclude_none=True)
        assert "items" in dump, "VentaEfectivoUpdate debe aceptar items"
        assert dump["items"][0]["cantidad"] == 2

    def test_update_sin_items_omite_el_campo(self):
        from src.dto.contratos_dto import VentaEfectivoUpdate

        u = VentaEfectivoUpdate(slip="S1")
        dump = u.model_dump(exclude_none=True)
        assert "items" not in dump

    def test_item_create_acepta_id_anexo(self):
        from src.dto.contratos_dto import ItemVentaEfectivoCreate

        i = ItemVentaEfectivoCreate(
            id_producto=1, cantidad=1, precio_venta=5, id_moneda=1, id_anexo=7
        )
        assert i.id_anexo == 7, "ItemVentaEfectivoCreate debe conservar id_anexo"

    def test_item_create_read_tiene_id_anexo(self):
        from src.dto.contratos_dto import ItemVentaEfectivoRead

        i = ItemVentaEfectivoRead(
            id_item_venta_efectivo=1,
            id_venta_efectivo=1,
            id_producto=1,
            cantidad=1,
            precio_venta=5,
            precio_compra=2,
            id_moneda=1,
            id_anexo=9,
        )
        assert i.id_anexo == 9


class TestValidacionStockPropio:
    async def test_repo_validar_acepta_id_venta_efectivo(self, db_session):
        """El parámetro existe y una venta inexistente no altera el resultado."""
        from src.repository.existencia_repo import ExistenciaRepository

        repo = ExistenciaRepository()
        r1 = await repo.validar_disponibilidad(db_session, 1, 1)
        r2 = await repo.validar_disponibilidad(
            db_session, 1, 1, id_venta_efectivo=999999
        )
        assert r2["disponible"] == r1["disponible"]

    async def test_service_validar_multiple_acepta_id_venta_efectivo(self, db_session):
        from src.services.existencia_service import ExistenciaService

        r = await ExistenciaService.validar_multiple(
            db_session,
            [{"id_producto": 1, "cantidad": 1}],
            id_venta_efectivo=999999,
        )
        assert "valido" in r

    def test_endpoint_validar_multiples_acepta_id_venta_efectivo(self, client):
        response = client.post(
            "/api/v1/existencias/validar-multiples",
            json={
                "productos": [{"id_producto": 1, "cantidad": 1}],
                "id_venta_efectivo": 999999,
            },
        )
        assert response.status_code == 200
        assert "valido" in response.json()


class TestCalculoMonto:
    def test_calcular_monto_items(self):
        from src.services.contrato_service import _calcular_monto_items

        assert _calcular_monto_items([]) == Decimal("0.00")
        assert _calcular_monto_items(
            [
                {"cantidad": 2, "precio_venta": 10.5},
                {"cantidad": 1, "precio_venta": 3},
            ]
        ) == Decimal("24.00")
        assert _calcular_monto_items(
            [{"cantidad": 3, "precio_venta": "7.33"}]
        ) == Decimal("21.99")


class TestVentaEfectivoUpdateHTTP:
    def test_put_items_cantidad_invalida_retorna_422(self, client):
        """Pydantic valida 'items' (cantidad gt=0) — antes se ignoraba el campo."""
        response = client.put(
            "/api/v1/ventas-efectivo/1",
            json={
                "slip": "S",
                "items": [
                    {"id_producto": 1, "cantidad": 0, "precio_venta": 1, "id_moneda": 1}
                ],
            },
        )
        assert response.status_code == 422, (
            f"esperado 422 por cantidad=0 en items, obtenido {response.status_code}"
        )

    def test_put_items_validos_sin_token_retorna_401(self, client):
        response = client.put(
            "/api/v1/ventas-efectivo/1",
            json={
                "slip": "S",
                "items": [
                    {"id_producto": 1, "cantidad": 1, "precio_venta": 1, "id_moneda": 1}
                ],
            },
        )
        assert response.status_code == 401

    def test_put_solo_slip_sin_token_retorna_401(self, client):
        response = client.put("/api/v1/ventas-efectivo/1", json={"slip": "S"})
        assert response.status_code == 401

    def test_delete_sin_token_retorna_401(self, client):
        response = client.delete("/api/v1/ventas-efectivo/1")
        assert response.status_code == 401


class TestVentaEfectivoFlujoCompleto:
    """Integración real: crear → monto calculado → editar → items persisten."""

    @staticmethod
    def _sql(sql: str, params: dict | None = None, fetch: bool = False):
        async def _go():
            engine = create_async_engine(DATABASE_URL)
            try:
                async with engine.begin() as conn:
                    result = await conn.execute(text(sql), params or {})
                    return result.scalar() if fetch else None
            finally:
                await engine.dispose()

        return asyncio.run(_go())

    @classmethod
    def _seed_stock(cls) -> tuple[int, int]:
        """Crea una existencia sintética para el producto 1 y limpia al final."""
        anexo_id = cls._sql(
            "SELECT id_anexo FROM anexo ORDER BY id_anexo LIMIT 1", fetch=True
        )
        moneda_id = cls._sql(
            "SELECT id_moneda FROM moneda ORDER BY id_moneda LIMIT 1", fetch=True
        )
        assert anexo_id is not None, "Se requiere un anexo para sembrar stock"
        assert moneda_id is not None, "Se requiere una moneda para sembrar stock"
        item_id = cls._sql(
            "INSERT INTO item_anexo "
            "(id_anexo, id_producto, entrada, vendido, precio_compra, "
            " precio_venta, id_moneda, codigo, a_vender) "
            "VALUES (:anexo, 1, 10, 0, 1, 1, :moneda, 'PYTEST-EFEC', false) "
            "RETURNING id_item_anexo",
            {"anexo": anexo_id, "moneda": moneda_id},
            fetch=True,
        )
        return item_id, anexo_id

    @staticmethod
    def _login(client):
        conexiones = client.get("/api/v1/conexiones").json()
        nombre_db = conexiones[0]["nombre_database"]
        r = client.post(
            "/api/v1/auth/login",
            json={"alias": "admin", "contrasenia": "admin123", "base_datos": nombre_db},
        )
        assert r.status_code == 200, r.text
        return r.json()["token"]

    def test_crear_editar_venta_persiste_items_y_monto(self, client):
        token = self._login(client)
        headers = {"Authorization": f"Bearer {token}"}

        id_item_anexo, id_anexo = self._seed_stock()
        try:
            r = client.post(
                "/api/v1/ventas-efectivo",
                headers=headers,
                json={
                    "slip": "PYTEST-EFEC",
                    "fecha": "2026-10-07",
                    "id_dependencia": 1,
                    "cajero": "pytest",
                    "id_moneda": 1,
                    "items": [
                        {
                            "id_producto": 1,
                            "cantidad": 2,
                            "precio_venta": 1200,
                            "id_moneda": 1,
                            "id_item_anexo": id_item_anexo,
                        }
                    ],
                },
            )
            assert r.status_code in (200, 201), r.text
            venta = r.json()
            id_ve = venta["id_venta_efectivo"]

            try:
                # Observación 1: el monto se calcula desde los items
                assert Decimal(str(venta["monto"])) == Decimal("2400.00"), (
                    f"monto debe ser 2400.00, obtenido {venta['monto']}"
                )
                # Observación 4/round-trip: id_anexo viaja en la respuesta
                assert venta["items"][0]["id_anexo"] == id_anexo, (
                    f"id_anexo debe ser {id_anexo}, obtenido "
                    f"{venta['items'][0].get('id_anexo')}"
                )

                # Observación 3: el PUT persiste los items y recalcula monto
                r = client.put(
                    f"/api/v1/ventas-efectivo/{id_ve}",
                    headers=headers,
                    json={
                        "slip": "PYTEST-EFEC",
                        "fecha": "2026-10-07",
                        "id_dependencia": 1,
                        "cajero": "pytest",
                        "items": [
                            {
                                "id_producto": 1,
                                "cantidad": 1,
                                "precio_venta": 1200,
                                "id_moneda": 1,
                                "id_anexo": id_anexo,
                            }
                        ],
                    },
                )
                assert r.status_code == 200, r.text
                actualizada = r.json()
                assert actualizada["items"][0]["cantidad"] == 1, (
                    "los items deben persistirse en update"
                )
                assert Decimal(str(actualizada["monto"])) == Decimal("1200.00"), (
                    f"monto debe recalcularse a 1200.00, obtenido {actualizada['monto']}"
                )

                # Persistencia real (GET)
                r = client.get(f"/api/v1/ventas-efectivo/{id_ve}")
                assert r.status_code == 200
                assert Decimal(str(r.json()["monto"])) == Decimal("1200.00")

                # Validación de stock en edición (excluye movimientos propios)
                r = client.put(
                    f"/api/v1/ventas-efectivo/{id_ve}",
                    headers=headers,
                    json={
                        "items": [
                            {
                                "id_producto": 1,
                                "cantidad": 999999,
                                "precio_venta": 1200,
                                "id_moneda": 1,
                                "id_anexo": id_anexo,
                            }
                        ],
                    },
                )
                assert r.status_code == 400, (
                    f"esperado 400 por stock insuficiente, obtenido {r.status_code}: {r.text}"
                )
                assert "Stock insuficiente" in r.json()["detail"]

                # Solo cabecera (sin items) debe seguir funcionando
                r = client.put(
                    f"/api/v1/ventas-efectivo/{id_ve}",
                    headers=headers,
                    json={"slip": "PYTEST-EFEC-EDIT"},
                )
                assert r.status_code == 200, r.text
            finally:
                client.delete(f"/api/v1/ventas-efectivo/{id_ve}", headers=headers)
        finally:
            self._sql(
                "DELETE FROM item_anexo WHERE id_item_anexo = :id",
                {"id": id_item_anexo},
            )

        # La venta quedó limpia
        r = client.get(f"/api/v1/ventas-efectivo/{id_ve}")
        assert r.status_code == 404
