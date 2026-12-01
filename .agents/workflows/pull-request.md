# Flujo de Pull Request

1. Actualizar la rama local respecto a la rama base vigente.
2. Crear una rama descriptiva para una tarea acotada.
3. Implementar el cambio y añadir o actualizar pruebas.
4. Revisar el diff, eliminar archivos temporales y comprobar que no hay secretos.
5. Ejecutar las validaciones pertinentes y documentar sus resultados.
6. Abrir el PR hacia `dev` para funcionalidades y correcciones.
7. Solicitar revisión y resolver todas las conversaciones.
8. Actualizar la rama con la base cuando sea necesario y repetir las comprobaciones.
9. Integrar únicamente cuando las protecciones y revisiones requeridas estén satisfechas.

`master` se reserva para promociones estables desde `dev`.
