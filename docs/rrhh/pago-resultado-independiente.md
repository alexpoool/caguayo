# RRHH — Pago por Resultado independiente

## Objetivo
Gestionar los pagos por resultado como una funcionalidad autónoma de RR. HH.,
sin dependencia funcional ni referencial con Nómina.

## Reglas funcionales
- La entrada está en RRHH > Pago por resultado.
- El acceso exige únicamente la funcionalidad `rrhh_pagos`.
- El alta parte de un período de evaluación activo.
- El usuario revisa y selecciona los empleados evaluados.
- El período solo admite un lote; la restricción UNIQUE de BD conserva esta regla.
- Se mantienen los cálculos, impuestos, redondeos, PDF e historial existentes.
- Nómina conserva exclusivamente los pagos salariales de sus empleados.
- Anular o eliminar una nómina no afecta los lotes de pago por resultado.

## API
- `GET /api/v1/rrhh/pagos-resultado/preview?periodo_evaluacion_id=...`
- `GET /api/v1/rrhh/pagos-resultado`
- `POST /api/v1/rrhh/pagos-resultado`
- `GET /api/v1/rrhh/pagos-resultado/{id}`
- `GET /api/v1/rrhh/pagos-resultado/{id}/documento`
- `DELETE /api/v1/rrhh/pagos-resultado/{id}`

El payload de alta no recibe `nomina_id`. La respuesta tampoco expone una
relación con Nómina.

## Datos y migración
La migración elimina la FK y la restricción UNIQUE que vinculaban
`pago_x_resultado.nomina_id` con `nomina.id`. La columna se conserva como
dato legado, sin FK, para no perder la trazabilidad de los lotes existentes.
El modelo la mapea como campo técnico oculto para mantener el esquema alineado;
ninguna consulta funcional ni DTO/API la expone o utiliza.

## Criterios de aceptación
- Crear un pago con período y evaluaciones sin crear ni seleccionar nómina.
- Impedir un segundo lote para el mismo período.
- Mantener PDF, detalle, cálculos y recálculo por puntuación.
- Anular una nómina no bloquea ni elimina el pago por resultado.
- Usuarios con `rrhh_pagos` y sin `rrhh_nomina` pueden acceder a la funcionalidad.
