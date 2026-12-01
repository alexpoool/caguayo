"""Herramientas de lectura y evidencia estructurada; sin dependencias del ERP."""
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class ToolError(RuntimeError):
    """Errores sin SQL, credenciales ni contenido empresarial."""


class ToolDenied(ToolError):
    pass


class ToolInvalid(ToolError):
    pass


class ToolUnavailable(ToolError):
    pass


class ToolName(StrEnum):
    CLIENTE = "consultar_cliente"
    CONTRATO = "consultar_contrato"
    PRODUCTO = "consultar_producto"


class RecordArguments(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    id: int = Field(gt=0, le=2_147_483_647)


class ToolSpec(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    name: ToolName
    description: str
    permission: str
    table: str


class ClientFacts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    codigo: str | None = Field(max_length=50)
    nombre: str = Field(max_length=200)
    tipo_persona: str | None = Field(max_length=20)
    tipo_relacion: str = Field(max_length=20)
    estado: str = Field(max_length=20)
    valido: bool


class ContractFacts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    codigo: str | None = Field(max_length=50)
    nombre: str = Field(max_length=300)
    id_cliente: int
    estado: str = Field(max_length=100)
    fecha: str = Field(max_length=10)
    vigencia: str = Field(max_length=10)
    monto: str = Field(max_length=80)
    moneda: str = Field(max_length=100)


class ProductFacts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    codigo: str | None = Field(max_length=50)
    nombre: str = Field(max_length=150)
    id_subcategoria: int
    precio_venta: str = Field(max_length=80)
    moneda: str = Field(max_length=100)


Facts = ClientFacts | ContractFacts | ProductFacts


class Evidence(BaseModel):
    """Referencia a un registro autorizado, no una cita inventada por el LLM."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    table: str
    record_id: int
    reference: str
    facts: Facts


class ToolResult(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    tool: ToolName
    evidence: Evidence | None = None
    # Sin registro visible: no inferir inexistencia fuera del ámbito autorizado.


class AuthorizedToolSource(Protocol):
    async def permissions(self) -> frozenset[str]:
        """Consultar permisos vigentes de la identidad interna autenticada."""
        ...

    async def read_authorized(self, tool: ToolSpec, record_id: int) -> dict | None:
        """Volver a verificar sesión, tenant y permiso antes de leer datos.

        Devolver exclusivamente los campos de la proyección aprobada.
        La identidad pertenece al adaptador, no a los argumentos del LLM.
        """
        ...
