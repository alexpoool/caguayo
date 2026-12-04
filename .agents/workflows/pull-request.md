# Flujo obligatorio de Pull Request

Este procedimiento es obligatorio para agentes y desarrolladores que contribuyan al repositorio.

## 1. Preparar la rama

1. Consultar el estado de Git y no sobrescribir cambios ajenos.
2. Actualizar referencias remotas y comprobar la rama base vigente.
3. Crear una rama descriptiva desde `dev` para cada tarea acotada.
4. No desarrollar directamente en `dev` ni en `master`.

## 2. Implementar y documentar

1. Leer `AGENTS.md` y la guía del área afectada.
2. Inspeccionar implementación, dependencias, consumidores y pruebas.
3. Implementar el cambio y añadir/actualizar pruebas.
4. Mantener la documentación espejo:
   - Backend: `backend/doc/`.
   - Frontend: `frontend/doc/`.
   - Si el cambio afecta ambas áreas, actualizar ambas documentaciones.
5. Revisar el diff y excluir secretos, archivos temporales y cambios ajenos.

## 3. Validar

1. Ejecutar las pruebas, lint, typecheck o build pertinentes.
2. Revisar migraciones, contratos API, permisos y riesgos cuando correspondan.
3. No afirmar que una verificación pasó si no se ejecutó.
4. Registrar en la descripción del PR los comandos ejecutados y sus resultados.

## 4. Abrir y mantener el PR

1. Abrir el PR con destino **`dev`**.
2. El título debe expresar el tipo y objetivo del cambio.
3. La descripción debe incluir problema, solución, áreas afectadas, documentación, pruebas, migraciones y riesgos.
4. Solicitar revisión y responder a todos los comentarios.
5. Mantener la rama actualizada con `dev` cuando sea necesario; resolver conflictos sin descartar cambios de terceros y repetir validaciones.
6. No cambiar el destino a `master` como atajo.

## 5. Aprobación e integración

- Los agentes pueden preparar ramas, commits, documentación y PR.
- **Los agentes no deben aprobar su propio PR ni fusionarlo por iniciativa propia.**
- Esperar la aprobación de la persona autorizada, las conversaciones resueltas y los checks exigidos por GitHub.
- No eludir protecciones de rama ni hacer push directo a ramas protegidas.
- Solo integrar cuando exista autorización explícita del responsable y se cumplan las reglas del repositorio.
- `master` se reserva para promociones estables desde `dev`, mediante el PR correspondiente.

## 6. Informe final

Comunicar el enlace del PR, rama origen y destino, resumen, pruebas ejecutadas, estado de checks y cualquier limitación. Aclarar expresamente si el PR está abierto, aprobado o fusionado.
