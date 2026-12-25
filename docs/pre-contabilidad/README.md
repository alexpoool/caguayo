# Preparación para el módulo de contabilidad

Esta carpeta contiene el plan de trabajo previo al desarrollo del módulo de contabilidad del ERP Caguayo.

## Facturación de servicios

- [Reglas funcionales de facturación](ARQUITECTURA_FACTURACION_SERVICIOS.md): decisiones aprobadas para ofertas, prefacturas, facturas, pagos, conversión completa, versionado, trazabilidad y acumulados.
- [Diseño técnico de facturación](DISENO_TECNICO_FACTURACION_SERVICIOS.md): arquitectura de datos, obligación financiera única, auditoría, transacciones, migración y pruebas.

## Documento principal de precontabilidad

- [Plan maestro de preparación](PLAN_MAESTRO_PRECONTABILIDAD.md): diagnóstico, áreas funcionales que deben fortalecerse, regulación cubana que debe verificarse, arquitectura, integraciones, pruebas, fases y criterios de preparación.
- [Diagnóstico inicial](DIAGNOSTICO_INICIAL.md): hallazgos preliminares del código, riesgos, estado de CI y pruebas pendientes.
- [Pruebas de la fase 1](PRUEBAS_DE_FASE_1.md): protocolo general de pruebas, evidencias requeridas y criterios de aceptación.
- [Pruebas dirigidas de pagos y esquema](PRUEBAS_DIRIGIDAS_PAGOS_Y_ESQUEMA.md): batería específica para reproducir los riesgos de integridad de pagos y comparar modelos con migraciones, con salvaguardas y plantilla de evidencias para OpenCode.
- [Guía de ejecución de fase 1 con OpenCode](GUIA_EJECUCION_OPENCode_FASE_1.md): instrucciones detalladas para que OpenCode realice las investigaciones seguras, documente evidencias y genere el informe.
- [Resultados de la fase 1](RESULTADOS_DE_LA_PRUEBA_FASE_1.md): registro de resultados, auditoría de cambios y evidencia parcial.
- [Acta de evaluación de cierre de fase 1](CIERRE_FASE_1.md): estado consolidado, condiciones de cierre y recomendación técnica.

## Estado de la Fase 1

La Fase 1 **sigue abierta**. El diagnóstico es parcial: hay avances aislados en pruebas, pagos, inventario y respaldo de una tabla sintética, pero la aplicación completa y la suite global siguen bloqueadas. No existe una estadística válida para cerrar la fase.

El commit `94a3b7fc` contiene cambios de código y pruebas (2 archivos de código y 7 de pruebas) pendientes de aceptación por el responsable. La auditoría documental de esos cambios no implica aprobación. La documentación se ha actualizado posteriormente en commits separados, incluido el protocolo de pruebas dirigidas; esos cambios documentales no modifican ni aprueban el código pendiente.

**No se debe iniciar todavía el desarrollo del módulo contable** hasta cumplir las condiciones de cierre y aceptar o rechazar los cambios pendientes.

## Clasificación de pendientes

- **Frontend:** no ejecutado por falta de corrida en la revisión; no es una exclusión de alcance.
- **Android:** bloqueado por ausencia de Java, Gradle y SDK en el entorno; limitación técnica, no exclusión de alcance.
- **CI remoto:** no ejecutado o bloqueado por falta de acceso y autorización a GitHub Actions.
- **RRHH:** excluido absolutamente.
- **Liquidaciones, personas y nómina:** liquidaciones y personas excluidas por alcance hasta demostrar independencia y obtener autorización; nómina excluida en todos los casos.

## Propósito

La contabilidad no debe construirse sobre operaciones que puedan alterarse sin trazabilidad, saldos que no puedan reconstruirse o módulos que no generen información económica fiable. Esta etapa prepara el ERP para que los hechos económicos se registren correctamente en sus módulos de origen y puedan integrarse posteriormente con el módulo contable.

## Regla de trabajo

El plan no significa que las tareas estén realizadas. Cada punto debe pasar por inspección del código y la base de datos, definición funcional cuando corresponda, implementación aprobada y pruebas con evidencia. No se debe iniciar el desarrollo del módulo contable hasta cumplir los criterios de salida establecidos en el plan.

## Alcance de la rama

La rama `pre-contabilidad` se utiliza para diagnosticar, documentar y preparar los módulos existentes. Los cambios funcionales se realizarán de forma incremental y mediante Pull Requests dirigidos a `dev`, conforme a las instrucciones del repositorio.

## Exclusión de RRHH

RRHH está completamente fuera del alcance de la preparación contable. No se investigan sus datos, código, procesos, pruebas ni resultados. La guía de OpenCode contiene las salvaguardas obligatorias para mantener esta exclusión.


## Validación del apartado 3.4 — estado de cuenta de servicios

- [Validación funcional y de pruebas del apartado 3.4](VALIDACION_APARTADO_3_4_ESTADO_CUENTA_SERVICIOS_20261225.md): registra 73 pruebas backend y 5 frontend aprobadas, typecheck limpio, alcance de la evidencia y requisitos que aún impiden el cierre funcional.

La validación del apartado 3.4 es independiente del cierre de la Fase 1 general. No modifica las conclusiones históricas de esa fase.
