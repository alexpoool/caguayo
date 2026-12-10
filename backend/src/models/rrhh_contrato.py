"""Contrato laboral histórico del módulo RRHH."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, Integer, Numeric, String, Text, Time, text
from sqlmodel import Field, SQLModel


class RrhhContrato(SQLModel, table=True):
    __tablename__ = "rrhh_contratos"
    __table_args__ = (
        CheckConstraint("salario IS NULL OR salario >= 0", name="chk_rrhh_contratos_salario"),
        CheckConstraint("fecha_fin IS NULL OR fecha_fin >= fecha_inicio", name="chk_rrhh_contratos_fechas"),
        CheckConstraint("estado IN ('activo','suspendido','finalizado','cancelado')", name="chk_rrhh_contratos_estado"),
        CheckConstraint("tipo_asistencia IN ('LIBRE','NO_LIBRE')", name="chk_rrhh_contratos_asistencia"),
        CheckConstraint("horas_a_trabajar IS NULL OR horas_a_trabajar > 0", name="chk_rrhh_contratos_horas"),
        CheckConstraint("dias_a_trabajar IS NULL OR dias_a_trabajar > 0", name="chk_rrhh_contratos_dias"),
        CheckConstraint("horario_inicio IS NULL OR horario_final IS NULL OR horario_inicio <> horario_final", name="chk_rrhh_contratos_horario"),
        Index("ix_rrhh_contratos_fecha_inicio", "fecha_inicio"),
        Index("ix_rrhh_contratos_estado", "estado"),
        Index("uq_rrhh_contratos_unico_vigente", "empleado_id", unique=True,
              postgresql_where=text("estado IN ('activo','suspendido')"),
              sqlite_where=text("estado IN ('activo','suspendido')")),
    )
    id_contrato: Optional[int] = Field(default=None, primary_key=True)
    empleado_id: int = Field(sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="RESTRICT"), nullable=False, index=True))
    tipo_contrato_id: Optional[int] = Field(default=None, sa_column=Column(Integer, ForeignKey("tipos_contrato.id_tipo_contrato", ondelete="SET NULL")))
    puesto_id: Optional[int] = Field(default=None, sa_column=Column(Integer, ForeignKey("puestos.id_puesto", ondelete="SET NULL")))
    puesto_descripcion: Optional[str] = None
    departamento_id: Optional[int] = Field(default=None, sa_column=Column(Integer, ForeignKey("departamentos.id_departamento", ondelete="SET NULL")))
    supervisor: Optional[int] = Field(default=None, sa_column=Column(Integer, ForeignKey("empleados.id", ondelete="SET NULL")))
    fecha_inicio: date
    fecha_fin: Optional[date] = None
    salario: Optional[Decimal] = Field(default=None, sa_type=Numeric(12, 2), ge=0)
    estado: str = Field(default="activo", sa_column=Column(String(20), nullable=False, server_default=text("'activo'")))
    tipo_asistencia: str = Field(default="NO_LIBRE", sa_column=Column(String(20), nullable=False, server_default=text("'NO_LIBRE'")) )
    horas_a_trabajar: Optional[Decimal] = Field(default=None, sa_type=Numeric(10, 2))
    dias_a_trabajar: Optional[Decimal] = Field(default=None, sa_type=Numeric(10, 2))
    horario_inicio: Optional[time] = Field(default=None, sa_type=Time)
    horario_final: Optional[time] = Field(default=None, sa_type=Time)
    observaciones: Optional[str] = Field(default=None, sa_type=Text)
    created_at: datetime = Field(default_factory=datetime.now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})
    updated_at: datetime = Field(default_factory=datetime.now, sa_column_kwargs={"server_default": text("CURRENT_TIMESTAMP")})
