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

**Decisión confirmada durante el análisis:**

Caguayo incorporará un **plan de cuentas cubano predeterminado**, basado en el Clasificador de Cuentas aprobado por el Ministerio de Finanzas y Precios (MFP), una vez que se consolide y valide la versión normativa aplicable.

Cada entidad tendrá su propio plan de cuentas, creado a partir de la plantilla normativa que le corresponda. La entidad podrá adaptarlo mediante las ampliaciones, desgloses y modificaciones que permita su régimen contable. El sistema deberá conservar la referencia al clasificador de origen y evitar que una adaptación local se confunda con una cuenta oficial del clasificador.

El diseño deberá contemplar:

- Plantillas de planes de cuentas y sus versiones normativas.
- Cuentas oficiales de cada versión, con código, denominación, jerarquía, naturaleza, clasificación y uso/contenido.
- Plan de cuentas particular de cada entidad, derivado de una versión de plantilla.
- Cuentas incorporadas o adaptadas por la entidad, identificadas como tales.
- Validaciones para impedir movimientos en cuentas agrupadoras o inactivas.
- Vigencia y versionado, para no alterar la interpretación de operaciones históricas.
- Historial de modificaciones del plan de cuentas.
- Separación entre cuentas contables y auxiliares/análisis (por ejemplo, clientes, proveedores, documentos y centros de costo).

La plantilla normativa no se considerará legalmente vigente por el mero hecho de estar cargada en el sistema: cada versión deberá asociarse a las disposiciones y modificaciones oficiales que hayan sido verificadas.

**Consecuencia funcional:** el plan de cuentas no será una lista global compartida por todas las entidades. Existirá una base normativa reutilizable y cada entidad tendrá una estructura contable propia derivada de ella.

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
3. **Plan de cuentas:** queda decidido ofrecer un plan de cuentas cubano predeterminado, basado en el clasificador del MFP, con un plan particular por entidad y adaptaciones permitidas por su régimen. Pendiente: consolidar la versión normativa aplicable y definir los límites concretos de adaptación.
4. **Multiempresa y dependencias:** establecer si cada entidad, dependencia o instalación tendrá contabilidad propia y cómo se consolidará la información.
5. **Monedas:** determinar si se trabajará con una moneda o con varias.
6. **Contabilización:** definir qué operaciones se contabilizarán automáticamente, cuáles requerirán revisión y cuáles serán manuales.
7. **Períodos:** establecer las reglas de apertura, cierre, bloqueo y reapertura.
8. **Usuarios y permisos:** definir quién puede crear, revisar, contabilizar, anular y cerrar operaciones.
9. **Migración:** determinar si será necesario incorporar saldos iniciales e información contable histórica.
10. **Relación con los módulos financieros actuales:** revisar las tablas y procesos existentes para evitar duplicidad de responsabilidades y datos.

---

## 4.1. Propuesta inicial de modelo de datos para el plan de cuentas

El siguiente modelo es una propuesta conceptual para el análisis. **No constituye todavía un esquema SQL aprobado ni una autorización para implementarlo.** Los nombres son orientativos y deberán ajustarse al modelo multiempresa, las convenciones y las tablas existentes en Caguayo.

### Tablas propuestas

| Tabla | Propósito | Campos principales propuestos |
|---|---|---|
| `accounting_frameworks` | Identificar el marco o régimen contable aplicable. | `id`, `code`, `name`, `country_code`, `description`, `is_active` |
| `chart_of_accounts_templates` | Identificar una plantilla normativa de plan de cuentas. | `id`, `framework_id`, `code`, `name`, `description`, `entity_type_scope`, `is_active` |
| `chart_of_accounts_template_versions` | Versionar la plantilla y vincularla con sus fuentes normativas. | `id`, `template_id`, `version`, `valid_from`, `valid_to`, `status`, `source_reference`, `verified_at` |
| `chart_of_accounts_template_accounts` | Almacenar las cuentas oficiales de cada versión de plantilla. | `id`, `template_version_id`, `parent_account_id`, `code`, `name`, `description`, `account_class`, `account_type`, `nature`, `allows_posting`, `usage_content`, `valid_from`, `valid_to` |
| `entity_accounting_profiles` | Asociar una entidad con el marco, plantilla y versión que utiliza. | `id`, `entity_id`, `framework_id`, `template_version_id`, `functional_currency_code`, `presentation_currency_code`, `effective_from`, `effective_to`, `status` |
| `entity_chart_of_accounts` | Guardar el plan de cuentas propio de cada entidad. | `id`, `entity_id`, `accounting_profile_id`, `template_account_id`, `parent_account_id`, `code`, `name`, `description`, `account_class`, `account_type`, `nature`, `allows_posting`, `is_template_based`, `status`, `valid_from`, `valid_to` |
| `account_auxiliary_requirements` | Definir qué detalle auxiliar exige una cuenta. | `id`, `entity_account_id`, `auxiliary_type`, `is_required`, `validation_rule`, `valid_from`, `valid_to` |
| `account_change_history` | Conservar el historial de cambios del plan de cuentas. | `id`, `entity_account_id`, `changed_by`, `changed_at`, `change_type`, `previous_values`, `new_values`, `reason` |

### Significado de los campos principales

- `account_class`: clasificación general para presentación, como activo, pasivo, patrimonio, ingreso o gasto, según corresponda.
- `account_type`: clasificación funcional más específica que se defina para el sistema.
- `nature`: naturaleza deudora o acreedora.
- `allows_posting`: indica si la cuenta admite movimientos directos o si solo agrupa otras cuentas.
- `template_account_id`: conserva la relación con la cuenta normativa de origen; puede ser nulo cuando se trate de una cuenta propia autorizada de la entidad.
- `is_template_based`: permite distinguir las cuentas derivadas de la plantilla de las incorporadas por la entidad.
- `usage_content`: describe qué operaciones se registran en la cuenta.
- `auxiliary_type`: identifica el análisis requerido, por ejemplo cliente, proveedor, trabajador, documento, centro de costo o proyecto.

### Relaciones y reglas importantes

1. Un marco contable puede tener varias plantillas; cada plantilla puede tener distintas versiones.
2. Cada versión de plantilla contiene su propio conjunto de cuentas y jerarquía.
3. Cada entidad tendrá un perfil contable y un plan de cuentas propio.
4. Las cuentas de la entidad podrán referenciar una cuenta de la plantilla o ser cuentas adicionales autorizadas.
5. El código de cuenta deberá ser único dentro del plan de cada entidad y, para las cuentas normativas, dentro de la versión correspondiente.
6. La cuenta superior debe pertenecer al mismo plan y no puede producir ciclos jerárquicos.
7. Una cuenta agrupadora no podrá recibir líneas de asientos si `allows_posting = false`.
8. Las cuentas utilizadas en asientos históricos no deben eliminarse físicamente; su desactivación o sustitución debe conservar la trazabilidad.
9. Los auxiliares no deben convertirse automáticamente en cuentas contables individuales. El detalle de clientes, proveedores, documentos o centros de costo puede mantenerse en sus propios registros auxiliares y vincularse a las líneas contables.
10. Los campos de moneda del perfil son orientativos: la moneda funcional, de registro y de presentación deberá definirse conforme al régimen normativo aplicable, no asumir que siempre son iguales.

### Tablas que probablemente serán necesarias en etapas posteriores

El plan de cuentas no funciona aislado. Cuando se diseñen los asientos y los auxiliares, habrá que analizar también:

- `accounting_journals`: diarios contables.
- `journal_entries`: encabezados de asientos.
- `journal_entry_lines`: líneas Debe/Haber vinculadas a cuentas.
- `accounting_periods`: períodos contables y sus estados.
- `accounting_documents`: documentos justificativos y referencias a operaciones de origen.
- `analytic_dimensions` y `analytic_dimension_values`: dimensiones y valores analíticos.
- `journal_line_analytic_allocations`: distribución de líneas entre centros de costo, proyectos u otras dimensiones.
- Auxiliares de cuentas por cobrar y pagar, vinculados a clientes, proveedores y documentos.

Antes de definir estas tablas se debe inspeccionar el esquema actual de Caguayo para reutilizar entidades, usuarios, dependencias, clientes, proveedores y documentos existentes, evitando duplicidades.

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
- **Decisiones confirmadas:** el módulo se fundamentará en partida doble; Caguayo ofrecerá un plan de cuentas cubano predeterminado basado en el clasificador del MFP, con un plan propio por entidad y adaptaciones permitidas por su régimen contable.
- **Pendiente:** consolidar las versiones normativas del clasificador, precisar los límites de adaptación por tipo de entidad, inspeccionar el esquema actual de Caguayo y validar el modelo de datos propuesto.
- **Implementación:** no contemplada en esta etapa de análisis.

Cada decisión que se confirme deberá incorporarse posteriormente a la documentación funcional correspondiente.
