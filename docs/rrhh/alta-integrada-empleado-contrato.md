# RRHH: alta integrada de empleado y contrato

## Decisión funcional
- Los botones Nuevo de Empleados y Contratos abren el mismo formulario
  compartido, con secciones de datos personales y datos del primer contrato.
- El alta inicial crea empleado y contrato en una sola operación lógica.
- El backend recibe un payload compuesto empleado + contrato.
- Dentro de una única transacción: inserta empleado, obtiene su id y crea
  contrato con ese empleado_id.
- Si falla cualquiera de las inserciones, ejecuta rollback; nunca deja un
  empleado creado sin su contrato inicial por un alta parcial.
- No hacer dos llamadas independientes desde el navegador para el alta.
- Desde Contratos, si la persona es nueva, se registran ambas entidades;
  si ya existe, se selecciona el empleado y se crea un contrato adicional.
- Ambas listas se refrescan después de una respuesta exitosa.

## Edición y renovación
- Datos personales se editan desde Empleado.
- Condiciones laborales se editan desde el Contrato correspondiente.
- Editar el expediente no modifica ni sobrescribe contratos.
- Renovar crea un contrato nuevo para el empleado existente.
- Nunca modificar contratos pasados para representar una renovación.

## Criterios de aceptación
- Mismo componente/modal y misma validación para ambos botones Nuevo.
- Validación de campos personales y contractuales antes de enviar.
- Persistencia atómica de empleado + primer contrato.
- Pruebas: éxito, fallo al crear contrato con rollback, empleado existente,
  renovación y refresco de ambas listas.
