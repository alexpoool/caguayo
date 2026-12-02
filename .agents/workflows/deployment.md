# Flujo de promoción y despliegue

- Mantener el desarrollo y la integración continua en `dev`.
- Promover cambios a `master` mediante un PR revisado desde `dev` cuando exista una versión estable.
- Verificar CI, migraciones, configuración, dependencias y notas de versión antes de la promoción.
- Preparar respaldo y procedimiento de recuperación cuando el despliegue afecte datos o servicios.
- No desplegar ni ejecutar migraciones productivas sin autorización y procedimiento aprobado.
- Registrar versión, commit desplegado, cambios relevantes y resultado de la validación posterior.
