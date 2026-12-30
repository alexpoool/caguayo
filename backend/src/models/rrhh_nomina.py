"""Nómina como cabecera de un lote y detalle por empleado.

Rediseño (Fase 6 v2):

- `nomina` es la **cabecera** del lote: descripción, periodo (FK al catálogo
  `periodo_evaluaciones`), rango, moneda, tasa y el porcentaje de impuesto con
  el que se calculó. No guarda importes: el detalle vive en
  `nomina_empleados`.
- `nomina_empleados` relaciona la nómina con cada empleado seleccionado y
  congela sus importes (`salario_base`, `horas_extras`, `bonificaciones`,
  `devengado`, `impuesto`, `deducciones`, `neto_a_cobrar`).
- El estado del lote es `pre_nomina` mientras se edita y `nomina` una vez
  confirmado. Las deducciones y bonificaciones ya no se congelan en tablas
  puente: se suman por empleado dentro del periodo al calcular el lote.
- El pago también es **por empleado**: `nomina_empleados` guarda la fecha,
  el monto, el método (`tipos_pago`) y la referencia. Ya no existe la tabla
  `pagos`.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import Column, ForeignKey, CheckConstraint, Index, Integer, Numeric, UniqueConstraint, text
from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now()


class RrhhNomina(SQLModel, table=True):
    __tablename__ = "nomina"
    __table_args__ = (
        CheckConstraint("fin_periodo >= inicio_periodo", name="chk_nomina_fechas"),
        CheckConstraint("tasa >= 0", name="chk_nomina_tasa"),
        CheckConstraint(
            "porcentaje_impuesto >= 0 AND porcentaje_impuesto <= 100",
            name="chk_nomina_porcentaje",
        ),
        CheckConstraint(
            "estado IN ('pre_nomina','nomina','anulada')", name="chk_nomina_estado"
        ),
    )

    id: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    descripcion: str = Field(max_length=200)
    # Referencia al catálogo compartido de periodos. Nullable para los lotes
    # históricos creados antes de existir la FK.
    periodo_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey(
                "periodo_evaluaciones.id_periodo_evaluacion",
                ondelete="RESTRICT",
                name="fk_nomina_periodo",
            ),
            nullable=True,
        ),
    )
    inicio_periodo: date
    fin_periodo: date
    moneda_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("moneda.id_moneda", ondelete="RESTRICT", name="fk_nomina_moneda"),
            nullable=False,
        )
    )
    # Método de pago por defecto del lote; se propone al registrar los pagos.
    metodo_pago_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey(
                "tipos_pago.id_tipo_pago",
                ondelete="RESTRICT",
                name="fk_nomina_metodo_pago",
            ),
            nullable=True,
        ),
    )
    tasa: Decimal = Field(
        default=Decimal("1.00"), decimal_places=2, max_digits=12
    )
    porcentaje_impuesto: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=5
    )
    estado: str = Field(default="pre_nomina", max_length=20)
    created_at: datetime = Field(
        default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")}
    )
    updated_at: datetime = Field(
        default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")}
    )


class RrhhNominaEmpleado(SQLModel, table=True):
    """Detalle congelado de un empleado dentro de una nómina."""

    __tablename__ = "nomina_empleados"
    __table_args__ = (
        UniqueConstraint(
            "nomina_id", "empleados_id", name="uq_nomina_empleados"
        ),
        CheckConstraint("salario_base >= 0", name="chk_nomina_emp_salario_base"),
        CheckConstraint("horas_extras >= 0", name="chk_nomina_emp_horas_extras"),
        CheckConstraint("deducciones >= 0", name="chk_nomina_emp_deducciones"),
        CheckConstraint("bonificaciones >= 0", name="chk_nomina_emp_bonificaciones"),
        CheckConstraint("devengado >= 0", name="chk_nomina_emp_devengado"),
        CheckConstraint("impuesto >= 0", name="chk_nomina_emp_impuesto"),
        CheckConstraint("neto_a_cobrar >= 0", name="chk_nomina_emp_neto"),
        CheckConstraint(
            "monto IS NULL OR monto > 0", name="chk_nomina_emp_monto"
        ),
    )

    id_nomina_empleado: Optional[int] = Field(
        default=None, primary_key=True, sa_column_kwargs={"autoincrement": True}
    )
    empleados_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey(
                "empleados.id", ondelete="CASCADE", name="fk_nomina_emp_empleado"
            ),
            nullable=False,
        )
    )
    nomina_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("nomina.id", ondelete="CASCADE", name="fk_nomina_emp_nomina"),
            nullable=False,
        )
    )
    salario_base: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    horas_extras: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    deducciones: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    bonificaciones: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    bonificaciones_calculadas: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    deducciones_calculadas: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    pat_calculado: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    dias_trabajados: int = Field(default=0, ge=0)
    # Alias del neto: se guarda el mismo valor que `neto_a_cobrar` para
    # conservar las columnas pedidas por el usuario.
    salario_neto: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    devengado: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    impuesto: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    neto_a_cobrar: Decimal = Field(
        default=Decimal("0.00"), decimal_places=2, max_digits=12
    )
    # ── Pago del empleado (null mientras esté pendiente) ──────────────────
    fecha_pago: Optional[date] = None
    monto: Optional[Decimal] = Field(
        default=None, decimal_places=2, max_digits=12
    )
    metodo_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey(
                "tipos_pago.id_tipo_pago",
                ondelete="RESTRICT",
                name="fk_nomina_emp_metodo",
            ),
            nullable=True,
        ),
    )
    referencia: Optional[str] = Field(default=None, max_length=50)
    pat: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    bonificaciones_ajustadas: bool = Field(default=False)
    deducciones_ajustadas: bool = Field(default=False)
    pat_ajustado: bool = Field(default=False)
    created_at: datetime = Field(
        default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")}
    )
    updated_at: datetime = Field(
        default_factory=_now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")}
    )


class StockVacaciones(SQLModel, table=True):
    """Días de vacaciones acumulados por empleado y nómina confirmada."""

    __tablename__ = "stock_vacaciones"
    __table_args__ = (
        UniqueConstraint("id_empleado", "id_nomina", name="uq_stock_vacaciones_empleado_nomina"),
        CheckConstraint("dias_acumulados >= 0", name="chk_stock_vacaciones_dias_acumulados"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    id_empleado: int = Field(sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False))
    id_nomina: int = Field(sa_column=Column(Integer, ForeignKey("nomina.id", ondelete="RESTRICT"), nullable=False))
    dias_acumulados: Decimal = Field(default=Decimal("0.0000"), sa_type=Numeric(12, 4), ge=0)


class StockSalarios(SQLModel, table=True):
    """Salario acumulado asociado a los días de vacaciones de cada nómina."""

    __tablename__ = "stock_salarios"
    __table_args__ = (
        UniqueConstraint("id_empleado", "id_nomina", name="uq_stock_salarios_empleado_nomina"),
        CheckConstraint("salario_acumulado >= 0", name="chk_stock_salarios_acumulado"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    id_empleado: int = Field(sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False))
    id_nomina: int = Field(sa_column=Column(Integer, ForeignKey("nomina.id", ondelete="RESTRICT"), nullable=False))
    salario_acumulado: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)


class RrhhNominaVacaciones(SQLModel, table=True):
    """Cabecera independiente de una nómina de vacaciones."""

    __tablename__ = "nomina_vacaciones"
    __table_args__ = (
        CheckConstraint("tasa >= 0", name="chk_nomina_vacaciones_tasa"),
        CheckConstraint(
            "porcentaje_impuesto >= 0 AND porcentaje_impuesto <= 100",
            name="chk_nomina_vacaciones_porcentaje",
        ),
        CheckConstraint(
            "estado IN ('pre_nomina','nomina','anulada')",
            name="chk_nomina_vacaciones_estado",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    descripcion: str = Field(max_length=200)
    fecha: date = Field(default_factory=date.today)
    moneda_id: int = Field(sa_column=Column(
        Integer, ForeignKey("moneda.id_moneda", ondelete="RESTRICT"),
        nullable=False,
    ))
    metodo_pago_id: Optional[int] = Field(default=None, sa_column=Column(
        Integer, ForeignKey("tipos_pago.id_tipo_pago", ondelete="RESTRICT"),
        nullable=True,
    ))
    tasa: Decimal = Field(default=Decimal("1.00"), sa_type=Numeric(12, 2), ge=0)
    porcentaje_impuesto: Decimal = Field(
        default=Decimal("0.00"), sa_type=Numeric(5, 2), ge=0, le=100
    )
    estado: str = Field(default="pre_nomina", max_length=20)
    created_at: datetime = Field(
        default_factory=_now,
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
    )
    updated_at: datetime = Field(
        default_factory=_now,
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
    )


class RrhhNominaVacacionesEmpleado(SQLModel, table=True):
    """Detalle y consumo congelado de vacaciones por empleado."""

    __tablename__ = "nomina_vacaciones_empleados"
    __table_args__ = (
        UniqueConstraint(
            "id_nomina_vacaciones", "id_empleado",
            name="uq_nomina_vacaciones_empleado",
        ),
        CheckConstraint("dias_disponibles >= 0", name="chk_nom_vac_dias_disponibles"),
        CheckConstraint("salario_disponible >= 0", name="chk_nom_vac_salario_disponible"),
        CheckConstraint("dias_consumidos >= 0", name="chk_nom_vac_dias_consumidos"),
        CheckConstraint("dias_consumidos <= dias_disponibles", name="chk_nom_vac_dias_consumidos_disponibles"),
        CheckConstraint("salario_consumido >= 0", name="chk_nom_vac_salario_consumido"),
        CheckConstraint("salario_consumido <= salario_disponible", name="chk_nom_vac_salario_consumido_disponible"),
        CheckConstraint("bonificaciones >= 0", name="chk_nom_vac_bonificaciones"),
        CheckConstraint("deducciones >= 0", name="chk_nom_vac_deducciones"),
        CheckConstraint("pat >= 0", name="chk_nom_vac_pat"),
        CheckConstraint("devengado >= 0", name="chk_nom_vac_devengado"),
        CheckConstraint("impuesto >= 0", name="chk_nom_vac_impuesto"),
        CheckConstraint("neto_a_cobrar >= 0", name="chk_nom_vac_neto"),
        CheckConstraint("monto IS NULL OR monto > 0", name="chk_nom_vac_monto"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    id_nomina_vacaciones: int = Field(sa_column=Column(
        Integer, ForeignKey("nomina_vacaciones.id", ondelete="CASCADE"),
        nullable=False,
    ))
    id_empleado: int = Field(sa_column=Column(
        Integer, ForeignKey("empleados.id", ondelete="RESTRICT"),
        nullable=False,
    ))
    dias_disponibles: Decimal = Field(default=Decimal("0.0000"), sa_type=Numeric(12, 4), ge=0)
    salario_disponible: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    dias_consumidos: Decimal = Field(default=Decimal("0.0000"), sa_type=Numeric(12, 4), ge=0)
    salario_consumido: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    bonificaciones: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    deducciones: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    pat: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    devengado: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    impuesto: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    salario_neto: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    neto_a_cobrar: Decimal = Field(default=Decimal("0.00"), sa_type=Numeric(12, 2), ge=0)
    bonificaciones_ajustadas: bool = Field(default=False)
    deducciones_ajustadas: bool = Field(default=False)
    pat_ajustado: bool = Field(default=False)
    fecha_pago: Optional[date] = None
    monto: Optional[Decimal] = Field(default=None, sa_type=Numeric(12, 2), gt=0)
    metodo_id: Optional[int] = Field(default=None, sa_column=Column(
        Integer, ForeignKey("tipos_pago.id_tipo_pago", ondelete="RESTRICT"),
        nullable=True,
    ))
    referencia: Optional[str] = Field(default=None, max_length=50)
    created_at: datetime = Field(
        default_factory=_now,
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
    )
    updated_at: datetime = Field(
        default_factory=_now,
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
    )


class RrhhNominaVacacionesSolicitud(SQLModel, table=True):
    """Solicitud aprobada que justifica el consumo de vacaciones de un empleado."""

    __tablename__ = "nomina_vacaciones_solicitudes"
    __table_args__ = (
        UniqueConstraint(
            "id_nomina_vacaciones_empleado", "solicitud_id",
            name="uq_nom_vac_detalle_solicitud",
        ),
        CheckConstraint("dias_laborables > 0", name="chk_nom_vac_sol_dias"),
        CheckConstraint(
            "estado IN ('asignada','reservada','consumida','liberada')",
            name="chk_nom_vac_sol_estado",
        ),
        Index(
            "uq_nom_vac_solicitud_activa", "solicitud_id", unique=True,
            postgresql_where=text("estado <> 'liberada'"),
            sqlite_where=text("estado <> 'liberada'"),
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    id_nomina_vacaciones_empleado: int = Field(sa_column=Column(
        Integer,
        ForeignKey("nomina_vacaciones_empleados.id", ondelete="CASCADE"),
        nullable=False,
    ))
    solicitud_id: int = Field(sa_column=Column(
        Integer, ForeignKey("solicitudes.id", ondelete="RESTRICT"),
        nullable=False,
    ))
    dias_laborables: int = Field(ge=1)
    estado: str = Field(default="asignada", max_length=20)
    created_at: datetime = Field(
        default_factory=_now,
        sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")},
    )


class RrhhNominaVacacionesEmpleadoCondicionExtra(SQLModel, table=True):
    """Detalle de condiciones especiales P.A.T. de una nómina vacacional."""

    __tablename__ = "nomina_vacaciones_condiciones_extra"
    __table_args__ = (
        UniqueConstraint(
            "id_nomina_vacaciones", "id_empleado", "id_condicion_extra",
            name="uq_nom_vac_condicion_empleado",
        ),
        CheckConstraint("cantidad_horas >= 0", name="chk_nom_vac_cond_horas"),
        CheckConstraint("tarifa_hora_aplicada >= 0", name="chk_nom_vac_cond_tarifa"),
        CheckConstraint("pago >= 0", name="chk_nom_vac_cond_pago"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    id_nomina_vacaciones: int = Field(sa_column=Column(
        Integer, ForeignKey("nomina_vacaciones.id", ondelete="CASCADE"),
        nullable=False,
    ))
    id_empleado: int = Field(sa_column=Column(
        Integer, ForeignKey("empleados.id", ondelete="CASCADE"),
        nullable=False,
    ))
    id_condicion_extra: int = Field(sa_column=Column(
        Integer, ForeignKey("condiciones_extra.id", ondelete="RESTRICT"),
        nullable=False,
    ))
    cantidad_horas: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=10, ge=0)
    tarifa_hora_aplicada: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12, ge=0)
    pago: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12, ge=0)


class RrhhCondicionExtra(SQLModel, table=True):
    """Catálogo de condiciones especiales remuneradas por hora."""

    __tablename__ = "condiciones_extra"
    __table_args__ = (
        CheckConstraint("tarifa_x_hora >= 0", name="chk_condicion_extra_tarifa"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=120, unique=True, index=True)
    tarifa_x_hora: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    descripcion: Optional[str] = Field(default=None, max_length=500)
    activo: bool = Field(default=True)


class RrhhNominaEmpleadoCondicionExtra(SQLModel, table=True):
    """Horas y tarifa histórica de una condición extra aplicada a un lote."""

    __tablename__ = "empleados_condiciones_extra"
    __table_args__ = (
        UniqueConstraint("id_empleado", "id_condicion_extra", "id_nomina", name="uq_empleado_condicion_nomina"),
        CheckConstraint("cantidad_horas >= 0", name="chk_emp_condicion_horas"),
        CheckConstraint("tarifa_hora_aplicada >= 0", name="chk_emp_condicion_tarifa"),
        CheckConstraint("pago >= 0", name="chk_emp_condicion_pago"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    id_empleado: int = Field(sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="CASCADE"), nullable=False))
    id_condicion_extra: int = Field(sa_column=Column(Integer, ForeignKey("condiciones_extra.id", ondelete="RESTRICT"), nullable=False))
    id_nomina: int = Field(sa_column=Column(Integer, ForeignKey("nomina.id", ondelete="CASCADE"), nullable=False))
    cantidad_horas: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=10)
    tarifa_hora_aplicada: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
    pago: Decimal = Field(default=Decimal("0.00"), decimal_places=2, max_digits=12)
