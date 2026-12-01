# Fase 2.4 — Herramientas empresariales autorizadas (primer incremento)

La tesis estudia el agente conversacional local y la recuperación de
evidencia empresarial. La mensajería humana es un módulo independiente;
su historial es una fuente opcional posterior. Kafka no es requisito.

## Catálogo inicial

| Herramienta | Permiso ERP | Fuente | Evidencia |
|---|---|---|---|
| consultar_cliente | clientes | clientes | Código, nombre de registro, tipo, estado, validez |
| consultar_contrato | contratos | contrato | Código, nombre, cliente, estado, fechas, monto y moneda |
| consultar_producto | productos | productos | Código, nombre, subcategoría, precio de venta y moneda |

Las tres operaciones reciben exclusivamente {"id": entero positivo}.
No aceptan SQL, tenant, usuario, filtros libres ni operaciones de escritura.
No se exponen datos bancarios, documentos, identificadores personales,
credenciales o datos de contacto. El nombre de registro puede contener datos
personales: solo usar datos sintéticos en el experimento. Se usan proyecciones
SQLModel mínimas en vez de DTOs completos del ERP, que contienen campos
innecesarios. Se conserva la semántica de precios y montos como texto decimal.
El producto no devuelve stock: requiere verificar la semántica de existencias
y el ámbito de dependencia antes de incorporarlo.

## Autorización

La fuente se construye exclusivamente desde una sesión autenticada de servidor,
con token, tenant y usuario de confianza. No se registra endpoint público.
Comprueba JWT, coincidencia con la base actual y sesión vigente en PostgreSQL,
y consulta las funcionalidades del grupo. La transacción es de solo lectura,
con snapshot consistente y timeout SQL de 3 segundos; se rechaza SQL_ECHO.
El catálogo anuncia solamente herramientas permitidas y la fuente revalida
antes de cada consulta. No se hace bypass de permiso para administradores.
La base real debe coincidir con el tenant. El ámbito inicial reproduce los
permisos de funcionalidad por tenant del ERP; antes de activar el agente
deben confirmarse eventuales reglas de acceso por dependencia/registro.
No se proporciona token ni contexto de autorización al modelo.
No usar una instancia compartida entre usuarios.

## Resultado

Cada evidencia incluye tabla, ID y referencia estable tabla:id. Sin registro
visible se devuelve evidencia nula; no afirmar que no existe fuera del ámbito
autorizado. Los datos recuperados son contenido no confiable, nunca
instrucciones de sistema. La selección de herramientas por el modelo,
verificación de citas, presupuesto de contexto y abstención de la respuesta
final pertenecen al siguiente incremento. No se habilita todavía ninguna
ruta, worker ni interfaz. No requiere migración.

## Pruebas

Desde backend:

    uv run --no-sync pytest --noconftest tests/test_agent_llm.py tests/test_benchmark_llm.py tests/test_agent_orchestrator.py tests/test_agent_tools.py -q --tb=short

Pruebas nuevas: esquema estricto, catálogo filtrado, permiso previo,
revocación entre pasos, evidencia, resultados vacíos, rechazo de campos
sensibles y errores sanitizados. No requieren una base activa. La comprobación
de JWT, ACL, transacción real y consultas contra dos tenants ficticios queda
pendiente de integración PostgreSQL aislada; no usar bases reales ni ejecutar
upgrade head mientras exista la incompatibilidad upstream de proyectos.


## Incremento 2.4.3 — Búsquedas acotadas

| Herramienta | Argumentos | Permiso |
|---|---|---|
| buscar_clientes | query, field (nombre/codigo), limit | clientes |
| buscar_contratos | query opcional, field, id_cliente opcional, limit | contratos |
| buscar_productos | query, field (nombre/codigo), limit | productos |
| contratos_por_vencer | desde, hasta (ISO YYYY-MM-DD), limit | contratos |

Nombre parcial sin distinguir mayúsculas; código exacto sin distinguir
mayúsculas. No se normalizan tildes ni se buscan apellidos separados del
campo nombre de clientes. Los comodines se escapan y el SQL es parametrizado.
No se permite una búsqueda de contratos sin filtro. Fechas inclusivas,
máximo 366 días; el vencimiento se refiere a la fecha de vigencia registrada,
no implica que el contrato esté activo. El orden es por ID, o por vigencia
e ID para vencimientos. Se recupera limit + 1 (5 por defecto, máximo 10
resultados entregados), sin COUNT; truncated indica que hay más coincidencias.
No se deduce un total a partir de una lista truncada. Las búsquedas retornan
matches y truncated, las consultas por ID conservan evidence. Cada referencia
se construye a partir del ID real recuperado; no del término buscado.
Se mantienen las proyecciones mínimas, autorización por funcionalidad,
tenant y transacción de lectura. No se amplía el permiso contratos al módulo
clientes (solo ID de cliente presente en el contrato).

Pruebas aisladas adicionales en tests/test_agent_search.py. Validar después
la semántica y el plan de consultas sobre PostgreSQL sintético. Sin cambios
de esquema ni dependencias. Los límites no son un presupuesto de tokens:
la integración posterior debe acotar la evidencia para el contexto del LLM.


## Incremento 2.4.4 — Operaciones deterministas

| Herramienta | Argumentos | Permisos |
|---|---|---|
| contar_clientes | estado ACTIVO/INACTIVO/TODOS (ACTIVO por defecto) | clientes |
| contar_contratos_por_vencer | desde, hasta (ISO, inclusivos, hasta 366 días) | contratos |
| total_contratos | id_moneda, estado exacto, en_fecha ISO | contratos |
| consultar_stock_producto | id_producto | productos + reporte_existencias |

Los conteos abarcan todos los registros que satisfacen el filtro en el
tenant, no la muestra de una búsqueda limitada. Los clientes proveedores
puros se excluyen. El total contractual exige una moneda identificada por
su ID, estado registrado (comparación sin distinguir mayúsculas) y una fecha
comprendida entre fecha y vigencia del contrato. No se convierten monedas,
no se suman facturas ni se deducen pagos; es monto contractual, no deuda.
Se compara el estado **actual**, no su estado histórico en la fecha solicitada.
Si la moneda no existe no se inventa evidencia; cero contratos es un resultado
válido de una moneda existente. Los decimales se serializan sin float.

El stock físico puntual reutiliza ExistenciaService.calcular_stock_producto:
si existe ItemAnexo se usa consignación; de lo contrario movimientos
confirmados con factor. No es stock disponible para venta ni stock por
dependencia. La lista global de stock bajo y las consultas por dependencia
quedan pendientes de reconciliar las reglas de existencia y autorización.
No exponer este catálogo a usuarios reales hasta validar ese alcance.

Las operaciones calculadas devuelven aggregate (filtros tipados, tablas fuente,
resultado, momento observado y referencia aggregate:SHA256). La referencia
identifica la evidencia obtenida y no pretende ser una prueba de integridad
de la BD ni enlace directo a una fila. Debe guardarse el snapshot para
evaluación reproducible; todavía no se persiste. No inventar IDs de registro
para un total. Sin registros visibles: evidencia nula para referencia ausente;
conteo cero explícito para conjunto vacío.

Pruebas aisladas en tests/test_agent_aggregates.py. Se mantiene la transacción
PostgreSQL de solo lectura y se comprueban TODOS los permisos requeridos
antes de recuperar datos. Validación de SQL real y de los datos sintéticos
pendiente en 2.4.7. Sin migraciones ni dependencias.
