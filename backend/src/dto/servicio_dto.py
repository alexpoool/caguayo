from typing import Optional, List
from datetime import date
from decimal import Decimal
from sqlmodel import SQLModel, Field
from pydantic import field_validator, model_validator
from src.core.rounding import round_to_two_decimals


BUSINESS_DECIMAL_FIELDS = {
    "precio", "valor", "cantidad", "precio_ajustado", "cobro", "por_cobrar",
    "importe", "pagado", "monto", "monto_disponible", "porcentaje_agencia",
    "importe_agencia", "porciento_gestion", "porciento_empresa", "devengado",
    "tributario", "tributario_monto", "comision_bancaria", "neto_pagar",
    "gasto_empresa", "a_cobrar", "impuesto_venta_onat", "ajuste_porciento",
    "ajuste_valor", "tasa", "salario", "horas_extras", "deducciones",
    "bonificaciones", "salario_base", "neto_a_cobrar",
}


class BusinessDecimalDTO(SQLModel):
    """Redondea campos de negocio del módulo de servicios antes de validar."""

    @model_validator(mode="before")
    @classmethod
    def redondear_campos_de_negocio(cls, values):
        def normalize(value):
            if isinstance(value, list):
                return [normalize(item) for item in value]
            if isinstance(value, dict):
                result = {}
                for key, item in value.items():
                    if key in BUSINESS_DECIMAL_FIELDS and item is not None:
                        try:
                            result[key] = round_to_two_decimals(item)
                        except (TypeError, ValueError):
                            result[key] = item
                    else:
                        result[key] = normalize(item)
                return result
            return value

        return normalize(values)


TIPOS_PAGO_VALIDOS = {"TRANSFERENCIA", "EFECTIVO", "CHEQUE", "OTRO"}


# ==========================================
# SERVICIOS
# ==========================================
class ServicioBase(BusinessDecimalDTO):
    codigo_servicio: Optional[str] = None
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = None
    precio: Decimal = Decimal("0.00")
    id_moneda: Optional[int] = None
    observaciones: Optional[str] = None


class ServicioCreate(ServicioBase):
    pass


class ServicioRead(ServicioBase):
    id_servicio: int


class ServicioUpdate(BusinessDecimalDTO):
    codigo_servicio: Optional[str] = None
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = None
    precio: Optional[Decimal] = None
    id_moneda: Optional[int] = None
    observaciones: Optional[str] = None


# ==========================================
# SOLICITUD SERVICIO
# ==========================================
class SolicitudServicioBase(BusinessDecimalDTO):
    id_cliente: Optional[int] = None
    id_contrato: Optional[int] = None
    id_suplemento: Optional[int] = None
    codigo_solicitud: Optional[str] = None
    nombres_rep: Optional[str] = None
    apellido1_rep: Optional[str] = None
    apellido2_rep: Optional[str] = None
    ci_rep: Optional[str] = None
    telefono_rep: Optional[str] = None
    cargo: Optional[str] = None
    descripcion: Optional[str] = None
    fecha_solicitud: date
    fecha_entrega: Optional[date] = None
    estado: Optional[str] = None
    observaciones: Optional[str] = None
    material_asumido_x: bool = False
    id_usuario: Optional[int] = None
    aprobado: bool = False
    codigo_proyecto: Optional[str] = None
    # Escritos por la migración, no por la aplicación. Van en el Base para que el
    # `read` los devuelva y la pantalla pueda avisar de que el estado es
    # provisional. `estado_por_revisar` no se manda en el `create` a propósito:
    # sólo la migración los pone en True.
    estado_por_revisar: bool = False
    motivo_revision: Optional[str] = None


class SolicitudServicioCreate(SolicitudServicioBase):
    pass


class SolicitudServicioRead(SolicitudServicioBase):
    id_solicitud_servicio: int


class SolicitudServicioUpdate(BusinessDecimalDTO):
    id_cliente: Optional[int] = None
    id_contrato: Optional[int] = None
    id_suplemento: Optional[int] = None
    nombres_rep: Optional[str] = None
    apellido1_rep: Optional[str] = None
    apellido2_rep: Optional[str] = None
    ci_rep: Optional[str] = None
    telefono_rep: Optional[str] = None
    cargo: Optional[str] = None
    descripcion: Optional[str] = None
    fecha_solicitud: Optional[date] = None
    fecha_entrega: Optional[date] = None
    estado: Optional[str] = None
    observaciones: Optional[str] = None
    material_asumido_x: Optional[bool] = None
    id_usuario: Optional[int] = None
    aprobado: Optional[bool] = None


# ==========================================
# ETAPAS
# ==========================================
class EtapaBase(BusinessDecimalDTO):
    numero_etapa: Optional[int] = None
    nombre_etapa: Optional[str] = None
    fecha_entrega: Optional[date] = None
    fecha_pago: Optional[date] = None
    descripcion: Optional[str] = None
    valor: Decimal = Decimal("0.00")
    id_moneda: Optional[int] = None
    pagada: bool = False
    tipo_etapa: Optional[str] = "TAREAS"


class EtapaCreate(EtapaBase):
    id_solicitud_servicio: int


class EtapaRead(EtapaBase):
    id_etapa: int
    id_solicitud_servicio: int


class EtapaUpdate(BusinessDecimalDTO):
    numero_etapa: Optional[int] = None
    nombre_etapa: Optional[str] = None
    fecha_entrega: Optional[date] = None
    fecha_pago: Optional[date] = None
    descripcion: Optional[str] = None
    valor: Optional[Decimal] = None
    id_moneda: Optional[int] = None
    pagada: Optional[bool] = None
    tipo_etapa: Optional[str] = None


# ==========================================
# TAREAS ETAPA
# ==========================================
class TareaEtapaBase(BusinessDecimalDTO):
    id_servicio: Optional[int] = None
    codigo_extendido: Optional[str] = None
    concepto_modificado: Optional[str] = None
    unidad_medida: Optional[str] = None
    cantidad: Decimal = Decimal("0.00")
    precio_ajustado: Decimal = Decimal("0.00")
    id_moneda: Optional[int] = None
    observaciones_ajustadas: Optional[str] = None


class TareaEtapaCreate(TareaEtapaBase):
    id_etapa: int


class TareaEtapaRead(TareaEtapaBase):
    id_tarea_etapa: int
    id_etapa: int


class TareaEtapaUpdate(BusinessDecimalDTO):
    id_servicio: Optional[int] = None
    codigo_extendido: Optional[str] = None
    concepto_modificado: Optional[str] = None
    unidad_medida: Optional[str] = None
    cantidad: Optional[Decimal] = None
    precio_ajustado: Optional[Decimal] = None
    id_moneda: Optional[int] = None
    observaciones_ajustadas: Optional[str] = None


# ==========================================
# PERSONA ETAPA
# ==========================================
class PersonaEtapaBase(BusinessDecimalDTO):
    cobro: Decimal = Decimal("0.00")
    id_moneda: Optional[int] = None
    liquidada: bool = False
    por_cobrar: Decimal = Decimal("0.00")
    # Los escribe la migración, no la aplicación: sirven para que la pantalla
    # avise de que la etapa de esta persona es una suposición. Van en el Base
    # para que también los devuelva el `read`.
    asignada_por_migracion: bool = False
    motivo_asignacion: Optional[str] = None


class PersonaEtapaCreate(PersonaEtapaBase):
    id_etapa: int
    id_persona: int


class PersonaEtapaRead(PersonaEtapaBase):
    id_etapa: int
    id_persona: int


class PersonaEtapaUpdate(BusinessDecimalDTO):
    id_persona: Optional[int] = None
    cobro: Optional[Decimal] = None
    id_moneda: Optional[int] = None
    liquidada: Optional[bool] = None
    por_cobrar: Optional[Decimal] = None


# ==========================================
# FACTURA SERVICIO
# ==========================================
class FacturaServicioBase(BusinessDecimalDTO):
    id_etapa: Optional[int] = None
    id_certificacion: Optional[int] = None
    alcance: Optional[str] = None
    codigo_factura: Optional[str] = None
    id_moneda: Optional[int] = None
    fecha: Optional[date] = None
    descripcion: Optional[str] = None
    importe: Decimal = Decimal("0.00")
    pagado: Decimal = Decimal("0.00")
    observaciones: Optional[str] = None
    cuenta_factura: Optional[str] = None
    id_usuario: Optional[int] = None
    estado: Optional[str] = None
    tipo: Optional[str] = "FACTURA"


class FacturaServicioCreate(FacturaServicioBase):
    tareas_seleccionadas: Optional[List[int]] = None
    tarea_modifiers: Optional[dict] = None
    ajuste_porciento: Optional[Decimal] = None
    ajuste_valor: Optional[Decimal] = None


class FacturaServicioRead(FacturaServicioBase):
    id_factura_servicio: int


class FacturaServicioUpdate(BusinessDecimalDTO):
    id_etapa: Optional[int] = None
    alcance: Optional[str] = None
    codigo_factura: Optional[str] = None
    id_moneda: Optional[int] = None
    fecha: Optional[date] = None
    descripcion: Optional[str] = None
    importe: Optional[Decimal] = None
    pagado: Optional[Decimal] = None
    observaciones: Optional[str] = None
    cuenta_factura: Optional[str] = None
    id_usuario: Optional[int] = None
    estado: Optional[str] = None
    tipo: Optional[str] = None
    tareas_seleccionadas: Optional[List[int]] = None
    tarea_modifiers: Optional[dict] = None
    ajuste_porciento: Optional[Decimal] = None
    ajuste_valor: Optional[Decimal] = None


# ==========================================
# ITEM FACTURA SERVICIO
# ==========================================
class ItemFacturaServicioBase(BusinessDecimalDTO):
    id_factura_servicio: int
    id_tarea_etapa: int
    codigo_extendido: Optional[str] = None
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = None
    cantidad: Decimal = Decimal("0.00")
    precio: Decimal = Decimal("0.00")
    ajuste_porciento: Decimal = Decimal("0.00")
    ajuste_valor: Decimal = Decimal("0.00")


class ItemFacturaServicioCreate(ItemFacturaServicioBase):
    pass


class ItemFacturaServicioRead(ItemFacturaServicioBase):
    id_item_factura_servicio: int
    id_factura_servicio: int


class FacturaServicioWithItems(FacturaServicioRead):
    items: List[ItemFacturaServicioRead] = []


# ==========================================
# OFERTA SERVICIO
# ==========================================
class OfertaBase(BusinessDecimalDTO):
    id_etapa: Optional[int] = None
    id_certificacion: Optional[int] = None
    alcance: Optional[str] = None
    codigo_oferta: Optional[str] = None
    id_moneda: Optional[int] = None
    fecha: Optional[date] = None
    descripcion: Optional[str] = None
    importe: Decimal = Decimal("0.00")
    observaciones: Optional[str] = None
    cuenta_factura: Optional[str] = None
    id_usuario: Optional[int] = None
    estado: Optional[str] = None


class OfertaCreate(OfertaBase):
    tareas_seleccionadas: Optional[List[int]] = None
    tarea_modifiers: Optional[dict] = None
    ajuste_porciento: Optional[Decimal] = None
    ajuste_valor: Optional[Decimal] = None


class OfertaRead(OfertaBase):
    id_oferta: int


class OfertaUpdate(BusinessDecimalDTO):
    id_etapa: Optional[int] = None
    alcance: Optional[str] = None
    codigo_oferta: Optional[str] = None
    id_moneda: Optional[int] = None
    fecha: Optional[date] = None
    descripcion: Optional[str] = None
    importe: Optional[Decimal] = None
    observaciones: Optional[str] = None
    cuenta_factura: Optional[str] = None
    id_usuario: Optional[int] = None
    estado: Optional[str] = None
    tareas_seleccionadas: Optional[List[int]] = None
    tarea_modifiers: Optional[dict] = None
    ajuste_porciento: Optional[Decimal] = None
    ajuste_valor: Optional[Decimal] = None


class ItemOfertaBase(BusinessDecimalDTO):
    id_oferta: int
    id_tarea_etapa: int
    codigo_extendido: Optional[str] = None
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = None
    cantidad: Decimal = Decimal("0.00")
    precio: Decimal = Decimal("0.00")
    ajuste_porciento: Decimal = Decimal("0.00")
    ajuste_valor: Decimal = Decimal("0.00")


class ItemOfertaCreate(ItemOfertaBase):
    pass


class ItemOfertaRead(ItemOfertaBase):
    id_item_oferta: int
    id_oferta: int


class OfertaWithItems(OfertaRead):
    items: List[ItemOfertaRead] = []


class ConfirmarOfertaRequest(BusinessDecimalDTO):
    tipo: Optional[str] = "FACTURA"


# ==========================================
# PAGO FACTURA SERVICIO
# ==========================================
class PagoFacturaServicioBase(BusinessDecimalDTO):
    monto: Decimal = Decimal("0.00")
    monto_disponible: Decimal = Decimal("0.00")
    id_moneda: Optional[int] = None
    fecha: Optional[date] = None
    doc_traza: Optional[str] = None


class PagoFacturaServicioCreate(PagoFacturaServicioBase):
    id_factura_servicio: int


class PagoFacturaServicioRead(PagoFacturaServicioBase):
    id_pago_factura_servicio: int
    id_factura_servicio: Optional[int] = None


# ==========================================
# PERSONA LIQUIDACION
# ==========================================
class PersonaLiquidacionBase(BusinessDecimalDTO):
    numero: Optional[str] = None
    id_etapa: Optional[int] = None
    id_persona: Optional[int] = None
    fecha_emision: date
    fecha_liquidacion: Optional[date] = None
    descripcion: Optional[str] = None
    id_moneda: Optional[int] = None
    tipo_pago: str = "TRANSFERENCIA"
    importe: Decimal = Decimal("0.00")
    porcentaje_agencia: Decimal = Decimal("10.00")
    importe_agencia: Decimal = Decimal("0.00")
    porciento_gestion: Decimal = Decimal("0.00")
    porciento_empresa: Decimal = Decimal("0.00")
    devengado: Decimal = Decimal("0.00")
    tributario: Decimal = Decimal("5.00")
    tributario_monto: Decimal = Decimal("0.00")
    comision_bancaria: Decimal = Decimal("0.00")
    neto_pagar: Decimal = Decimal("0.00")
    id_tipo_concepto: Optional[int] = None
    doc_pago_liquidacion: Optional[str] = None
    referencia_bancaria: Optional[str] = None
    factura: Optional[str] = None
    gasto_empresa: Decimal = Decimal("0.00")
    observacion: Optional[str] = None
    confirmado: bool = False
    id_pago: Optional[int] = None


class PersonaLiquidacionCreateInput(BusinessDecimalDTO):
    numero: Optional[str] = None
    id_etapa: int = Field(gt=0)
    id_persona: int = Field(gt=0)
    id_pago: Optional[int] = None
    importe: Optional[Decimal] = Field(default=None, ge=0)
    fecha_emision: date
    fecha_liquidacion: Optional[date] = None
    descripcion: Optional[str] = Field(default=None, max_length=500)
    id_moneda: Optional[int] = None
    tipo_pago: str = "TRANSFERENCIA"
    porcentaje_agencia: float = 10.0
    tributario: float = 5.0
    gasto_empresa: float = 0.0
    comision_bancaria: float = 0.0
    doc_pago_liquidacion: Optional[str] = Field(default=None, max_length=100)
    referencia_bancaria: Optional[str] = Field(default=None, max_length=150)
    factura: Optional[str] = Field(default=None, max_length=100)
    observacion: Optional[str] = Field(default=None, max_length=500)

    @field_validator("tipo_pago")
    @classmethod
    def validar_tipo_pago(cls, v: str) -> str:
        if v not in TIPOS_PAGO_VALIDOS:
            raise ValueError(f"tipo_pago debe ser uno de {TIPOS_PAGO_VALIDOS}")
        return v

    @field_validator("porcentaje_agencia")
    @classmethod
    def validar_porcentaje_agencia(cls, v: float) -> float:
        if v < 0 or v > 100:
            raise ValueError("porcentaje_agencia debe estar entre 0 y 100")
        return v

    @field_validator("tributario")
    @classmethod
    def validar_tributario(cls, v: float) -> float:
        if v < 0 or v > 100:
            raise ValueError("tributario debe estar entre 0 y 100")
        return v

    @field_validator("gasto_empresa", "comision_bancaria")
    @classmethod
    def validar_monto_no_negativo(cls, v: float) -> float:
        if v < 0:
            raise ValueError("El valor no puede ser negativo")
        return v


class PersonaLiquidacionCreate(PersonaLiquidacionBase):
    pass


class PersonaLiquidacionUpdateInput(BusinessDecimalDTO):
    numero: Optional[str] = None
    id_etapa: Optional[int] = None
    id_persona: Optional[int] = None
    id_pago: Optional[int] = None
    importe: Optional[float] = None
    fecha_emision: Optional[date] = None
    fecha_liquidacion: Optional[date] = None
    descripcion: Optional[str] = None
    id_moneda: Optional[int] = None
    tipo_pago: Optional[str] = None
    porcentaje_agencia: Optional[float] = None
    tributario: Optional[float] = None
    gasto_empresa: Optional[float] = None
    comision_bancaria: Optional[float] = None
    doc_pago_liquidacion: Optional[str] = None
    referencia_bancaria: Optional[str] = None
    factura: Optional[str] = None
    observacion: Optional[str] = None


class PersonaLiquidacionRead(PersonaLiquidacionBase):
    id_liquidacion: int


class PersonaLiquidacionUpdate(BusinessDecimalDTO):
    numero: Optional[str] = None
    id_etapa: Optional[int] = None
    id_persona: Optional[int] = None
    id_pago: Optional[int] = None
    fecha_emision: Optional[date] = None
    fecha_liquidacion: Optional[date] = None
    descripcion: Optional[str] = None
    id_moneda: Optional[int] = None
    tipo_pago: Optional[str] = None
    importe: Optional[Decimal] = None
    porcentaje_agencia: Optional[Decimal] = None
    importe_agencia: Optional[Decimal] = None
    porciento_gestion: Optional[Decimal] = None
    porciento_empresa: Optional[Decimal] = None
    devengado: Optional[Decimal] = None
    tributario: Optional[Decimal] = None
    tributario_monto: Optional[Decimal] = None
    comision_bancaria: Optional[Decimal] = None
    neto_pagar: Optional[Decimal] = None
    id_tipo_concepto: Optional[int] = None
    doc_pago_liquidacion: Optional[str] = None
    referencia_bancaria: Optional[str] = None
    factura: Optional[str] = None
    gasto_empresa: Optional[Decimal] = None
    observacion: Optional[str] = None


class PersonaLiquidacionConfirmar(BusinessDecimalDTO):
    devengado: Optional[float] = Field(default=None, ge=0)
    porcentaje_agencia: Optional[float] = Field(default=None, ge=0, le=100)
    tributario: Optional[float] = Field(default=None, ge=0, le=100)
    comision_bancaria: Optional[float] = Field(default=None, ge=0)
    gasto_empresa: Optional[float] = Field(default=None, ge=0)
    observaciones: Optional[str] = Field(default=None, max_length=500)
    doc_pago_liquidacion: Optional[str] = Field(default=None, max_length=100)
    referencia_bancaria: Optional[str] = Field(default=None, max_length=150)
    factura: Optional[str] = Field(default=None, max_length=100)


# ==========================================
# VALIDACION PAGO FACTURA PARA LIQUIDACION
# ==========================================
class PagoDetalleRead(BusinessDecimalDTO):
    id_pago_factura_servicio: int
    monto: Decimal
    monto_disponible: Decimal = Decimal("0.00")
    id_moneda: Optional[int] = None
    fecha: Optional[date] = None
    doc_traza: Optional[str] = None
    codigo_factura: Optional[str] = None


class FacturaPagoValidacion(BusinessDecimalDTO):
    id_factura_servicio: Optional[int] = None
    codigo_factura: Optional[str] = None
    importe: Decimal = Decimal("0.00")
    pagado: Decimal = Decimal("0.00")
    saldo: Decimal = Decimal("0.00")
    esta_pagada: bool = False
    pagos: List[PagoDetalleRead] = []


class PersonaLiquidacionValidacion(BusinessDecimalDTO):
    puede_liquidar: bool
    id_etapa: int
    id_persona: int
    factura: Optional[FacturaPagoValidacion] = None
    mensaje: Optional[str] = None


# ==========================================
# CERTIFICACIONES
# ==========================================
class CertificacionBase(BusinessDecimalDTO):
    nombre: str
    id_etapa: int
    constructor: Optional[str] = None
    inversionista: Optional[str] = None
    obra: Optional[str] = None
    objeto_obra: Optional[str] = None
    actividad: Optional[str] = None
    descripcion: Optional[str] = None
    observaciones: Optional[str] = None
    fecha: Optional[date] = None
    a_cobrar: Decimal = Decimal("0.00")
    impuesto_venta_onat: Decimal = Decimal("0.00")
    ajuste_porciento: Decimal = Decimal("0.00")
    ajuste_valor: Decimal = Decimal("0.00")
    facturado: bool = False


class CertificacionCreate(CertificacionBase):
    pass


class CertificacionRead(CertificacionBase):
    id_certificacion: int


class CertificacionUpdate(BusinessDecimalDTO):
    nombre: Optional[str] = None
    id_etapa: Optional[int] = None
    constructor: Optional[str] = None
    inversionista: Optional[str] = None
    obra: Optional[str] = None
    objeto_obra: Optional[str] = None
    actividad: Optional[str] = None
    descripcion: Optional[str] = None
    observaciones: Optional[str] = None
    fecha: Optional[date] = None
    precio_servicio: Optional[Decimal] = None
    gasto_gestion: Optional[int] = None
    a_cobrar: Optional[Decimal] = None
    ajuste_porciento: Optional[Decimal] = None
    ajuste_valor: Optional[Decimal] = None
