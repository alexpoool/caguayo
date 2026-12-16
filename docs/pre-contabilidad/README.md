# Preparación para el módulo de contabilidad

Esta carpeta contiene el plan de trabajo previo al desarrollo del módulo de contabilidad del ERP Caguayo.

## Documento principal

- [Plan maestro de preparación](PLAN_MAESTRO_PRECONTABILIDAD.md): diagnóstico, áreas funcionales que deben fortalecerse, regulación cubana que debe verificarse, arquitectura, integraciones, pruebas, fases y criterios de preparación.
- [Diagnóstico inicial](DIAGNOSTICO_INICIAL.md): hallazgos preliminares del código, riesgos, estado de CI y pruebas pendientes.
- [Pruebas de la fase 1](PRUEBAS_DE_FASE_1.md): protocolo general de pruebas, evidencias requeridas y criterios de aceptación.
- [Guía de ejecución de fase 1 con OpenCode](GUIA_EJECUCION_OPENCode_FASE_1.md): instrucciones detalladas para que OpenCode realice las investigaciones seguras, documente evidencias y genere el informe.
- [Resultados de la fase 1](RESULTADOS_DE_LA_PRUEBA_FASE_1.md): registro de resultados obtenidos hasta la fecha.

## Propósito

La contabilidad no debe construirse sobre operaciones que puedan alterarse sin trazabilidad, saldos que no puedan reconstruirse o módulos que no generen información económica fiable. Esta etapa prepara el ERP para que los hechos económicos se registren correctamente en sus módulos de origen y puedan integrarse posteriormente con el módulo contable.

## Regla de trabajo

El plan no significa que las tareas estén realizadas. Cada punto debe pasar por inspección del código y la base de datos, definición funcional cuando corresponda, implementación aprobada y pruebas con evidencia. No se debe iniciar el desarrollo del módulo contable hasta cumplir los criterios de salida establecidos en el plan.

## Alcance de la rama

La rama `pre-contabilidad` se utiliza para diagnosticar, documentar y preparar los módulos existentes. Los cambios funcionales se realizarán de forma incremental y mediante Pull Requests dirigidos a `dev`, conforme a las instrucciones del repositorio.

## Exclusión de RRHH

RRHH está completamente fuera del alcance de la preparación contable. No se investigan sus datos, código, procesos, pruebas ni resultados. La guía de OpenCode contiene las salvaguardas obligatorias para mantener esta exclusión.
