from sqlmodel import SQLModel, Field
from pydantic import field_validator, model_validator
from typing import Optional, List
from datetime import date, datetime
from .ventas_dto import VentaRead
from .cuentas_dto import CuentaCreate, CuentaRead
from .especialidad_dto import EspecialidadRead

TIPOS_RELACION_VALIDOS = {"CLIENTE", "PROVEEDOR", "AMBAS"}


def _normalizar_tipo_relacion(valor: Optional[str]) -> Optional[str]:
    """Valida y normaliza el tipo de relación de un tercero."""
    if valor is None:
        return None
    normalizado = valor.strip().upper()
    if normalizado not in TIPOS_RELACION_VALIDOS:
        raise ValueError("tipo_relacion debe ser CLIENTE, PROVEEDOR o AMBAS")
    return normalizado


class ClienteNaturalRead(SQLModel):
    id_cliente: Optional[int] = None
    nombre: Optional[str] = None
    primer_apellido: Optional[str] = None
    segundo_apellido: Optional[str] = None
    carnet_identidad: Optional[str] = None
    codigo_expediente: Optional[str] = None
    numero_registro: Optional[str] = None
    catalogo: Optional[str] = None
    es_trabajador: Optional[bool] = False
    ocupacion: Optional[str] = None
    centro_trabajo: Optional[str] = None
    correo_trabajo: Optional[str] = None
    direccion_trabajo: Optional[str] = None
    telefono_trabajo: Optional[str] = None
    en_baja: Optional[bool] = False
    fecha_baja: Optional[date] = None
    vigencia: Optional[date] = None
    id_especialidad: Optional[int] = None


class ClienteJuridicaRead(SQLModel):
    id_cliente: Optional[int] = None
    codigo_reup: Optional[str] = None
    id_tipo_entidad: Optional[int] = None


class ClienteTCPRead(SQLModel):
    id_cliente: Optional[int] = None
    nombre: Optional[str] = None
    primer_apellido: Optional[str] = None
    segundo_apellido: Optional[str] = None
    direccion: Optional[str] = None
    numero_registro_proyecto: Optional[str] = None
    fecha_aprobacion: Optional[date] = None


class ProvinciaInfo(SQLModel):
    id_provincia: int = 0
    nombre: Optional[str] = None


class MunicipioInfo(SQLModel):
    id_municipio: int = 0
    nombre: Optional[str] = None


class ClienteNaturalData(SQLModel):
    id_especialidad: Optional[int] = None
    nombre: Optional[str] = None
    primer_apellido: Optional[str] = None
    segundo_apellido: Optional[str] = None
    carnet_identidad: Optional[str] = None
    codigo_expediente: Optional[str] = None
    numero_registro: Optional[str] = None
    catalogo: Optional[str] = None
    es_trabajador: Optional[bool] = False
    ocupacion: Optional[str] = None
    centro_trabajo: Optional[str] = None
    correo_trabajo: Optional[str] = None
    direccion_trabajo: Optional[str] = None
    telefono_trabajo: Optional[str] = None
    en_baja: Optional[bool] = False
    fecha_baja: Optional[date] = None
    vigencia: Optional[date] = None


class ClienteJuridicaData(SQLModel):
    codigo_reup: Optional[str] = None
    id_tipo_entidad: Optional[int] = None


class ClienteTCPData(SQLModel):
    nombre: Optional[str] = None
    primer_apellido: Optional[str] = None
    segundo_apellido: Optional[str] = None
    direccion: Optional[str] = None
    numero_registro_proyecto: Optional[str] = None
    fecha_aprobacion: Optional[date] = None


class ClienteBase(SQLModel):
    model_config = {"populate_by_name": True}

    codigo: Optional[str] = None
    nit: Optional[str] = None
    nombre: Optional[str] = None
    tipo_persona: str = "NATURAL"
    telefono: Optional[str] = None
    email: Optional[str] = None
    fax: Optional[str] = None
    web: Optional[str] = None
    id_provincia: Optional[int] = None
    id_municipio: Optional[int] = None
    codigo_postal: Optional[str] = None
    direccion: Optional[str] = None
    tipo_relacion: Optional[str] = None
    estado: Optional[str] = None
    fecha_registro: Optional[datetime] = None
    plazo_pago_dias: Optional[int] = Field(default=None, ge=1)
    valido: Optional[bool] = True
    campo: Optional[str] = None
    razon: Optional[str] = None


class ClienteCreate(ClienteBase):
    cliente_natural: Optional[ClienteNaturalData] = None
    cliente_juridica: Optional[ClienteJuridicaData] = None
    cliente_tcp: Optional[ClienteTCPData] = None
    cuentas: Optional[List[CuentaCreate]] = None

    @field_validator("tipo_relacion")
    @classmethod
    def _validar_tipo_relacion(cls, valor):
        return _normalizar_tipo_relacion(valor)


class ClienteRead(ClienteBase):
    model_config = {"populate_by_name": True}

    id_cliente: int = 0
    provincia: Optional[ProvinciaInfo] = None
    municipio: Optional[MunicipioInfo] = None
    cuentas: List[CuentaRead] = []
    cliente_natural: Optional[ClienteNaturalRead] = None
    cliente_juridica: Optional[ClienteJuridicaRead] = None
    cliente_tcp: Optional[ClienteTCPRead] = None
    # Nombre que debe verse en listados y selectores: nombre + apellidos en
    # personas naturales/TCP, razón social en jurídicas.
    nombre_completo: Optional[str] = None

    @model_validator(mode="after")
    def _componer_nombre_completo(self):
        if self.nombre_completo:
            return self
        from src.utils.nombres import componer_nombre_completo

        hijo = self.cliente_natural or self.cliente_tcp
        if hijo is not None:
            self.nombre_completo = componer_nombre_completo(
                hijo.nombre or self.nombre,
                hijo.primer_apellido,
                hijo.segundo_apellido,
            ) or self.nombre
        else:
            self.nombre_completo = self.nombre
        return self


class ClienteReadWithVentas(ClienteRead):
    ventas: List[VentaRead] = []


class ClienteUpdate(SQLModel):
    model_config = {"extra": "allow"}

    codigo: Optional[str] = None
    nombre: Optional[str] = None
    tipo_persona: Optional[str] = None
    nit: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    fax: Optional[str] = None
    web: Optional[str] = None
    id_provincia: Optional[int] = None
    id_municipio: Optional[int] = None
    codigo_postal: Optional[str] = None
    direccion: Optional[str] = None
    tipo_relacion: Optional[str] = None
    estado: Optional[str] = None
    fecha_registro: Optional[datetime] = None
    plazo_pago_dias: Optional[int] = Field(default=None, ge=1)
    valido: Optional[bool] = None
    campo: Optional[str] = None
    razon: Optional[str] = None
    cuentas: Optional[List[CuentaCreate]] = None
    cliente_natural: Optional[ClienteNaturalData] = None
    cliente_juridica: Optional[ClienteJuridicaData] = None
    cliente_tcp: Optional[ClienteTCPData] = None

    @field_validator("tipo_relacion")
    @classmethod
    def _validar_tipo_relacion(cls, valor):
        return _normalizar_tipo_relacion(valor)


class ClienteSimpleRead(SQLModel):
    id_cliente: int
    codigo: str
    nombre: Optional[str] = None
    nombre_completo: Optional[str] = None
    tipo_persona: Optional[str] = None
    estado: Optional[str] = None
    nit: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
