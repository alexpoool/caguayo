# Mensajería interna: módulo independiente del ERP

- Una conversación directa por par de usuarios en cada tenant. Las nuevas
  creaciones reutilizan el UUID más antiguo, incluso en orden inverso;
  locks de filas de usuarios serializan las creaciones por el servicio en
  PostgreSQL READ COMMITTED. Los duplicados históricos no se fusionan ni
  borran automáticamente: revisar sus mensajes y referencias antes de decidir.
- Quitar de mi bandeja (DELETE /mensajeria/conversations/{id}): marca
  oculta solo para el participante autenticado. No elimina mensajes,
  participantes, eventos ni permisos de lectura. Reabrir el contacto
  restaura el mismo historial; un mensaje nuevo restaura la visibilidad
  para ambos. No es borrado definitivo ni revocación de acceso.
- La bandeja humana consulta únicamente person_to_person; el canal
  persona-agente sigue disponible para la implementación del asistente
  independiente. El refresco automático y el reintento ante error permanecen.
- No se ejecutó ninguna migración. La nueva revisión depende de la cabeza
  upstream merge_all_heads_20261130. No aplicar upgrade head en bases reales
  hasta resolver el renombre de proyectos upstream y verificar una copia.
- Pendientes: prueba concurrente en PostgreSQL real, pruebas aisladas y
  pruebas de frontend; paginación de conversaciones, historial y notificaciones.

La mensajería humana no es un entregable de investigación. Su historial
puede ser una fuente opcional, únicamente con autorización y evidencia.
