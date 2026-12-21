from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import Field, field_validator
from sqlmodel import SQLModel


class AplicacionPagoInput(SQLModel):
    id_factura_cobro: int = Field(gt=0)
    monto_aplicado: Decimal = Field(gt=0, max_digits=15, decimal_places=2)


class PagoCreate(SQLModel):
    id_cliente: int = Field(gt=0)
    id_moneda: int = Field(gt=0)
    fecha: date
    monto: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    tipo_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: str = Field(min_length=1, max_length=100)
    clave_idempotencia: str = Field(min_length=1, max_length=100)
    observaciones: Optional[str] = None
    aplicaciones: List[AplicacionPagoInput] = Field(min_length=1)

    @field_validator("clave_idempotencia")
    @classmethod
    def validar_clave_idempotencia(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("La clave de idempotencia es obligatoria.")
        return value

    @field_validator("tipo_pago")
    @classmethod
    def validar_tipo_pago(cls, value: str) -> str:
        value = value.strip().upper()
        if value not in {"TRANSFERENCIA", "EFECTIVO", "CHEQUE", "OTRO"}:
            raise ValueError("tipo_pago debe ser TRANSFERENCIA, EFECTIVO, CHEQUE u OTRO.")
        return value

    @field_validator("referencia")
    @classmethod
    def validar_referencia(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("La referencia del pago es obligatoria.")
        return value


class PagoRead(SQLModel):
    id_pago: int
    id_cliente: int
    id_moneda: int
    fecha: date
    monto: Decimal
    tipo_pago: str
    referencia: str
    referencia_normalizada: str
    estado: str
    monto_distribuido: Decimal
    monto_sin_distribuir: Decimal


class FacturaCobroRead(SQLModel):
    id_factura_cobro: int
    tipo_origen: str
    id_factura: Optional[int] = None
    id_factura_servicio: Optional[int] = None
    codigo_factura: Optional[str] = None
    id_cliente: int
    id_moneda: int
    importe: Decimal
    pagado: Decimal
    saldo: Decimal


class PagoDetalleRead(PagoRead):
    aplicaciones: List[dict] = []


class PagoFacturaCreate(SQLModel):
    fecha: date
    monto: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    tipo_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: str = Field(min_length=1, max_length=100)
    clave_idempotencia: str = Field(min_length=1, max_length=100)
    observaciones: Optional[str] = None

    @field_validator("clave_idempotencia")
    @classmethod
    def validar_clave_idempotencia_factura(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("La clave de idempotencia es obligatoria.")
        return value

    @field_validator("tipo_pago")
    @classmethod
    def validar_tipo_pago_factura(cls, value: str) -> str:
        value = value.strip().upper()
        if value not in {"TRANSFERENCIA", "EFECTIVO", "CHEQUE", "OTRO"}:
            raise ValueError("tipo_pago debe ser TRANSFERENCIA, EFECTIVO, CHEQUE u OTRO.")
        return value

    @field_validator("referencia")
    @classmethod
    def validar_referencia_factura(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("La referencia del pago es obligatoria.")
        return value


class ReversionDistribucionInput(SQLModel):
    id_distribucion: int = Field(gt=0)
    monto_revertido: Decimal = Field(gt=0, max_digits=15, decimal_places=2)


class DevolucionCreate(SQLModel):
    fecha: date
    monto: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    razon: str = Field(min_length=1, max_length=2000)
    tipo: str = Field(default="PARCIAL", pattern="^(PARCIAL|ANULACION)$")
    reversiones: List[ReversionDistribucionInput] = Field(min_length=1)

    @field_validator("razon")
    @classmethod
    def validar_razon_devolucion(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("La razón de la devolución es obligatoria.")
        return value


class EntregaDevolucionCreate(SQLModel):
    fecha: date
    monto: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    tipo_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: Optional[str] = Field(default=None, max_length=100)
    observaciones: Optional[str] = None

    @field_validator("tipo_pago")
    @classmethod
    def validar_tipo_entrega(cls, value: str) -> str:
        value = value.strip().upper()
        if value not in {"TRANSFERENCIA", "EFECTIVO", "CHEQUE", "OTRO"}:
            raise ValueError("Método de devolución no válido.")
        return value


class EntregaDevolucionRead(SQLModel):
    id_entrega: int
    fecha: date
    monto: Decimal
    tipo_pago: str
    referencia: Optional[str] = None
    observaciones: Optional[str] = None


class DevolucionRead(SQLModel):
    id_devolucion: int
    id_pago: int
    tipo: str
    fecha: date
    monto: Decimal
    razon: str
    monto_entregado: Decimal
    saldo_pendiente: Decimal
    estado: str
    entregas: List[EntregaDevolucionRead] = []
    reversiones: List[dict] = []
