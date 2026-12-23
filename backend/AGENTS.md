# AGENTS.md — Backend Caguayo

Guía de contexto y reglas para agentes de IA y desarrolladores que trabajen en el backend del ERP Caguayo.

> Esta guía describe el proyecto existente. No impone una arquitectura de ejemplo ni autoriza reestructuraciones masivas. Las mejoras se realizan de forma incremental y justificadas por una necesidad concreta.

## 1. Descripción y stack real

Backend API del ERP Caguayo.

**Stack verificado en el repositorio:**
- Python 3.13 o superior.
- Gestor de dependencias: uv (pyproject.toml y uv.lock).
- API HTTP: FastAPI y Uvicorn.
- Persistencia: SQLModel y SQLAlchemy 2.x asíncrono.
- Base de datos: PostgreSQL con asyncpg; aiosqlite en pruebas.
- Migraciones: Alembic.
- Configuración: pydantic-settings y python-dotenv.
- Validación/serialización: Pydantic y SQLModel.
- Pruebas: pytest, pytest-asyncio y httpx.
- Calidad: Ruff.
- Informes/archivos: ReportLab, Pillow y openpyxl.
- Mensajería opcional: aiokafka (extra messaging).

No asumir Node.js, TypeScript, Express, Prisma, TypeORM, Jest ni ts-jest.

## 2. Estructura actual

La estructura principal existente es:

```
backend/
├── main.py                  # Construcción y arranque de FastAPI
├── pyproject.toml
├── uv.lock
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/            # Revisiones Alembic
├── src/
│   ├── agent/
│   ├── core/                # Configuración y excepciones comunes
│   ├── database/            # Conexiones y sesiones
│   ├── domain/
│   ├── dto/
│   ├── messaging/
│   ├── middleware/
│   ├── models/              # SQLModel/SQLAlchemy
│   ├── repository/
│   ├── routes/              # Routers y endpoints
│   ├── services/            # Lógica de aplicación existente
│   └── utils/
└── tests/
    ├── conftest.py
    └── test_*.py
```

La estructura puede evolucionar. Antes de crear carpetas o mover módulos, inspeccionar el patrón del área funcional afectada y mantener compatibilidad con sus importaciones.

## 3. Arquitectura y límites de responsabilidad

El backend contiene capas diferenciadas, pero no todos los módulos históricos siguen una Clean Architecture estricta. No imponer una migración arquitectónica global ni afirmar que todo está organizado por vertical slices.

Para código nuevo o refactorizaciones acotadas, respetar esta dirección conceptual:
- **Dominio:** reglas, invariantes y conceptos de negocio independientes de HTTP y persistencia.
- **Aplicación/servicios:** orquestación de casos de uso, transacciones y coordinación.
- **Infraestructura:** SQLModel/SQLAlchemy, repositorios concretos, PostgreSQL e integraciones.
- **API:** rutas FastAPI, dependencias HTTP, autenticación, autorización y traducción de errores.

Reglas:
1. El dominio no debe importar FastAPI, SQLAlchemy, SQLModel ni drivers.
2. Los servicios no deben depender de objetos HTTP como Request/Response; pasar datos explícitos.
3. Las rutas deben ser delgadas: validar, aplicar dependencias y delegar. No acumular reglas de negocio ni consultas complejas.
4. El acceso a datos debe seguir el patrón de repositorio/servicio del módulo existente.
5. No exponer modelos ORM directamente cuando ello filtre campos internos, relaciones no cargadas o datos sensibles.
6. No crear abstracciones o capas vacías para reproducir una arquitectura teórica.
7. No mover código histórico de forma masiva como parte de una corrección funcional.
8. Si una regla nueva contradice un patrón histórico, documentar la excepción y proponer migración incremental.

## 4. Dominio, modelos y DTOs

### Dominio
- Mantener reglas e invariantes independientes del transporte HTTP y persistencia cuando sea viable.
- Validar reglas de negocio en backend; nunca confiar exclusivamente en el frontend.
- Usar Decimal para importes, tasas y cálculos financieros; evitar float para aritmética monetaria.
- Tratar fechas, zonas horarias, estados y monedas explícitamente. No inventar reglas contables o laborales.

### Modelos SQLModel/SQLAlchemy
- Los modelos de persistencia viven en src/models/ siguiendo el patrón actual.
- Mantener explícitos tipos, nulabilidad, PK/FK, relaciones e índices.
- No devolver objetos ORM directamente si exponen datos internos o sensibles.
- Evitar N+1: elegir eager loading o consultas agregadas según el caso.
- No ejecutar operaciones síncronas bloqueantes dentro de endpoints/servicios async.
- Respetar AsyncSession y su ciclo de vida; nunca compartir una sesión entre solicitudes concurrentes.
- Definir límites de transacción claros y atomicidad en operaciones relacionadas.

### DTOs y validación
- Los esquemas de API se mantienen en src/dto/ según la convención del módulo.
- Usar Pydantic/SQLModel para validar tipos, formatos, límites y estructura.
- Separar esquemas de creación, actualización y respuesta cuando sus contratos difieran.
- No incluir consultas a DB ni lógica de negocio en DTOs.
- No confiar en IDs, permisos, importes o estados enviados por el cliente sin validación.

## 5. Rutas, servicios y repositorios

### Rutas (src/routes/)
- Organizar endpoints en routers coherentes con el módulo funcional.
- Usar dependencias FastAPI para sesiones, autenticación y autorización.
- Declarar response_model y códigos HTTP cuando corresponda.
- Mantener consistencia en paginación, filtros, ordenamiento y errores.
- No exponer stack traces, SQL, secretos ni detalles internos en respuestas.
- Ocultar acciones en frontend no sustituye la autorización backend.

### Servicios (src/services/)
- Mantener la orquestación y reglas de aplicación que corresponden a esta capa.
- Mantener funciones/clases enfocadas, con entradas y resultados explícitos.
- No duplicar reglas entre endpoints.
- Comprobar permisos y estados también en operaciones sensibles de escritura.
- Para inventario, ventas, compras, contratos, liquidaciones, contabilidad y RRHH, preservar atomicidad e historia.

### Repositorios (src/repository/)
- Centralizar consultas reutilizables según el patrón existente.
- Definir claramente si se devuelve entidad, lista, None o se lanza excepción.
- Parametrizar SQL; nunca interpolar valores externos.
- Analizar consultas e índices reales antes de optimizar.

## 6. Base de datos, sesiones y multibase

El backend usa PostgreSQL y selecciona una base de datos por solicitud. La conexión actual usa SQLAlchemy async, AsyncSession, ContextVar para la base seleccionada y caché de engines por base de datos.

Reglas:
1. No sustituir el mecanismo multibase ni cambiar el significado de la base activa sin revisar autenticación, middleware, dependencias y pruebas.
2. El ContextVar debe establecerse por solicitud y no filtrarse entre tareas concurrentes.
3. No guardar AsyncSession global ni compartirla entre solicitudes.
4. Liberar sesiones y conexiones mediante context managers.
5. Si se recrea un engine (por ejemplo, tras restaurar una base), disponer sus conexiones y comprobar el pool.
6. No construir URLs de conexión concatenando datos no validados.
7. No registrar contraseñas, tokens, URLs con credenciales ni datos personales.
8. Distinguir explícitamente la base de autenticación de la base de trabajo.

## 7. Configuración y secretos

- Documentar variables de despliegue en backend/.env.example.
- No versionar .env, credenciales, claves privadas, tokens ni dumps reales.
- Usar pydantic-settings para configuración tipada cuando corresponda; respetar los puntos de lectura existentes mientras no se migren coordinadamente.
- Evitar introducir nuevos os.getenv dispersos si la configuración tipada puede resolverlo.
- No usar defaults inseguros para secretos en producción.
- No imprimir configuración sensible al arrancar.
- Si se agrega una variable, actualizar .env.example y documentar propósito y obligatoriedad.

## 8. Migraciones Alembic

Las migraciones viven en backend/alembic/versions/ y se gestionan mediante alembic.ini y alembic/env.py.

1. Todo cambio de esquema debe incluir una migración Alembic.
2. No editar migraciones ya aplicadas en entornos compartidos/producción; crear una revisión nueva.
3. Cada revisión declara revision y down_revision correctamente.
4. Revisar el grafo completo. Este proyecto ha tenido múltiples heads; no asumir un único head.
5. Resolver ramas independientes con una revisión merge explícita cuando corresponda. No borrar revisiones ni cambiar dependencias para ocultar conflictos.
6. Revisar upgrade y downgrade. La reversión no debe destruir datos silenciosamente; si no es reversible, documentarlo y diseñar recuperación.
7. Para renombrar/eliminar columnas, considerar despliegues graduales y compatibilidad entre versiones.
8. Antes de eliminar/estrechar columnas, comprobar nulos, duplicados, referencias y constraints.
9. Autogenerate no garantiza una migración correcta: revisar tipos, defaults, índices, constraints, FKs y orden.
10. No ejecutar migraciones ni operaciones destructivas sobre producción sin autorización explícita.
11. No usar create_all ni sincronización automática como sustituto de Alembic en entornos gestionados.

Comandos (desde backend/):

```bash
uv run alembic current
uv run alembic heads
uv run alembic history
uv run alembic upgrade head
uv run alembic downgrade -1
```

Antes de aplicar migraciones, revisar entorno, base seleccionada, respaldo y resultado esperado. En desarrollo, usar los scripts documentados en la raíz cuando sean el procedimiento establecido.

## 9. Pruebas

El proyecto usa pytest y pytest-asyncio. La configuración está en pyproject.toml y testpaths apunta a tests/.

- Colocar pruebas en backend/tests/ siguiendo la convención existente (actualmente muchos archivos son test_<tema>.py; no imponer un espejo 1:1 inexistente).
- Probar reglas de negocio, permisos, estados, errores, límites y casos extremos.
- Para endpoints, usar TestClient o AsyncClient según los fixtures existentes.
- Respetar pytest-asyncio y el event loop configurado.
- Reutilizar tests/conftest.py; no duplicar configuración de DB/autenticación.
- Aislar datos y limpiar recursos en integración.
- No apuntar pruebas destructivas a bases reales.
- Cubrir regresiones con una prueba que falle antes del arreglo y pase después.
- En finanzas, probar Decimal, redondeo, reparto de centavos y sumas de control.
- En multibase, comprobar la base consultada y aislamiento entre solicitudes.
- En migraciones, comprobar el grafo y, cuando sea posible, upgrade/downgrade en DB temporal.
- No afirmar que una prueba pasó si no se ejecutó.

```bash
uv run pytest
uv run pytest -q
uv run pytest tests/test_archivo.py -q
uv run pytest -k "nombre_o_comportamiento"
uv run pytest --cov=src
```

## 10. Seguridad

- Autenticar y autorizar en backend cada operación protegida.
- Aplicar mínimo privilegio y verificar permisos por recurso, no solo por módulo.
- Evitar IDOR: comprobar acceso al recurso y a la base activa.
- Validar entradas y parametrizar consultas.
- Proteger secretos y datos personales en logs, errores, exportaciones y respuestas.
- No desactivar TLS ni controles de autenticación para resolver errores.
- Limitar cargas, exportaciones y consultas costosas; usar paginación y límites máximos.
- No devolver miles de registros cuando el caso requiere búsqueda/paginación.
- Revisar CORS y evitar comodines inseguros con credenciales.
- En cambios de auth/permisos, añadir pruebas negativas.

## 11. Rendimiento y consistencia

- Preferir paginación del lado del servidor y filtros SQL.
- No cargar catálogos completos por defecto si pueden ser grandes; usar límites y búsqueda incremental.
- Evitar consultas dentro de bucles y N+1.
- Seleccionar solo columnas necesarias en listados y reportes.
- Añadir índices según consultas reales y validar su utilidad.
- Usar Redis solo con estrategia explícita de claves, TTL, invalidación y tolerancia a fallos. La caché no es fuente de verdad.
- No cachear datos dependientes del usuario/base sin incluir ese ámbito en la clave.
- Mantener consistencia entre escrituras, transacciones y caché.

## 12. Convenciones de código

- Seguir PEP 8 y Ruff.
- Módulos/funciones en snake_case; clases en PascalCase; constantes en UPPER_SNAKE_CASE.
- Añadir type hints a funciones públicas y servicios.
- Evitar Any, imports dinámicos innecesarios y excepciones genéricas silenciosas.
- Usar el mecanismo de logging establecido; no dejar print de depuración.
- Capturar excepciones específicas; no ocultar errores con except Exception.
- Mantener funciones enfocadas y nombres expresivos.
- No crear reexportaciones/capas de compatibilidad sin necesidad; respetar las existentes.
- No instalar dependencias sin justificar y actualizar pyproject.toml y uv.lock mediante uv.
- Mantener compatibilidad con Python 3.13.

## 13. Reglas para agentes de IA

1. Inspeccionar endpoint, servicio, repositorio, modelo, DTO y pruebas implicados.
2. Buscar consumidores frontend/mobile y otros módulos dependientes del contrato.
3. Entender reglas existentes antes de cambiarlas, especialmente en inventario, ventas, compras, contratos, liquidaciones, contabilidad y RRHH.
4. No inventar reglas funcionales. Pedir confirmación cuando una ambigüedad afecte datos o cálculos.
5. No cambiar nombres de campos, estados, códigos o relaciones por conveniencia.
6. No introducir cambios de esquema sin migración Alembic.
7. No ejecutar migraciones, borrados, resets o restauraciones en datos reales sin autorización explícita.
8. No modificar archivos fuera del alcance solicitado.
9. No reestructurar módulos históricos para ajustarlos a una plantilla ideal.
10. Reportar deuda técnica fuera del alcance sin corregirla silenciosamente.
11. Añadir o actualizar pruebas de regresión.
12. Informar qué comandos se ejecutaron, resultados y qué quedó sin verificar.

## 14. Checklist antes de commit o PR

- [ ] Se respetó el patrón del módulo y no hubo reestructuración innecesaria.
- [ ] Las rutas delegan lógica de aplicación.
- [ ] Se validan entradas, permisos y acceso a recursos en backend.
- [ ] Se respetan sesiones asíncronas y aislamiento multibase.
- [ ] No se exponen modelos internos ni datos sensibles.
- [ ] Las operaciones críticas mantienen atomicidad.
- [ ] Los importes usan Decimal y tienen pruebas.
- [ ] Todo cambio de esquema incluye migración Alembic revisada.
- [ ] Se comprobó el grafo de revisiones y sus heads.
- [ ] Se actualizó .env.example si cambió la configuración.
- [ ] Hay pruebas para el comportamiento nuevo y regresiones.
- [ ] Ruff no reporta problemas nuevos.
- [ ] pytest pasa o se documenta qué no pudo ejecutarse.
- [ ] No se incluyeron secretos, dumps, logs locales ni temporales.
- [ ] El PR explica alcance, migraciones, riesgos y validación.

## 15. Comandos útiles

Ejecutar desde backend/ salvo indicación contraria:

```bash
# Entorno y dependencias
uv sync
uv lock

# Desarrollo
uv run uvicorn main:app --reload
uv run python main.py

# Pruebas
uv run pytest
uv run pytest -q

# Calidad
uv run ruff check .
uv run ruff format --check .

# Alembic
uv run alembic current
uv run alembic heads
uv run alembic history
uv run alembic upgrade head
uv run python -m scripts.init_catalogs <db_name>

# Crear revisión (revisar manualmente antes de aplicar)
uv run alembic revision --autogenerate -m "descripcion_del_cambio"
```

No asumir comandos npm, tsc, Jest ni scripts db:migrate que no estén definidos en este backend.

## 16. Documentación espejo (`backend/doc/`)

- `backend/doc/Backend.md` es el documento principal de arquitectura, stack, responsabilidades y convenciones generales del backend. Debe actualizarse cuando cambie alguno de esos aspectos.
- `backend/doc/README.md` es el índice de la documentación backend.
- La documentación funcional y técnica detallada se organiza en `backend/doc/modulos/` y carpetas temáticas cuando corresponda.

La documentación del backend debe mantenerse en `backend/doc/` y reflejar la estructura funcional y técnica real del código.

- Antes de crear o modificar documentación, revisar el contenido existente de `backend/doc/` para actualizar el documento correcto y evitar duplicados.
- Organizar la documentación por módulo/feature y mantener una correspondencia comprensible con las áreas de `src/routes/`, `src/services/`, `src/repository/`, `src/models/` y `src/dto/`. No inventar módulos ni forzar una estructura que no exista en el código.
- Documentar por módulo: propósito y alcance, flujos principales, reglas de negocio confirmadas, endpoints, parámetros y respuestas, permisos, dependencias, persistencia/relaciones relevantes, errores conocidos y pruebas relacionadas.
- Documentar los contratos API con ejemplos representativos y fieles a los esquemas reales. No incluir tokens, contraseñas, datos personales reales ni secretos.
- Los cambios de endpoints, DTOs, estados, permisos, reglas de negocio, modelos, relaciones o migraciones deben actualizar la documentación correspondiente en el mismo PR.
- Los cambios internos que no alteren comportamiento ni contratos no requieren documentación extensa; actualizar solo si mejora la comprensión o el mantenimiento.
- Mantener enlaces relativos entre índice, módulos y documentos relacionados. Usar nombres claros y consistentes.
- No copiar código fuente completo ni generar una segunda especificación que pueda divergir: la implementación y los esquemas vigentes son la fuente de verdad.
- Si una regla funcional no está confirmada, marcarla como pendiente de definición; no presentarla como comportamiento garantizado.
- Incluir en cada documento su alcance y, cuando sea útil, referencias a rutas/archivos del código fuente.
- El índice de `backend/doc/README.md` debe permitir localizar la documentación por módulo y tipo de información.

**Regla de cierre:** si un cambio del backend modifica un comportamiento observable, el agente debe revisar si corresponde actualizar `backend/doc/` y hacerlo antes de cerrar el PR. El PR debe mencionar la documentación actualizada o justificar por qué no aplica.
