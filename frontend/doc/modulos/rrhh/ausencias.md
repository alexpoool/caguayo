# Ausencias — Frontend

## Propósito
Ofrecer la gestión de ausencias reales de empleados y mantener sus catálogos en Configuración de RRHH.

## Rutas y navegación
- `/rrhh/ausencias`: registro y seguimiento de ausencias; aparece en el sidebar de RRHH junto a Asistencia.
- `/configuracion/rrhh/tipos-ausencia`: catálogo de tipos.
- `/configuracion/rrhh/ausencias`: catálogo de motivos y porcentaje predeterminado.

## Pantalla operativa
- Cabecera con título, descripción y acción «Nuevo».
- Búsqueda por empleado/código y filtro por estado.
- Tabla de escritorio y tarjetas en móvil.
- Alta/edición con empleado, motivo, fechas, porcentaje aplicado, justificación y observaciones.
- Al seleccionar un motivo se propone su porcentaje predeterminado; puede ajustarse para ese registro.
- Las ausencias pendientes pueden editarse, aprobarse o rechazarse. Las aprobadas pueden anularse.

## Catálogos
Los dos catálogos se muestran dentro de Administración → Configuración → RRHH, usando la pantalla genérica de catálogos de RRHH:
- Tipos de ausencia: nombre, descripción y estado.
- Motivos: nombre, tipo, descripción, porcentaje de descuento predeterminado y estado.

## Permisos y estados
La gestión operativa reutiliza `rrhh_asistencia`; los catálogos utilizan `rrhh_catalogos`. Estados operativos: pendiente, aprobada, rechazada y anulada.

## Integración con nómina
La pantalla registra el porcentaje del caso, pero esta entrega no muestra aún descuentos calculados dentro de Nómina. La aplicación por período requiere una integración posterior con el motor de nómina.

## Referencias al código
- Pantalla: `frontend/src/features/rrhh/ui/AusenciasPage.tsx`
- Catálogos: `frontend/src/features/rrhh/ui/CatalogosPage.tsx`
- Tipos: `frontend/src/types/rrhh.ts`
- Ruta y navegación: `frontend/src/App.tsx`, `frontend/src/config/rutas.ts`
