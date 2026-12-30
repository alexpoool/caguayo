# Ausencias de RRHH — Backend

## Propósito y alcance
Gestionar los catálogos de tipos y motivos de ausencia, registrar períodos de ausencia por empleado y controlar su aprobación. La ausencia real es independiente de una nómina, ya que puede abarcar más de un período de pago.

## Reglas de negocio
- Cada motivo pertenece a un tipo de ausencia.
- El motivo conserva un porcentaje de descuento predeterminado entre 0 y 100.
- Al registrar una ausencia, el porcentaje predeterminado se copia al registro. El usuario puede ajustar el porcentaje del caso sin alterar el catálogo.
- La fecha final no puede ser anterior a la inicial.
- No se permiten períodos solapados para un mismo empleado, excepto si el registro previo fue rechazado o anulado.
- Solo las ausencias pendientes pueden editarse, aprobarse o rechazarse.
- Una ausencia aprobada puede anularse; el historial no se elimina.
- Los catálogos se desactivan si tienen registros dependientes.

## API y permisos
- `GET/POST /rrhh/catalogos/tipos-ausencia`
- `GET/PUT/DELETE /rrhh/catalogos/tipos-ausencia/{id}`
- `GET/POST /rrhh/catalogos/ausencias`
- `GET/PUT/DELETE /rrhh/catalogos/ausencias/{id}`
- `GET/POST /rrhh/ausencias`
- `PUT /rrhh/ausencias/{id}`
- `POST /rrhh/ausencias/{id}/aprobar`
- `POST /rrhh/ausencias/{id}/rechazar`
- `POST /rrhh/ausencias/{id}/anular`

Los catálogos usan la funcionalidad `rrhh_catalogos`. La gestión operativa reutiliza el permiso existente `rrhh_asistencia`.

## Persistencia
La revisión Alembic `rrhh_ausencias` crea:
- `rrhh_tipo_ausencia`: clasificación general.
- `rrhh_ausencias`: motivos y porcentaje predeterminado.
- `rrhh_ausencia_empleados`: registro histórico por empleado, fechas, porcentaje copiado y estado.
- `rrhh_ausencia_nomina_empleado`: estructura puente para conservar días/horas afectados, porcentaje e importe por nómina.

## Integración con nómina
La tabla puente queda creada para el desglose por período, pero esta entrega todavía no automatiza el cálculo ni la aplicación del descuento al confirmar una nómina. Ese enlace requiere integrar el cálculo con las reglas existentes de asistencia fija y libre y debe abordarse como un cambio específico de nómina.

## Referencias al código
- Modelos: `backend/src/models/rrhh_ausencias.py`
- DTOs: `backend/src/dto/rrhh_ausencias_dto.py`
- Rutas: `backend/src/routes/rrhh_ausencias.py`
- Migración: `backend/alembic/versions/rrhh_ausencias.py`
