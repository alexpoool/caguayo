# Validación de mensajería antes de Fase 2

Rama: tesis/mensajeria. No aplicar sobre datos reales sin respaldo y revisión.
Las revisiones homónimas de Alembic en solji y esta rama tienen esquemas
incompatibles; comprobar tablas y tipos antes de integrar. No modificar
migraciones ya aplicadas ni usar downgrade base.

## Entorno aislado
Python 3.13, PostgreSQL de pruebas, Node/pnpm y Podman o Docker Compose.
Crear una base desechable y configurar DATABASE_URL, AUTH_DATABASE y SECRET_KEY
de prueba. El conftest general contiene limpieza SQL de RRHH: **nunca ejecutar
pytest contra producción**. Usar una copia sin datos reales.
Desde backend, instalar dependencias: uv sync --extra messaging --group dev.
Comprobar alembic heads y alembic upgrade head con la BD desechable. La cadena
real de migraciones construye el esquema desde una base vacía; los catálogos se
inicializan después con scripts.init_catalogs. Una BD previa sin historia
Alembic válida se rechaza y requiere conciliación manual. Verificar tipos UUID y JSONB.

```bash
cd backend
uv run pytest tests/test_mensajeria_service.py tests/test_messaging_contracts.py tests/test_websocket_manager.py tests/test_mensajeria_ws.py tests/test_mensajeria_outbox.py -q
cd ../frontend
pnpm install --frozen-lockfile
pnpm exec vitest run src/features/mensajeria
pnpm build
```

## Broker real y worker
Desde raíz: podman compose -f deploy/compose.kafka.tesis.yml up -d
(o docker compose). El broker está ligado a localhost, KRaft de un nodo,
sin alta disponibilidad; no usar PLAINTEXT fuera de un entorno confiable.
Configurar KAFKA_ENABLED=true, KAFKA_BOOTSTRAP_SERVERS=localhost:9092 y
KAFKA_MESSAGE_TOPIC=caguayo.messages en backend. Ejecutar en otro terminal:
```bash
cd backend
uv run --extra messaging python -m src.messaging.outbox_worker --tenant NOMBRE_BD_DE_PRUEBA
```
Un proceso por tenant provisionado. No se inicia automáticamente en la API.
Con Kafka desactivado, los eventos siguen acumulándose; no se descartan.
Crear conversación y enviar mensajes. Detener broker sin borrar volumen,
enviar de nuevo, verificar publicado_en NULL, reiniciar broker y verificar
publicado_en no NULL. Consultar topic y cotejar event_id. Una caída entre
ACK Kafka y commit SQL puede repetir el mismo event_id: entrega al menos una
vez, no exactamente una vez. El consumidor de Fase 2 deberá deduplicar.
La estrategia FIFO puede bloquear un tenant si un evento falla permanentemente.
Establecer política de retención del outbox antes de uso productivo.

## Aceptación de WebSocket/ACK
- Dos usuarios autorizados, dos pestañas y conversación abierta.
- Envío REST y socket, recuperación tras desconexión (últimos 200 mensajes).
- Ocultar pestaña receptora: entrega sí, lectura no; al volver al foco, lectura.
- Repetir ACK y simular confirmaciones concurrentes: mismas fechas, un evento por transición.
- Emisor y usuario ajeno rechazados; UUID idéntico en dos tenants no cruza salas.
- JWT en primer frame, no en URL en cliente nuevo; vencimiento cierra socket.
- Compatibilidad query JWT temporal: revisar proxy/access logs y retirar cuando migren clientes.
- Lectura significa conversación activa y pestaña visible, no seguimiento ocular.
- Una sola instancia/worker de API para difusión en memoria.

## Criterio de salida
Registrar versiones, resultados y tiempos de todas las pruebas. Validar
PostgreSQL real y broker real, revisar conflictos con solji y comprobar
migraciones de cada tenant antes del PR. No afirmar que se pasó la validación
hasta ejecutar estos pasos. Fase 2 (LLM, herramientas, consumidor agente)
no implementada aquí.

## Registro local de validación (2026-11-30)

Resultados comunicados por el desarrollador sobre la rama de tesis antes de
integrar solji:

- Python 3.14.6, pytest 9.0.3: 30 pruebas de mensajería aprobadas (9,95 s).
- Vitest 5.1.0: 6 pruebas aprobadas; compilación Vite 7.3.2 exitosa (17,96 s).
- PostgreSQL local: cuatro tablas, UUID, JSONB, claves foráneas e índices.
  Cuatro sesiones concurrentes por ACK: una transición de entrega y una de
  lectura. Rollback de mensaje, outbox y actualización de conversación.
- En una copia desechable: downgrade de outbox y upgrade a head; se conservaron
  una conversación, dos participantes y un mensaje con sus ACK.
- Kafka 3.9.1 en Podman 5.4.2: 6 eventos distintos publicados y consumidos,
  cero pendientes, cuatro intentos fallidos registrados en un evento recuperado.
  Es una observación funcional, no una garantía de exactamente una vez.
- Medición puntual Kafka: 383,4 MB de RAM y 5,55 % de CPU; no es prueba de carga.

## Integración de solji

Se conserva el esquema UUID probado y se adaptan los tests del esquema de
enteros. La revisión homónima de solji nunca se aplicó en las dos bases locales
inspeccionadas (caguayo y caguayo_sa), que registran add_liquidacion_referencias,
rename_comision_gestion y renumerar_codigos_etl y no tienen tablas de mensajería.
Se conserva la revisión UUID; no se convierte automáticamente un esquema
legacy. Alembic rechaza explícitamente las tablas inglesas antiguas antes de
ejecutar migraciones. Cualquier otra instalación con ese esquema necesita una
reconciliación independiente sin stamp ni eliminación de datos.

Pendiente: probar upgrade sobre copias locales de ambas bases existentes, sin
tocar originales; repetir la suite de mensajería incluida la prueba adaptada,
compilar frontend y comprobar la interfaz con usuarios reales de prueba.
No se ha validado el despliegue productivo, ni se ha realizado el PR todavía.

### Corrección del grafo de migraciones

El upgrade sobre la primera copia local detectó un KeyError de Alembic en
pago_resultado_impuesto: el merge declaraba 15 padres, incluidos antecesores
transitivos (por ejemplo, merge_nomina_proyectos ya reúne pago_resultado_impuesto
y persona_etapa_pk_moneda). Se reduce el merge sin DDL a las tres cabezas
observadas, conservando los IDs y el DDL de las migraciones de mensajería.
Comprobar un único head y el test de grafo antes de repetir el upgrade sobre
las copias. La corrección todavía requiere validación local.

## Interfaz de mensajería

La lista devuelve un resumen autorizado por participante con nombres, alias,
contador de mensajes entrantes no leídos y vista previa de hasta 160 caracteres.
Se mantiene el contrato base de conversación y se agregan campos de respuesta.
La bandeja consulta cada 10 segundos mientras la página está visible y al
recuperar foco; el chat seleccionado conserva WebSocket y ACK. No se abren
sockets por todas las conversaciones. El contador procede de PostgreSQL, no
de incrementar eventos del socket, evitando duplicados por reconexiones.
Los títulos opcionales se conservan y el nombre del interlocutor se deriva
de los participantes. El asistente queda identificado, sin inferencia en Fase 1.
No hay nuevas migraciones. Pendiente validar cambios en navegador, pruebas
locales y compilación antes del PR. No se implementan notificaciones del SO,
modo oscuro global ni paginación de historial anterior a los últimos 200.

### Ajuste de layout y bases sin migrar

El traceback local confirma SQLSTATE 42P01 (tabla conversaciones inexistente).
Las rutas REST de mensajería responden 503 con instrucciones de migración ante
ese SQLSTATE; no crean tablas en peticiones ni silencian otros errores SQL.
La bandeja pausa la actualización automática ante 503 hasta un reintento manual.
El layout de /mensajeria ocupa la altura del contenedor principal; se elimina
el cálculo por viewport y el desplazamiento externo, dejando scroll interior.
El resto de los módulos conserva su comportamiento de scroll.
La migración debe realizarse explícitamente sobre el tenant correcto, después
de respaldarlo. Las pruebas previas se hicieron sobre copias, no los originales.
