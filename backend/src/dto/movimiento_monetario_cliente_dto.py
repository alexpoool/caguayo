from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import Field, field_validator
from sqlmodel import SQLModel


class MovimientoMonetarioClienteCreate(SQLModel):
    id_cliente: int = Field(gt=0)
    id_moneda: int = Field(gt=0)
    id_factura_servicio: Optional[int] = Field(default=None, gt=0)
    id_pago: Optional[int] = Field(default=None, gt=0)
    tipo: str = Field(pattern="^(ENTRADA|SALIDA)$")
    concepto: str = Field(min_length=1, max_length=2000)
    monto: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    fecha_efectiva: date
    fecha_prevista: Optional[date] = None
    medio_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    referencia: Optional[str] = Field(default=None, max_length=150)
    justificante: str = Field(min_length=1, max_length=5000)
    origen: Optional[str] = None
    destino: Optional[str] = None
    clave_idempotencia: str = Field(min_length=1, max_length=120)

    @field_validator("tipo", "clave_idempotencia", mode="before")
    @classmethod
    def normalizar_textos(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("El valor no puede estar vacío.")
        return value

    @field_validator("medio_pago")
    @classmethod
    def validar_medio_pago(cls, value: str) -> str:
        value = value.strip().upper()
        if value not in {"TRANSFERENCIA", "EFECTIVO", "CHEQUE", "OTRO"}:
            raise ValueError("medio_pago debe ser TRANSFERENCIA, EFECTIVO, CHEQUE u OTRO.")
        return value

    @field_validator("concepto", "justificante")
    @classmethod
    def validar_textos_obligatorios(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El concepto y el justificante son obligatorios.")
        return value


class MovimientoMotivoInput(SQLModel):
    motivo: str = Field(min_length=1, max_length=2000)

    @field_validator("motivo")
    @classmethod
    def validar_motivo(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El motivo es obligatorio.")
        return value
