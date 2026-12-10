"""Herramientas de lectura y evidencia estructurada; sin dependencias del ERP."""
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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
    BUSCAR_CLIENTES = "buscar_clientes"
    BUSCAR_CONTRATOS = "buscar_contratos"
    BUSCAR_PRODUCTOS = "buscar_productos"
    CONTRATOS_POR_VENCER = "contratos_por_vencer"
    CONTAR_CLIENTES = "contar_clientes"
    CONTAR_VENCIMIENTOS = "contar_contratos_por_vencer"
    TOTAL_CONTRATOS = "total_contratos"
    STOCK_PRODUCTO = "consultar_stock_producto"
    BUSCAR_DOCUMENTOS = "buscar_documentos"


class RecordArguments(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    id: int = Field(gt=0, le=2_147_483_647)


class SearchLimit(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    limit: int = Field(default=5, ge=1, le=10)


def _clean_query(value: str) -> str:
    value = value.strip()
    if not 2 <= len(value) <= 100 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError("Texto de búsqueda inválido.")
    return value


class TextSearchArguments(SearchLimit):
    query: str = Field(min_length=2, max_length=100)
    field: Literal["nombre", "codigo"] = "nombre"

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        return _clean_query(value)


class DocumentSearchArguments(SearchLimit):
    query: str = Field(min_length=2, max_length=100)
    limit: int = Field(default=3, ge=1, le=5)

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        return _clean_query(value)


class ContractSearchArguments(SearchLimit):
    query: str | None = Field(default=None, min_length=2, max_length=100)
    field: Literal["nombre", "codigo"] = "nombre"
    id_cliente: int | None = Field(default=None, gt=0, le=2_147_483_647)

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str | None) -> str | None:
        return _clean_query(value) if value is not None else None

    @model_validator(mode="after")
    def require_filter(self):
        if self.query is None and self.id_cliente is None:
            raise ValueError("Se requiere nombre, código o identificador del cliente.")
        return self


class DateRangeArguments(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    desde: str = Field(min_length=10, max_length=10, pattern=r"^\d{4}-\d{2}-\d{2}$")
    hasta: str = Field(min_length=10, max_length=10, pattern=r"^\d{4}-\d{2}-\d{2}$")

    @model_validator(mode="after")
    def valid_interval(self):
        start, end = date.fromisoformat(self.desde), date.fromisoformat(self.hasta)
        if not 0 <= (end - start).days <= 365:
            raise ValueError("Intervalo inválido: máximo 366 días incluidos.")
        return self


class ExpirySearchArguments(DateRangeArguments):
    limit: int = Field(default=5, ge=1, le=10)


class ClientCountArguments(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    estado: Literal["ACTIVO", "INACTIVO", "TODOS"] = "ACTIVO"


class ContractTotalArguments(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    id_moneda: int = Field(gt=0, le=2_147_483_647)
    estado: str = Field(min_length=1, max_length=100)
    en_fecha: str = Field(min_length=10, max_length=10, pattern=r"^\d{4}-\d{2}-\d{2}$")

    @field_validator("estado")
    @classmethod
    def normalize_state(cls, value: str) -> str:
        value = value.strip()
        if not value or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise ValueError("Estado inválido.")
        return value

    @field_validator("en_fecha")
    @classmethod
    def validate_date(cls, value: str) -> str:
        date.fromisoformat(value)
        return value


class StockArguments(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    id_producto: int = Field(gt=0, le=2_147_483_647)


SearchArguments = TextSearchArguments | ContractSearchArguments | ExpirySearchArguments | DocumentSearchArguments
AggregateArguments = ClientCountArguments | DateRangeArguments | ContractTotalArguments | StockArguments



class ToolSpec(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    name: ToolName
    description: str
    permission: str
    table: str
    additional_permissions: tuple[str, ...] = ()

    def allowed_by(self, permissions: frozenset[str]) -> bool:
        return {self.permission, *self.additional_permissions} <= permissions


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


class DocumentFacts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    titulo: str = Field(min_length=1, max_length=150)
    version: str = Field(min_length=1, max_length=64)
    fragmento: int = Field(ge=1)
    texto: str = Field(min_length=1, max_length=800)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


Facts = ClientFacts | ContractFacts | ProductFacts | DocumentFacts


class Evidence(BaseModel):
    """Referencia a un registro autorizado, no una cita inventada por el LLM."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    table: str
    record_id: int
    reference: str
    facts: Facts


DecimalText = Annotated[str, Field(max_length=100, pattern=r"^-?\d+(?:\.\d+)?$")]


def decimal_text(value: Decimal | int) -> str:
    # Nunca convertir por float, ni redondear según el contexto Decimal global.
    if isinstance(value, bool) or not isinstance(value, (Decimal, int)):
        raise ValueError("Valor decimal inválido.")
    value = Decimal(value)
    if not value.is_finite():
        raise ValueError("Valor decimal inválido.")
    return format(value, "f")


class CountFacts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    cantidad: int = Field(ge=0)


class ContractTotalFacts(CountFacts):
    id_moneda: int = Field(gt=0)
    moneda: str = Field(max_length=100)
    monto_total: DecimalText


class StockFacts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    id_producto: int = Field(gt=0)
    stock_fisico: DecimalText


class AggregateEvidence(BaseModel):
    """Evidencia de una operación calculada, no un registro ficticio."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    reference: str
    tool: ToolName
    source_tables: tuple[str, ...]
    filters: AggregateArguments
    facts: ContractTotalFacts | StockFacts | CountFacts
    observed_at: datetime
    scope: Literal["tenant"] = "tenant"


class ToolResult(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    tool: ToolName
    evidence: Evidence | None = None
    # Las consultas puntuales conservan evidence; las búsquedas usan matches.
    matches: tuple[Evidence, ...] = Field(default=(), max_length=10)
    truncated: bool = False
    aggregate: AggregateEvidence | None = None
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

    async def search_authorized(
        self, tool: ToolSpec, arguments: SearchArguments,
    ) -> list[tuple[int, dict]]:
        """Revalidar permisos y devolver hasta limit + 1 registros ordenados.

        La fila adicional permite detectar resultados incompletos sin COUNT.
        No incluir la fila adicional en la evidencia remitida al modelo.
        """
        ...

    async def aggregate_authorized(
        self, tool: ToolSpec, arguments: AggregateArguments,
    ) -> dict | None:
        """Ejecutar una operación cerrada, revalidando permisos en la transacción.

        None significa que no se pudo resolver un registro de referencia;
        un conteo válido de cero debe devolverse explícitamente.
        """
        ...
