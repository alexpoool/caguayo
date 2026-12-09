"""DTOs del submódulo RRHH — Solicitudes de vacaciones y permisos (Fase 7).

Ciclo de vida (decidido):

    pendiente ──aprobar──▶ aprobada   (estado final)
       ├─────rechazar────▶ rechazada  (estado final)
       └─────cancelar────▶ cancelada  (estado final)

La identidad del actor se obtiene del usuario autenticado y se vincula
con el empleado mediante el carnet de identidad. El `empleado_id` del payload
se conserva por compatibilidad, pero no determina quién ejecutó la acción.
Los usuarios con funcionalidad RRHH pueden actuar sobre solicitudes de otros
empleados; si no están vinculados a un empleado, la decisión queda registrada
como RRHH y no se atribuye a un empleado indicado por el cliente.
"""

from datetime import date, datetime
from typing import Optional

from pydantic import field_validator
from sqlmodel import SQLModel

from src.domain.rrhh_solicitud_calc import ESTADOS_SOLICITUD, TIPOS_SOLICITUD


class RrhhSolicitudCreate(SQLModel):
    """Alta de una solicitud de vacaciones o permiso."""

    empleado_id: int
    tipo: str
    fecha_inicio: date
    fecha_fin: date
    motivo: Optional[str] = None

    @field_validator("tipo")
    @classmethod
    def _tipo_valido(cls, v: str) -> str:
        if v not in TIPOS_SOLICITUD:
            raise ValueError(f"Tipo inválido. Debe ser uno de: {', '.join(TIPOS_SOLICITUD)}")
        return v

    @field_validator("fecha_fin")
    @classmethod
    def _fin_posterior(cls, v, info):
        inicio = info.data.get("fecha_inicio")
        if inicio is not None and v < inicio:
            raise ValueError("La fecha de fin debe ser posterior o igual a la de inicio")
        return v


class RrhhSolicitudAccion(SQLModel):
    """Payload de aprobar, rechazar o cancelar.

    `empleado_id` se mantiene por compatibilidad con el cliente antiguo.
    El backend deriva al actor de la sesión autenticada y valida que el valor
    enviado, cuando existe un empleado vinculado, coincida con esa identidad.
    """

    empleado_id: int
    observaciones: Optional[str] = None


class RrhhSolicitudBase(SQLModel):
    empleado_id: int
    tipo: str
    fecha_inicio: date
    fecha_fin: date
    motivo: Optional[str] = None
    estado: str
    aprobado_por: Optional[int] = None
    fecha_aprobacion: Optional[datetime] = None
    observaciones: Optional[str] = None


class RrhhSolicitudRead(RrhhSolicitudBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class RrhhSolicitudListado(RrhhSolicitudRead):
    """Solicitud con el solicitante, el decisor y los días resueltos."""

    empleado_codigo: Optional[str] = None
    empleado_nombre: Optional[str] = None
    departamento_nombre: Optional[str] = None
    aprobador_nombre: Optional[str] = None
    supervisor_id: Optional[int] = None
    supervisor_nombre: Optional[str] = None
    # Días naturales que cubre (calculado, no persistido).
    dias: int = 0


class RrhhSolicitudCalendario(SQLModel):
    """Fila del calendario de equipo (ausencias por rango)."""

    id: int
    empleado_id: int
    empleado_nombre: Optional[str] = None
    departamento_nombre: Optional[str] = None
    tipo: str
    estado: str
    fecha_inicio: date
    fecha_fin: date
    dias: int = 0
    motivo: Optional[str] = None


class RrhhSolicitudResumenEstado(SQLModel):
    """Conteo de solicitudes por estado (para los filtros de la pantalla)."""

    estado: str
    cantidad: int = 0


__all__ = [
    "RrhhSolicitudCreate",
    "RrhhSolicitudAccion",
    "RrhhSolicitudBase",
    "RrhhSolicitudRead",
    "RrhhSolicitudListado",
    "RrhhSolicitudCalendario",
    "RrhhSolicitudResumenEstado",
    "ESTADOS_SOLICITUD",
    "TIPOS_SOLICITUD",
]
