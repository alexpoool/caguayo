# Fase 3 — Evaluación de competencias, brechas y PDI

## Flujo

1. El empleado tiene un puesto con perfil de competencias vigente.
2. El responsable registra valoraciones y evidencias por competencia.
3. El análisis compara el nivel demostrado con el nivel requerido en el perfil.
4. El sistema resume competencias cubiertas, brechas, pendientes y escalas no
   comparables.
5. RR.HH. puede generar un PDI en borrador desde las brechas detectadas.
6. Se crea una acción de desarrollo por competencia pendiente y se sugiere un
   curso relacionado cuando existe una relación curso–competencia.
7. El responsable revisa y activa el PDI; el avance se gestiona en Capacitación.
8. Una nueva evaluación actualiza el historial, no modifica el pasado.

## Criterios de comparación

La comparación se basa en el orden de los niveles de una misma escala, de modo
que también sirve para escalas cualitativas. Una valoración inexistente o no
vigente se identifica como pendiente. Una escala incompatible se marca como no
comparable, nunca como brecha numérica.

La cobertura porcentual considera solo requisitos comparables. El resultado
incluye también los conteos de pendientes y no comparables para evitar que el
porcentaje oculte falta de información.

## Generación del PDI

El sistema crea un PDI en estado BORRADOR, vinculado a la versión de perfil
vigente, y una acción por cada competencia por debajo del nivel requerido o sin
valoración vigente. Puede asociar el primer curso activo relacionado con esa
competencia. No matricula al empleado, no aprueba presupuesto y no eleva su
competencia al completar un curso. La competencia solo cambia mediante una
valoración posterior con evidencia y responsable.

No se añaden tablas en esta fase; se reutilizan los modelos existentes de PDI,
acciones, perfiles, valoraciones y cursos.


## Corrección de integridad de acciones

La generación construye primero los datos de las acciones, crea y persiste el
plan borrador, y luego instancia cada acción con su `plan_id` obligatorio.
Esto evita crear objetos de acción incompletos antes de conocer el identificador
del plan. La selección de la valoración vigente prioriza la fecha de valoración
y, en empate o ausencia de fecha, la última actualización/creación.

La generación no dispara un análisis automático en segundo plano: se invoca
únicamente desde la acción explícita del usuario y vuelve a validar los datos
actuales antes de crear el borrador.


## Preparación del PDI desde brechas

- RR.HH. selecciona explícitamente las competencias con brecha o sin valoración.
- Antes de guardar, define objetivo general, fechas del plan y una o más
  actividades por competencia; cada actividad puede tener fecha objetivo.
- El backend valida que las competencias pertenezcan al perfil vigente y que
  sigan teniendo una brecha o falta de valoración.
- El plan se crea en BORRADOR y las actividades quedan vinculadas a su competencia.
- No se modifica ninguna valoración ni se incluyen competencias cubiertas.
