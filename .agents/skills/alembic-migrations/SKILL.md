# Skill: Migraciones Alembic

## Objetivo
Diseñar y revisar migraciones seguras y compatibles con el historial del proyecto.

## Procedimiento
1. Inspecciona configuración, versiones y estado actual de Alembic.
2. Lista todas las revisiones y verifica `revision`, `down_revision`, `depends_on` y múltiples heads.
3. Comprueba si el cambio de modelo requiere migración y si existe una revisión equivalente.
4. Diseña operaciones compatibles con los datos existentes.
5. Considera valores por defecto, nulos, restricciones, índices y tamaño de tablas.
6. Verifica upgrade y downgrade cuando sea viable.
7. Comprueba el estado final de heads y documenta cualquier limitación.

## Seguridad
No borres ni reescribas migraciones compartidas. No ejecutes migraciones sobre producción. No supongas que generar una revisión equivale a validar su ejecución.
