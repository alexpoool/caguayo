from datetime import date
import json
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Registra los modelos del módulo en SQLModel.metadata.
from src.models.pagos_proyecto import PagoProyecto, DistribucionPago  # noqa: F401


CENTAVO = Decimal("0.01")


def _importe_valido(value: Decimal) -> Decimal:
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("El importe no es válido.")
    if amount <= 0:
        raise ValueError("El importe debe ser mayor que cero.")
    if amount != amount.quantize(CENTAVO):
        raise ValueError("El importe admite como máximo dos decimales.")
    return amount


def _fecha_no_futura(value: date, campo: str) -> None:
    if value > date.today():
        raise ValueError("La fecha de " + campo + " no puede ser futura.")


async def _bloquear_cliente_moneda(
    db: AsyncSession, id_cliente: int, id_moneda: int
) -> None:
    clave = "pagos-proyecto:" + str(id_cliente) + ":" + str(id_moneda)
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:clave))"),
        {"clave": clave},
    )


async def _registrar_auditoria(
    db: AsyncSession,
    id_pago_proyecto: int,
    accion: str,
    detalle: dict,
    id_usuario: int,
) -> None:
    await db.execute(
        text(
            """
            INSERT INTO auditoria_pago_proyecto (
                id_pago_proyecto, accion, detalle, id_usuario
            )
            VALUES (
                :id_pago, :accion, CAST(:detalle AS jsonb), :id_usuario
            )
            """
        ),
        {
            "id_pago": id_pago_proyecto,
            "accion": accion,
            "detalle": json.dumps(detalle, ensure_ascii=False, default=str),
            "id_usuario": id_usuario,
        },
    )


async def buscar_clientes(db: AsyncSession, texto_busqueda: str = "") -> list[dict]:
    termino = "%" + texto_busqueda.strip() + "%"
    result = await db.execute(
        text(
            """
            SELECT id_cliente, nombre, nit
            FROM clientes
            WHERE estado = 'ACTIVO'
              AND tipo_relacion IN ('CLIENTE', 'AMBAS')
              AND (:busqueda = '%%' OR nombre ILIKE :busqueda OR nit ILIKE :busqueda)
            ORDER BY nombre, id_cliente
            LIMIT 50
            """
        ),
        {"busqueda": termino},
    )
    return [dict(row) for row in result.mappings().all()]


async def listar_monedas(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        text(
            """
            SELECT id_moneda, nombre, denominacion, simbolo
            FROM moneda
            ORDER BY denominacion, id_moneda
            """
        )
    )
    return [dict(row) for row in result.mappings().all()]


async def obtener_facturas_pendientes(
    db: AsyncSession, id_cliente: int, id_moneda: int
) -> dict:
    result = await db.execute(
        text(
            """
            SELECT
                f.id_factura,
                f.codigo_factura,
                f.fecha,
                f.monto,
                f.pago_actual,
                (f.monto - f.pago_actual) AS saldo_pendiente
            FROM factura AS f
            JOIN contrato AS c ON c.id_contrato = f.id_contrato
            WHERE f.id_cliente = :id_cliente
              AND c.id_moneda = :id_moneda
              AND UPPER(COALESCE(f.tipo, 'FACTURA')) = 'FACTURA'
              AND UPPER(COALESCE(f.estado, 'ACTIVA')) = 'ACTIVA'
              AND (f.monto - f.pago_actual) > 0
              AND EXISTS (
                  SELECT 1 FROM proyectos_servicio AS ps
                  WHERE ps.id_contrato = f.id_contrato
              )
            ORDER BY f.fecha, f.id_factura
            """
        ),
        {"id_cliente": id_cliente, "id_moneda": id_moneda},
    )
    facturas = [dict(row) for row in result.mappings().all()]
    total = sum((Decimal(row["saldo_pendiente"]) for row in facturas), Decimal("0.00"))
    reservado = (
        await db.execute(
            text(
                """
                SELECT COALESCE(
                    SUM(p.monto - COALESCE(d.total_aplicado, 0)), 0
                )
                FROM pago_proyecto AS p
                LEFT JOIN (
                    SELECT id_pago_proyecto, SUM(monto_aplicado) AS total_aplicado
                    FROM distribucion_pago
                    GROUP BY id_pago_proyecto
                ) AS d ON d.id_pago_proyecto = p.id_pago_proyecto
                WHERE p.id_cliente = :id_cliente
                  AND p.id_moneda = :id_moneda
                  AND p.estado = 'PENDIENTE_DISTRIBUCION'
                """
            ),
            {"id_cliente": id_cliente, "id_moneda": id_moneda},
        )
    ).scalar_one()
    disponible = max(total - Decimal(reservado or 0), Decimal("0.00"))
    return {
        "facturas": facturas,
        "total_pendiente": total,
        "disponible_nuevo_pago": disponible,
    }


async def listar_pagos(db: AsyncSession) -> list[dict]:
    result = await db.execute(
        text(
            """
            SELECT
                p.id_pago_proyecto,
                p.id_cliente,
                cl.nombre AS cliente,
                p.id_moneda,
                m.denominacion AS moneda,
                p.fecha,
                p.monto,
                p.tipo_pago,
                p.referencia,
                p.estado,
                COALESCE(SUM(d.monto_aplicado), 0)::numeric(15,2) AS total_aplicado,
                (p.monto - COALESCE(SUM(d.monto_aplicado), 0))::numeric(15,2)
                    AS pendiente_aplicar
            FROM pago_proyecto AS p
            JOIN clientes AS cl ON cl.id_cliente = p.id_cliente
            JOIN moneda AS m ON m.id_moneda = p.id_moneda
            LEFT JOIN distribucion_pago AS d
                ON d.id_pago_proyecto = p.id_pago_proyecto
            GROUP BY p.id_pago_proyecto, cl.nombre, m.denominacion
            ORDER BY p.fecha DESC, p.id_pago_proyecto DESC
            """
        )
    )
    return [dict(row) for row in result.mappings().all()]


async def obtener_detalle_distribucion(
    db: AsyncSession, id_pago_proyecto: int
) -> dict:
    pago = (
        await db.execute(
            text("""
                SELECT p.id_pago_proyecto, p.monto,
                       COALESCE(SUM(d.monto_aplicado), 0)::numeric(15,2)
                           AS total_distribuido,
                       (p.monto - COALESCE(SUM(d.monto_aplicado), 0))::numeric(15,2)
                           AS pendiente_aplicar
                FROM pago_proyecto AS p
                LEFT JOIN distribucion_pago AS d
                  ON d.id_pago_proyecto = p.id_pago_proyecto
                WHERE p.id_pago_proyecto = :id_pago
                GROUP BY p.id_pago_proyecto
            """),
            {"id_pago": id_pago_proyecto},
        )
    ).mappings().first()
    if not pago:
        raise ValueError("El pago no existe.")

    result = await db.execute(
        text("""
            SELECT
                d.id_distribucion_pago,
                f.id_factura,
                f.codigo_factura,
                f.fecha AS fecha_factura,
                f.monto AS importe_factura,
                d.monto_aplicado,
                d.fecha_aplicacion
            FROM distribucion_pago AS d
            JOIN factura AS f ON f.id_factura = d.id_factura
            WHERE d.id_pago_proyecto = :id_pago
            ORDER BY d.fecha_aplicacion, f.fecha, f.id_factura,
                     d.id_distribucion_pago
        """),
        {"id_pago": id_pago_proyecto},
    )
    return {
        "id_pago_proyecto": id_pago_proyecto,
        "total_pago": pago["monto"],
        "total_distribuido": pago["total_distribuido"],
        "pendiente_aplicar": pago["pendiente_aplicar"],
        "facturas": [dict(row) for row in result.mappings().all()],
    }


async def crear_pago(
    db: AsyncSession,
    data: dict[str, Any],
    id_usuario: int,
) -> dict:
    amount = _importe_valido(data["monto"])
    _fecha_no_futura(data["fecha"], "recepción")
    reference = str(data["referencia"]).strip()
    normalized = reference.upper()
    idempotency = str(data["clave_idempotencia"])

    try:
        await _bloquear_cliente_moneda(db, data["id_cliente"], data["id_moneda"])

        existing = (
            await db.execute(
                text(
                    """
                    SELECT *
                    FROM pago_proyecto
                    WHERE clave_idempotencia = :clave
                    """
                ),
                {"clave": idempotency},
            )
        ).mappings().first()
        if existing:
            same = (
                existing["id_cliente"] == data["id_cliente"]
                and existing["id_moneda"] == data["id_moneda"]
                and Decimal(existing["monto"]) == amount
                and existing["fecha"] == data["fecha"]
                and existing["referencia_normalizada"] == normalized
                and existing["tipo_pago"] == data["tipo_pago"]
                and existing["observaciones"] == data.get("observaciones")
            )
            if not same:
                raise ValueError(
                    "La clave de idempotencia ya fue utilizada con otros datos."
                )
            await db.commit()
            return dict(existing)

        client_exists = (
            await db.execute(
                text(
                    """
                    SELECT 1 FROM clientes
                    WHERE id_cliente = :id_cliente
                      AND estado = 'ACTIVO'
                      AND tipo_relacion IN ('CLIENTE', 'AMBAS')
                    """
                ),
                {"id_cliente": data["id_cliente"]},
            )
        ).scalar_one_or_none()
        if not client_exists:
            raise ValueError("El cliente no existe, está inactivo o no es cliente.")

        currency_exists = (
            await db.execute(
                text("SELECT 1 FROM moneda WHERE id_moneda = :id_moneda"),
                {"id_moneda": data["id_moneda"]},
            )
        ).scalar_one_or_none()
        if not currency_exists:
            raise ValueError("La moneda seleccionada no existe.")

        duplicate = (
            await db.execute(
                text(
                    """
                    SELECT 1 FROM pago_proyecto
                    WHERE referencia_normalizada = :referencia
                    """
                ),
                {"referencia": normalized},
            )
        ).scalar_one_or_none()
        if duplicate:
            raise ValueError("La referencia ya fue utilizada y no puede repetirse.")

        pendientes = await obtener_facturas_pendientes(
            db, data["id_cliente"], data["id_moneda"]
        )
        disponible = Decimal(pendientes["disponible_nuevo_pago"])
        if amount > disponible:
            raise ValueError(
                "El pago supera el total pendiente disponible del cliente. "
                "Máximo permitido: " + format(max(disponible, Decimal("0.00")), ".2f")
            )

        inserted = (
            await db.execute(
                text(
                    """
                    INSERT INTO pago_proyecto (
                        id_cliente, id_moneda, fecha, monto, tipo_pago,
                        referencia, referencia_normalizada, clave_idempotencia,
                        observaciones, estado, id_usuario
                    )
                    VALUES (
                        :id_cliente, :id_moneda, :fecha, :monto, :tipo_pago,
                        :referencia, :referencia_normalizada, :clave_idempotencia,
                        :observaciones, 'PENDIENTE_DISTRIBUCION', :id_usuario
                    )
                    RETURNING *
                    """
                ),
                {
                    "id_cliente": data["id_cliente"],
                    "id_moneda": data["id_moneda"],
                    "fecha": data["fecha"],
                    "monto": amount,
                    "tipo_pago": data["tipo_pago"],
                    "referencia": reference,
                    "referencia_normalizada": normalized,
                    "clave_idempotencia": idempotency,
                    "observaciones": data.get("observaciones"),
                    "id_usuario": id_usuario,
                },
            )
        ).mappings().one()
        await _registrar_auditoria(
            db,
            inserted["id_pago_proyecto"],
            "PAGO_REGISTRADO",
            {
                "id_cliente": data["id_cliente"],
                "id_moneda": data["id_moneda"],
                "fecha": data["fecha"].isoformat(),
                "monto": format(amount, ".2f"),
                "referencia": reference,
                "tipo_pago": data["tipo_pago"],
            },
            id_usuario,
        )
        await db.commit()
        return dict(inserted)
    except Exception:
        await db.rollback()
        raise


async def distribuir_pago(
    db: AsyncSession,
    id_pago_proyecto: int,
    fecha_aplicacion: date,
    clave_idempotencia: str,
    aplicaciones: list[dict[str, Any]],
    id_usuario: int,
) -> dict:
    _fecha_no_futura(fecha_aplicacion, "aplicación")
    if not aplicaciones:
        raise ValueError("Debe indicar al menos una factura para distribuir el pago.")

    try:
        payment = (
            await db.execute(
                text(
                    """
                    SELECT * FROM pago_proyecto
                    WHERE id_pago_proyecto = :id
                    FOR UPDATE
                    """
                ),
                {"id": id_pago_proyecto},
            )
        ).mappings().first()
        if not payment:
            raise ValueError("El pago no existe.")
        if payment["estado"] == "ANULADO":
            raise ValueError("No se puede distribuir un pago anulado.")

        await _bloquear_cliente_moneda(
            db, payment["id_cliente"], payment["id_moneda"]
        )

        applied_before = (
            await db.execute(
                text(
                    """
                    SELECT COALESCE(SUM(monto_aplicado), 0)
                    FROM distribucion_pago
                    WHERE id_pago_proyecto = :id
                    """
                ),
                {"id": id_pago_proyecto},
            )
        ).scalar_one()
        remaining = Decimal(payment["monto"]) - Decimal(applied_before or 0)

        requested_total = Decimal("0.00")
        normalized_items = []
        for item in aplicaciones:
            amount = _importe_valido(item["monto_aplicado"])
            requested_total += amount
            normalized_items.append((item["id_factura"], amount))

        existing_rows = (
            await db.execute(
                text(
                    """
                    SELECT id_pago_proyecto, id_factura, monto_aplicado
                    FROM distribucion_pago
                    WHERE clave_idempotencia LIKE :prefijo
                    """
                ),
                {"prefijo": str(clave_idempotencia) + ":%"},
            )
        ).mappings().all()
        if existing_rows:
            actual = sorted(
                (
                    row["id_pago_proyecto"],
                    row["id_factura"],
                    Decimal(row["monto_aplicado"]),
                )
                for row in existing_rows
            )
            esperado = sorted(
                (id_pago_proyecto, id_factura, amount)
                for id_factura, amount in normalized_items
            )
            if actual != esperado:
                raise ValueError(
                    "La clave de idempotencia de distribución ya fue utilizada con otros datos."
                )
            total_actual = Decimal(applied_before or 0)
            pendiente_actual = Decimal(payment["monto"]) - total_actual
            await db.commit()
            return {
                "id_pago_proyecto": id_pago_proyecto,
                "estado": payment["estado"],
                "total_aplicado": total_actual,
                "pendiente_aplicar": pendiente_actual,
            }

        if remaining <= 0:
            raise ValueError("El pago ya está completamente distribuido.")
        if requested_total > remaining:
            raise ValueError(
                "La distribución supera el importe pendiente de aplicar del pago."
            )

        for id_factura, amount in normalized_items:
            invoice = (
                await db.execute(
                    text(
                        """
                        SELECT
                            f.id_factura, f.id_cliente, f.tipo, f.estado,
                            f.monto, f.pago_actual, c.id_moneda
                        FROM factura AS f
                        JOIN contrato AS c ON c.id_contrato = f.id_contrato
                        WHERE f.id_factura = :id_factura
                          AND EXISTS (
                              SELECT 1 FROM proyectos_servicio AS ps
                              WHERE ps.id_contrato = f.id_contrato
                          )
                        FOR UPDATE OF f
                        """
                    ),
                    {"id_factura": id_factura},
                )
            ).mappings().first()
            if not invoice:
                raise ValueError("Una de las facturas seleccionadas no existe.")
            if invoice["id_cliente"] != payment["id_cliente"]:
                raise ValueError("La factura pertenece a otro cliente.")
            if invoice["id_moneda"] != payment["id_moneda"]:
                raise ValueError("La factura tiene una moneda diferente a la del pago.")
            if str(invoice["tipo"]).upper() != "FACTURA":
                raise ValueError("Las prefacturas no admiten aplicaciones de pagos.")
            if str(invoice["estado"]).upper() != "ACTIVA":
                raise ValueError("La factura no está activa.")
            balance = Decimal(invoice["monto"]) - Decimal(invoice["pago_actual"])
            if amount > balance:
                raise ValueError(
                    "La aplicación supera el saldo pendiente de la factura "
                    + str(id_factura)
                    + ". Saldo: "
                    + format(balance, ".2f")
                )

            await db.execute(
                text(
                    """
                    INSERT INTO distribucion_pago (
                        id_pago_proyecto, id_factura, monto_aplicado,
                        fecha_aplicacion, clave_idempotencia, id_usuario
                    )
                    VALUES (
                        :id_pago, :id_factura, :monto,
                        :fecha, :clave_idempotencia, :id_usuario
                    )
                    """
                ),
                {
                    "id_pago": id_pago_proyecto,
                    "id_factura": id_factura,
                    "monto": amount,
                    "fecha": fecha_aplicacion,
                    "clave_idempotencia": str(clave_idempotencia) + ":" + str(id_factura),
                    "id_usuario": id_usuario,
                },
            )
            await db.execute(
                text(
                    """
                    UPDATE factura
                    SET pago_actual = pago_actual + :monto
                    WHERE id_factura = :id_factura
                    """
                ),
                {"monto": amount, "id_factura": id_factura},
            )

        applied_after = Decimal(applied_before or 0) + requested_total
        pending_after = Decimal(payment["monto"]) - applied_after
        status = "APLICADO" if pending_after == 0 else "PENDIENTE_DISTRIBUCION"
        await db.execute(
            text(
                """
                UPDATE pago_proyecto
                SET estado = :estado
                WHERE id_pago_proyecto = :id
                """
            ),
            {"estado": status, "id": id_pago_proyecto},
        )
        await _registrar_auditoria(
            db,
            id_pago_proyecto,
            "PAGO_DISTRIBUIDO",
            {
                "aplicaciones": [
                    {
                        "id_factura": id_factura,
                        "monto_aplicado": format(amount, ".2f"),
                    }
                    for id_factura, amount in normalized_items
                ],
                "fecha_aplicacion": fecha_aplicacion.isoformat(),
                "total_aplicado_acumulado": format(applied_after, ".2f"),
                "pendiente_aplicar": format(pending_after, ".2f"),
                "estado": status,
                "clave_idempotencia": str(clave_idempotencia),
            },
            id_usuario,
        )
        await db.commit()
        return {
            "id_pago_proyecto": id_pago_proyecto,
            "estado": status,
            "total_aplicado": applied_after,
            "pendiente_aplicar": pending_after,
        }
    except Exception:
        await db.rollback()
        raise
