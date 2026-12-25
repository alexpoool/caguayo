from typing import Optional, List
from datetime import date
from decimal import Decimal
from sqlmodel import Field, SQLModel, Relationship
from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, UniqueConstraint, text


class Servicio(SQLModel, table=True):
    __tablename__ = "servicios"

    id_servicio: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    codigo_servicio: Optional[str] = Field(default=None, max_length=50, unique=True)
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = Field(default=None, max_length=20)
    precio: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    id_moneda: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    observaciones: Optional[str] = None


class ProyectoServicio(SQLModel, table=True):
    __tablename__ = "proyectos_servicio"

    id_proyecto_servicio: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_cliente: Optional[int] = Field(default=None, foreign_key="clientes.id_cliente")
    id_contrato: Optional[int] = Field(default=None, foreign_key="contrato.id_contrato")
    id_suplemento: Optional[int] = Field(
        default=None, foreign_key="suplemento.id_suplemento"
    )
    codigo_solicitud: Optional[str] = Field(default=None, max_length=50)
    nombres_rep: Optional[str] = Field(default=None, max_length=100)
    apellido1_rep: Optional[str] = Field(default=None, max_length=100)
    apellido2_rep: Optional[str] = Field(default=None, max_length=100)
    ci_rep: Optional[str] = Field(default=None, max_length=20)
    telefono_rep: Optional[str] = Field(default=None, max_length=20)
    cargo: Optional[str] = Field(default=None, max_length=100)
    descripcion: Optional[str] = None
    fecha_solicitud: date = Field(default=date.today())
    fecha_entrega: Optional[date] = None
    estado: Optional[str] = Field(default=None, max_length=50)
    observaciones: Optional[str] = None
    material_asumido_x: bool = Field(default=False)
    id_usuario: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    aprobado: bool = Field(default=False)
    codigo_proyecto: Optional[str] = Field(default=None, max_length=50)

    #: La Fase O pone TODAS las proyectos_servicio en `EN PROCESO` para que aparezcan en
    #: la pantalla de proyectos, que filtra por ese estado. En 337 de ellas el
    #: legacy no decía si estaban aprobadas, así que el estado es provisional y
    #: esto lo dice. `aprobado` conserva el valor real del legacy.
    estado_por_revisar: bool = Field(default=False)
    motivo_revision: Optional[str] = None

    etapas: List["Etapa"] = Relationship(
        back_populates="proyecto",
        sa_relationship_kwargs={"lazy": "selectin", "passive_deletes": "all"},
    )


class Etapa(SQLModel, table=True):
    __tablename__ = "etapas"

    id_etapa: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_proyecto_servicio: int = Field(
        sa_column=Column(
            ForeignKey("proyectos_servicio.id_proyecto_servicio", ondelete="CASCADE"),
            nullable=False,
        )
    )
    numero_etapa: Optional[int] = None
    nombre_etapa: Optional[str] = Field(default=None, max_length=150)
    fecha_entrega: Optional[date] = None
    fecha_pago: Optional[date] = None
    descripcion: Optional[str] = None
    valor: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    id_moneda: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    pagada: bool = Field(default=False)
    trabajo_concluido: bool = Field(default=False)
    tipo_etapa: Optional[str] = Field(default="TAREAS", max_length=20)

    proyecto: "ProyectoServicio" = Relationship(back_populates="etapas")
    tareas: List["TareaEtapa"] = Relationship(
        back_populates="etapa",
        sa_relationship_kwargs={"lazy": "selectin", "passive_deletes": "all"},
    )
    personas: List["PersonaEtapa"] = Relationship(
        back_populates="etapa",
        sa_relationship_kwargs={"lazy": "selectin", "passive_deletes": "all"},
    )
    certificaciones: List["Certificacion"] = Relationship(
        back_populates="etapa",
        sa_relationship_kwargs={"lazy": "selectin", "passive_deletes": "all"},
    )
    facturas: List["FacturaServicio"] = Relationship(
        back_populates="etapa", sa_relationship_kwargs={"lazy": "selectin"}
    )
    ofertas: List["Oferta"] = Relationship(
        back_populates="etapa", sa_relationship_kwargs={"lazy": "selectin"}
    )


class TareaEtapa(SQLModel, table=True):
    __tablename__ = "tareas_etapa"

    id_tarea_etapa: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_etapa: int = Field(
        sa_column=Column(
            ForeignKey("etapas.id_etapa", ondelete="CASCADE"), nullable=False
        )
    )
    id_servicio: Optional[int] = Field(
        default=None, foreign_key="servicios.id_servicio"
    )
    codigo_extendido: Optional[str] = Field(default=None, max_length=100)
    codigo_tarea: Optional[str] = Field(default=None, max_length=100, index=True)
    concepto_modificado: Optional[str] = None
    unidad_medida: Optional[str] = Field(default=None, max_length=20)
    cantidad: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    precio_ajustado: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    id_moneda: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    observaciones_ajustadas: Optional[str] = None
    facturada: bool = Field(default=False)

    etapa: "Etapa" = Relationship(back_populates="tareas")


class PersonaEtapa(SQLModel, table=True):
    __tablename__ = "persona_etapa"

    id_etapa: int = Field(
        sa_column=Column(
            ForeignKey("etapas.id_etapa", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        )
    )
    id_persona: int = Field(
        sa_column=Column(
            ForeignKey("clientes.id_cliente"),
            nullable=False,
            primary_key=True,
        )
    )
    cobro: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    id_moneda: int = Field(
        sa_column=Column(
            ForeignKey("moneda.id_moneda"),
            nullable=False,
            primary_key=True,
        )
    )
    liquidada: bool = Field(default=False)
    por_cobrar: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)

    #: La migración del legacy no sabe en qué etapa va cada artista: `artista_
    #: contrato` dice el contrato y el cobro, no la etapa. La Fase O los concentra
    #: todos en la primera etapa del contrato y marca la fila para que se vea y se
    #: rectifique. Es el mismo patrón que `clientes.valido` + `clientes.razon`.
    asignada_por_migracion: bool = Field(default=False)
    motivo_asignacion: Optional[str] = None

    etapa: "Etapa" = Relationship(
        back_populates="personas", sa_relationship_kwargs={"passive_deletes": True}
    )


class FacturaServicio(SQLModel, table=True):
    __tablename__ = "factura_servicio"
    __table_args__ = (
        CheckConstraint(
            "plazo_pago_dias IS NULL OR plazo_pago_dias > 0",
            name="ck_factura_servicio_plazo_pago_positivo",
        ),
        UniqueConstraint("id_prefactura_origen", name="uq_factura_servicio_prefactura_origen"),
        Index("uq_factura_servicio_oferta_emitida", "id_oferta", unique=True, postgresql_where=text("id_oferta IS NOT NULL")),
    )

    id_factura_servicio: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_etapa: Optional[int] = Field(default=None, foreign_key="etapas.id_etapa")
    id_certificacion: Optional[int] = Field(
        default=None, foreign_key="certificacion.id_certificacion"
    )
    id_oferta: Optional[int] = Field(default=None, foreign_key="oferta.id_oferta")
    id_oferta_version: Optional[int] = Field(default=None, foreign_key="oferta_version.id_oferta_version")
    id_prefactura_origen: Optional[int] = Field(default=None, foreign_key="factura_servicio.id_factura_servicio")
    alcance: Optional[str] = Field(default=None, max_length=20)
    codigo_factura: Optional[str] = Field(default=None, max_length=50)
    id_moneda: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    fecha: Optional[date] = None
    fecha_vencimiento: Optional[date] = None
    # Copia inmutable del plazo del cliente al emitir el documento.
    plazo_pago_dias: Optional[int] = Field(default=None, ge=1)
    descripcion: Optional[str] = None
    # Columnas heredadas que siguen siendo NOT NULL en factura_servicio.
    # Se conservan para que la conversión documental replique la cabecera.
    cantidad: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    precio: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    importe: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    pagado: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    observaciones: Optional[str] = None
    cuenta_factura: Optional[str] = Field(default=None, max_length=50)
    id_usuario: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    estado: str = Field(default="APROBADA", max_length=20)
    tipo: str = Field(default="FACTURA", max_length=20)

    etapa: "Etapa" = Relationship(back_populates="facturas")
    certificacion: Optional["Certificacion"] = Relationship(back_populates="facturas")
    items: List["ItemFacturaServicio"] = Relationship(
        back_populates="factura", sa_relationship_kwargs={"lazy": "selectin"}
    )


class Oferta(SQLModel, table=True):
    __tablename__ = "oferta"

    id_oferta: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_etapa: Optional[int] = Field(default=None, foreign_key="etapas.id_etapa")
    id_certificacion: Optional[int] = Field(
        default=None, foreign_key="certificacion.id_certificacion"
    )
    alcance: Optional[str] = Field(default=None, max_length=20)
    codigo_oferta: Optional[str] = Field(default=None, max_length=50)
    id_moneda: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    fecha: Optional[date] = None
    descripcion: Optional[str] = None
    importe: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    observaciones: Optional[str] = None
    cuenta_factura: Optional[str] = Field(default=None, max_length=50)
    id_usuario: Optional[int] = Field(default=None, foreign_key="usuarios.id_usuario")
    estado: str = Field(default="PENDIENTE", max_length=20)

    etapa: "Etapa" = Relationship(back_populates="ofertas")
    certificacion: Optional["Certificacion"] = Relationship(back_populates="ofertas")
    items: List["ItemOferta"] = Relationship(
        back_populates="oferta", sa_relationship_kwargs={"lazy": "selectin"}
    )


class PersonaLiquidacion(SQLModel, table=True):
    __tablename__ = "persona_liquidacion"

    id_liquidacion: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    numero: Optional[str] = Field(default=None, max_length=50)
    id_etapa: Optional[int] = Field(default=None, foreign_key="etapas.id_etapa")
    id_persona: Optional[int] = Field(default=None, foreign_key="clientes.id_cliente")
    fecha_emision: date = Field(default=date.today())
    fecha_liquidacion: Optional[date] = None
    descripcion: Optional[str] = None
    id_moneda: Optional[int] = Field(default=None, foreign_key="moneda.id_moneda")
    tipo_pago: str = Field(default="TRANSFERENCIA", max_length=50)
    importe: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    porcentaje_agencia: Decimal = Field(default=Decimal("10.00"), decimal_places=2, max_digits=38)
    importe_agencia: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    porciento_gestion: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    caguayo_monto: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    porciento_empresa: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    devengado: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    tributario: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    tributario_monto: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    comision_bancaria: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    neto_pagar: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    id_tipo_concepto: Optional[int] = None
    doc_pago_liquidacion: Optional[str] = Field(default=None, max_length=100)
    referencia_bancaria: Optional[str] = Field(default=None, max_length=150)
    factura: Optional[str] = Field(default=None, max_length=100)
    gasto_empresa: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    observacion: Optional[str] = None
    confirmado: bool = Field(default=False)


class Certificacion(SQLModel, table=True):
    __tablename__ = "certificacion"
    __table_args__ = (
        Index("idx_certificacion_etapa", "id_etapa"),
    )

    id_certificacion: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    nombre: str = Field(max_length=255)
    id_etapa: int = Field(
        sa_column=Column(
            ForeignKey("etapas.id_etapa", ondelete="CASCADE"), nullable=False
        )
    )
    constructor: Optional[str] = None
    inversionista: Optional[str] = None
    obra: Optional[str] = None
    objeto_obra: Optional[str] = None
    actividad: Optional[str] = None
    descripcion: Optional[str] = None
    observaciones: Optional[str] = None
    fecha: Optional[date] = None
    a_cobrar: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    impuesto_venta_onat: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    ajuste_porciento: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    ajuste_valor: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    facturado: bool = Field(default=False)

    etapa: "Etapa" = Relationship(back_populates="certificaciones")
    facturas: List["FacturaServicio"] = Relationship(
        back_populates="certificacion",
        sa_relationship_kwargs={
            "foreign_keys": "[FacturaServicio.id_certificacion]",
            "lazy": "selectin",
        },
    )
    ofertas: List["Oferta"] = Relationship(
        back_populates="certificacion",
        sa_relationship_kwargs={
            "foreign_keys": "[Oferta.id_certificacion]",
            "lazy": "selectin",
        },
    )


class ItemFacturaServicio(SQLModel, table=True):
    __tablename__ = "items_factura_servicio"

    id_item_factura_servicio: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_factura_servicio: int = Field(
        sa_column=Column(
            ForeignKey("factura_servicio.id_factura_servicio", ondelete="CASCADE"),
            nullable=False,
        )
    )
    id_tarea_etapa: Optional[int] = Field(
        default=None,
        sa_column=Column(
            ForeignKey("tareas_etapa.id_tarea_etapa", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    id_tarea_etapa_origen: Optional[int] = Field(default=None)
    codigo_extendido: Optional[str] = Field(default=None, max_length=100)
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = Field(default=None, max_length=20)
    cantidad: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    precio: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    ajuste_porciento: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    ajuste_valor: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)

    factura: "FacturaServicio" = Relationship(
        back_populates="items",
        sa_relationship_kwargs={
            "foreign_keys": "[ItemFacturaServicio.id_factura_servicio]"
        },
    )


class ItemOferta(SQLModel, table=True):
    __tablename__ = "items_oferta"

    id_item_oferta: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    id_oferta: int = Field(
        sa_column=Column(
            ForeignKey("oferta.id_oferta", ondelete="CASCADE"), nullable=False
        )
    )
    id_tarea_etapa: Optional[int] = Field(
        default=None,
        sa_column=Column(
            ForeignKey("tareas_etapa.id_tarea_etapa", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    id_tarea_etapa_origen: Optional[int] = Field(default=None)
    codigo_extendido: Optional[str] = Field(default=None, max_length=100)
    concepto: Optional[str] = None
    unidad_medida: Optional[str] = Field(default=None, max_length=20)
    cantidad: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    precio: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    ajuste_porciento: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)
    ajuste_valor: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=38)

    oferta: "Oferta" = Relationship(
        back_populates="items",
        sa_relationship_kwargs={"foreign_keys": "[ItemOferta.id_oferta]"},
    )
