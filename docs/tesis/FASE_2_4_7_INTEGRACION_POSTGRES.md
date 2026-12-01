# Fase 2.4.7 — Integración PostgreSQL y controles de acceso

## Alcance

El script scripts/validar_agente_postgres.py prueba el adaptador real,
el catálogo y el orquestador fundamentado contra PostgreSQL local, con
datos totalmente sintéticos. La generación usa un proveedor guionizado,
no Qwen; no mide calidad de lenguaje ni rendimiento del modelo.

No importa el conftest de las pruebas generales, no ejecuta Alembic, no
copia bases de negocio ni modifica .env. Crea dos bases nuevas con nombres
aleatorios desde template0 y un esquema mínimo de las columnas consumidas
por el adaptador. No certifica las migraciones ni el esquema integral del ERP.
Se necesitan permisos CONNECT a postgres y CREATEDB para el rol local
configurado. Se cierra el pool y se eliminan solamente las bases creadas
por la ejecución; si falla el borrado se informa el nombre temporal.
No se usa FORCE, DROP IF EXISTS sobre nombres suministrados, ni superusuario
como requisito. Una interrupción abrupta puede dejar bases temporales.

## Ejecución

Desde backend, con PostgreSQL local activo:

    uv run --no-sync python -m scripts.validar_agente_postgres

Lee AGENT_TEST_DATABASE_URL (preferida), DATABASE_URL del entorno o
DATABASE_URL del .env sin modificarlo. Solo admite conexión PostgreSQL
local por TCP y sin opciones de URL. Se conecta a la base de mantenimiento
postgres para crear las bases vacías; no abre la base original de la URL.
No pasar credenciales como argumento de línea de comandos ni publicar
la URL de conexión. Si el rol no tiene CREATEDB, usar un rol local de
pruebas con ese permiso, sin elevar privilegios del usuario de producción.

## Comprobaciones (11 grupos)

1. Permisos reales por grupo; stock exige ambos permisos.
2. JWT inválido/expirado, sesión expirada y usuario incorrecto.
3. Consultas por ID, registros ausentes y proyecciones mínimas.
4. Búsquedas acotadas, comodines literales, inyección como texto y fechas.
5. Conteos, moneda, precisión decimal y distinción cero/inexistencia.
6. Existencias: consignación excluye movimientos; solo confirmados;
   cero y producto ausente.
7. Aislamiento entre dos bases con IDs coincidentes; detección de conexión
   físicamente incorrecta incluso si el ContextVar coincide.
8. Transacción READ ONLY y REPEATABLE READ; intento real de UPDATE
   rechazado con SQLSTATE 25006 y valor original conservado.
9. Flujo fundamentado con citas de evidencia recuperada de PostgreSQL.
10. Revocación de permiso mientras el modelo genera; respuesta descartada.
11. Revocación de sesión y nueva comprobación de permisos.

## Límites pendientes

Estas pruebas no demuestran reglas de autorización por dependencia o fila
de una instalación real, ni confirman que el estado de los contratos se
corresponda con una taxonomía empresarial concreta. Stock se limita al
ámbito del tenant y no se habilita en producción hasta confirmar el
alcance de permisos. La prueba con modelo real, las preguntas de referencia
y la medición de RAM y latencia son pasos posteriores. La ejecución
exitosa debe registrarse con la salida AGENT POSTGRES OK y el commit
validado; no darla por aprobada antes de ejecutarla.
