# Propuesta inicial de funcionalidades del módulo de contabilidad

**Estado:** borrador para análisis y definición de lógica de negocio  
**Rama de trabajo:** `feat/modulo-contabilidad`  
**Alcance de este documento:** identificar las funcionalidades que podría ofrecer el módulo. No constituye todavía una especificación funcional definitiva ni autoriza su implementación.

---

## 1. Objetivo del módulo

Incorporar a Caguayo un módulo de contabilidad general que permita registrar, organizar, consultar y controlar las operaciones económicas de la empresa, manteniendo la trazabilidad entre las operaciones de los demás módulos y sus efectos contables.

### Recomendación principal

Adoptar como fundamento la **contabilidad por partida doble**: cada asiento debe reflejar cargos y abonos, y el total del Debe debe coincidir con el total del Haber.

El módulo no debería limitarse a registrar ingresos y gastos. Debe permitir construir la contabilidad de la entidad a partir de operaciones reales, documentos y ajustes autorizados.

---

## 2. Funcionalidades propuestas

Las funcionalidades siguientes son propuestas iniciales. Su inclusión definitiva, alcance y reglas de funcionamiento se decidirán durante el análisis.

### 2.1. Configuración contable

Permitir configurar los parámetros generales de la contabilidad de cada entidad o instalación.

Posibles capacidades:

- Definir el período contable y sus fechas.
- Configurar la moneda contable principal.
- Configurar monedas adicionales, si se aprueba el uso de multimoneda.
- Definir reglas de numeración de asientos y documentos contables.
- Configurar parámetros de contabilización.
- Definir políticas de cierre y bloqueo de períodos.
- Configurar la estructura contable aplicable a cada entidad.

### 2.2. Plan de cuentas

Administrar la estructura jerárquica de cuentas que se utilizará para clasificar las operaciones.

Posibles capacidades:

- Crear, modificar, consultar y desactivar cuentas.
- Organizar las cuentas mediante códigos y niveles jerárquicos.
- Clasificar cuentas por grupos: Activo, Pasivo, Patrimonio, Ingresos y Gastos.
- Definir la naturaleza de cada cuenta.
- Identificar cuentas que admiten movimientos y cuentas que funcionan únicamente como agrupadoras.
- Establecer relaciones entre cuentas y operaciones de otros módulos.
- Validar que las cuentas utilizadas en operaciones estén habilitadas.

**Propuesta:** el plan de cuentas debe ser configurable y no quedar limitado a una estructura rígida escrita directamente en el código.

### 2.3. Diarios contables

Organizar los registros según el tipo de operación que los origina.

Posibles diarios:

- Diario general.
- Diario de compras.
- Diario de ventas.
- Diario de cobros.
- Diario de pagos.
- Diario de caja.
- Diario de bancos.
- Diario de ajustes y operaciones diversas.

La lista definitiva dependerá de cómo se relacionen los diarios con los documentos y módulos existentes.

### 2.4. Asientos contables

Registrar los hechos económicos mediante asientos compuestos por una o varias líneas contables.

Posibles capacidades:

- Crear asientos manuales.
- Generar asientos automáticamente a partir de operaciones de otros módulos.
- Registrar fecha, concepto, documento de origen y usuario responsable.
- Asociar cada línea con una cuenta contable.
- Registrar importes en el Debe o en el Haber.
- Validar que el asiento esté cuadrado antes de contabilizarlo.
- Mantener estados como borrador, contabilizado y anulado, según las reglas que se definan.
- Consultar el historial y el origen de cada asiento.
- Evitar modificaciones no autorizadas de asientos contabilizados.

### 2.5. Integración con los demás módulos

Vincular los movimientos operativos de Caguayo con la contabilidad, evitando duplicar manualmente información que ya existe.

Áreas que deben analizarse:

- Compras.
- Ventas.
- Servicios.
- Pagos y cobros.
- Caja y bancos.
- Liquidaciones.
- Recursos humanos y nóminas, si corresponde.
- Inventario y movimientos de existencias, cuando tengan efecto contable.

**Propuesta:** cada operación que deba producir un efecto contable debe tener reglas de contabilización configurables, trazabilidad hacia su documento de origen y controles para evitar contabilizarla dos veces.

La integración no debe asumirse como automática en todos los casos: habrá que determinar qué operaciones generan asientos, en qué momento y bajo qué condiciones.

### 2.6. Cuentas por cobrar

Controlar los importes que terceros deben a la entidad.

Posibles capacidades:

- Registrar derechos de cobro originados por ventas o servicios.
- Consultar saldos pendientes por cliente o entidad.
- Registrar cobros parciales y totales.
- Consultar vencimientos y antigüedad de saldos.
- Identificar documentos pendientes, vencidos o saldados.
- Relacionar cobros con sus documentos de origen.

### 2.7. Cuentas por pagar

Controlar las obligaciones económicas de la entidad con proveedores y otros acreedores.

Posibles capacidades:

- Registrar obligaciones originadas por compras, servicios y otros documentos.
- Consultar saldos pendientes por proveedor o acreedor.
- Registrar pagos parciales y totales.
- Consultar vencimientos y antigüedad de las obligaciones.
- Identificar documentos pendientes, vencidos o saldados.
- Relacionar pagos con sus documentos de origen.

### 2.8. Caja y bancos

Controlar los recursos monetarios disponibles y sus movimientos.

Posibles capacidades:

- Administrar cuentas de caja.
- Administrar cuentas bancarias.
- Registrar ingresos y egresos de fondos.
- Registrar transferencias entre cuentas.
- Consultar saldos y movimientos.
- Relacionar movimientos con cobros, pagos y asientos contables.
- Mantener el historial de operaciones.

### 2.9. Conciliación bancaria

Comparar los movimientos registrados en el sistema con los extractos de las cuentas bancarias.

Posibles capacidades:

- Importar o registrar movimientos de extractos.
- Relacionar movimientos bancarios con operaciones del sistema.
- Identificar diferencias y movimientos pendientes.
- Registrar ajustes autorizados.
- Consultar el resultado de cada conciliación.

### 2.10. Activos fijos y depreciaciones

Administrar los bienes de la entidad que tengan la consideración de activos fijos.

Posibles capacidades:

- Registrar activos y sus datos identificativos.
- Registrar fecha y valor de adquisición.
- Definir vida útil y método de depreciación.
- Calcular y registrar depreciaciones.
- Consultar valor inicial, depreciación acumulada y valor en libros.
- Registrar bajas y otros movimientos de activos.
- Generar los asientos contables correspondientes.

### 2.11. Contabilidad analítica y centros de costo

Permitir analizar ingresos, gastos y resultados desde distintas dimensiones de gestión.

Posibles dimensiones:

- Dependencias o sucursales.
- Departamentos.
- Proyectos.
- Actividades o servicios.
- Centros de costo.

**Propuesta:** estudiar especialmente la relación con la estructura de dependencias que ya utiliza Caguayo, para evitar crear una segunda estructura organizativa innecesaria.

### 2.12. Presupuestos

Permitir planificar y controlar los recursos económicos.

Posibles capacidades:

- Crear presupuestos por período.
- Definir importes por cuenta, área o centro de costo.
- Comparar importes presupuestados con importes reales.
- Consultar desviaciones.
- Generar informes de ejecución presupuestaria.

### 2.13. Cierres contables

Controlar el cierre de períodos para proteger la integridad de la información contable.

Posibles capacidades:

- Consultar operaciones pendientes antes del cierre.
- Ejecutar cierres mensuales y anuales.
- Bloquear períodos cerrados.
- Restringir modificaciones de operaciones contabilizadas.
- Permitir reaperturas mediante autorización y registro de auditoría.
- Generar los asientos de cierre que correspondan.

### 2.14. Libros e informes contables

Ofrecer consultas y reportes para analizar la situación económica y financiera.

Informes propuestos:

- Libro Diario.
- Libro Mayor.
- Balance de comprobación.
- Balance general o estado de situación.
- Estado de resultados.
- Flujo de efectivo.
- Cuentas por cobrar.
- Cuentas por pagar.
- Movimientos de caja y bancos.
- Registro y evolución de activos fijos.
- Ejecución presupuestaria.
- Informes analíticos por dependencia o centro de costo.

Los libros oficiales y formatos exigidos deberán definirse según la normativa aplicable a la entidad y la localización contable que se adopte.

### 2.15. Auditoría y trazabilidad

Permitir conocer quién realizó cada operación contable, cuándo la realizó y qué cambios se produjeron.

Posibles capacidades:

- Registrar usuario, fecha y acción.
- Conservar el historial de cambios relevantes.
- Identificar el documento operativo que originó un asiento.
- Registrar anulaciones y ajustes.
- Consultar operaciones por usuario, período, cuenta y documento.
- Detectar diferencias entre registros operativos y contables.

---

## 3. Funcionalidades que recomiendo priorizar

Para evitar construir demasiadas áreas a la vez, propongo organizar el desarrollo en etapas.

### Etapa 1 — Núcleo contable

1. Configuración contable básica.
2. Plan de cuentas.
3. Diarios contables.
4. Asientos contables y partida doble.
5. Integración inicial con los módulos existentes.
6. Libro Diario y Libro Mayor.
7. Balance de comprobación.
8. Control de períodos y auditoría básica.

Esta etapa establecería la base sobre la que funcionarían las demás capacidades.

### Etapa 2 — Gestión financiera

1. Cuentas por cobrar.
2. Cuentas por pagar.
3. Caja y bancos.
4. Cobros y pagos.
5. Conciliación bancaria.
6. Informes de saldos y vencimientos.

### Etapa 3 — Gestión y análisis

1. Contabilidad analítica.
2. Centros de costo.
3. Presupuestos.
4. Activos fijos y depreciaciones.
5. Estados e informes financieros ampliados.

### Etapa 4 — Capacidades avanzadas

1. Multimoneda y diferencias de cambio.
2. Devengamientos y periodificaciones.
3. Automatización avanzada de contabilizaciones.
4. Libros y reportes legales según la normativa aplicable.
5. Herramientas ampliadas de auditoría y conciliación.

La secuencia es orientativa; deberá ajustarse después de analizar los módulos actuales y las necesidades reales de la entidad.

---

## 4. Aspectos que requieren análisis antes de confirmar el alcance

Hay decisiones que pueden cambiar de forma importante el diseño del módulo:

1. **Alcance contable:** determinar si será contabilidad general completa o si tendrá un alcance inicial más limitado.
2. **Normativa:** identificar las normas contables y fiscales aplicables a las entidades que utilizarán Caguayo.
3. **Plan de cuentas:** decidir si se ofrecerá un modelo inicial configurable, varios modelos o una estructura definida por cada entidad.
4. **Multiempresa y dependencias:** establecer si cada entidad, dependencia o instalación tendrá contabilidad propia y cómo se consolidará la información.
5. **Monedas:** determinar si se trabajará con una moneda o con varias.
6. **Contabilización:** definir qué operaciones se contabilizarán automáticamente, cuáles requerirán revisión y cuáles serán manuales.
7. **Períodos:** establecer las reglas de apertura, cierre, bloqueo y reapertura.
8. **Usuarios y permisos:** definir quién puede crear, revisar, contabilizar, anular y cerrar operaciones.
9. **Migración:** determinar si será necesario incorporar saldos iniciales e información contable histórica.
10. **Relación con los módulos financieros actuales:** revisar las tablas y procesos existentes para evitar duplicidad de responsabilidades y datos.

---

## 5. Criterios de diseño recomendados

- La contabilidad debe conservar trazabilidad hasta la operación o documento que origina cada movimiento.
- Los asientos contabilizados no deben poder alterarse silenciosamente; las correcciones deben seguir un mecanismo controlado.
- Los asientos deben cumplir la igualdad entre Debe y Haber.
- Las reglas de contabilización deben ser configurables y verificables.
- Los módulos operativos deben seguir siendo responsables de sus operaciones; el módulo contable debe registrar su efecto contable.
- Los cálculos monetarios deben utilizar precisión decimal adecuada y reglas de redondeo explícitas.
- Los informes deben poder consultarse por período, cuenta y dimensiones organizativas que se aprueben.
- Las reglas fiscales y los libros oficiales no deben darse por supuestos a partir de las funcionalidades de VERSAT u Odoo: deben validarse para el contexto normativo correspondiente.

---

## 6. Estado de las propuestas

Este documento es el punto de partida para definir la lógica de negocio del módulo.

- **Propuestas identificadas:** las funcionalidades enumeradas en este documento.
- **Decisiones confirmadas:** ninguna por el momento, salvo la creación de la rama de trabajo.
- **Pendiente:** revisar las propuestas, aceptar, modificar o descartar funcionalidades y definir sus reglas de negocio.
- **Implementación:** no contemplada en esta etapa de análisis.

Cada decisión que se confirme deberá incorporarse posteriormente a la documentación funcional correspondiente.
