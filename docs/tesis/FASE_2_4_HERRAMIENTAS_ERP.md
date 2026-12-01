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
