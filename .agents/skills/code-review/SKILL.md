# Skill: Revisión de código

## Objetivo
Revisar un cambio antes de integrarlo y detectar errores funcionales, regresiones y riesgos.

## Procedimiento
1. Lee la descripción del PR y determina el comportamiento esperado.
2. Inspecciona el diff completo y el contexto de los archivos modificados.
3. Comprueba compatibilidad con consumidores, permisos y reglas de negocio.
4. Revisa errores, casos límite, concurrencia, rendimiento y seguridad.
5. Comprueba pruebas existentes y cobertura de los escenarios modificados.
6. Ejecuta validaciones disponibles.
7. Reporta primero los hallazgos, ordenados por severidad, con archivo y ubicación.

## Resultado esperado
- Resumen del cambio.
- Hallazgos con severidad, evidencia e impacto.
- Pruebas ejecutadas y resultado.
- Riesgos o verificaciones pendientes.

No inventes defectos ni declares aprobada una revisión si quedan bloqueos importantes.
