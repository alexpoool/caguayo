# Instrucciones de Caguayo Mobile

- La aplicación móvil debe funcionar offline y no depender de la API de Caguayo para autenticación, Inicio ni Administración.
- Respeta Kotlin, Jetpack Compose, Koin y la arquitectura por capas existente.
- Mantén separadas la base de caché de reportes y la base administrativa cifrada.
- Los datos de identidad, credenciales, sesiones y permisos solo pueden almacenarse en la base SQLCipher protegida con una clave envuelta por Android Keystore.
- Nunca almacenes contraseñas en claro, hashes reversibles, tokens de backend ni secretos en logs.
- Las contraseñas locales deben usar un algoritmo de derivación lento, salt aleatorio por usuario y comparación en tiempo constante.
- Los permisos se resuelven mediante códigos de funcionalidades asignados a grupos; los casos de uso deben comprobar autorización, no solo ocultar controles.
- No agregues sincronización ni llamadas HTTP a los flujos offline sin una decisión explícita de producto.
- Reutiliza componentes Compose y navegación adaptable; comprueba teléfonos, tabletas y orientación horizontal.
- Toda migración Room debe preservar los datos existentes. No uses fallbackToDestructiveMigration para datos de identidad o administración.
- Valida compilación y pruebas disponibles antes de cerrar cada cambio.

## Estándares obligatorios de estructura y calidad

### Documentación espejo
- Cada módulo debe mantener documentación técnica y funcional propia, organizada en paralelo con su implementación.
- Todo cambio de código debe actualizar en el mismo cambio la documentación afectada.
- La documentación debe describir el comportamiento real, arquitectura, entidades, flujos, validaciones, permisos y decisiones relevantes; no documentar funciones inexistentes.
- Una tarea no está terminada si falta actualizar la documentación correspondiente.

### Testing espejo 1:1
- La estructura de pruebas debe replicar la estructura de los archivos fuente: por cada archivo fuente que contenga lógica debe existir un archivo de pruebas correspondiente en la ruta equivalente bajo el árbol de tests.
- Mantén correspondencia de nombres entre archivo fuente y archivo de pruebas.
- Prueba comportamiento correcto, errores, validaciones, límites, permisos, persistencia y migraciones según corresponda.
- Los cambios de lógica deben incluir o actualizar sus pruebas espejo en el mismo cambio.
- No se considera terminado un cambio si faltan sus pruebas correspondientes o no se han ejecutado las verificaciones disponibles.

### Límite de tamaño de archivos
- Cada archivo de código escrito manualmente debe tener como máximo 80 líneas.
- Divide responsabilidades en clases, funciones, componentes y archivos pequeños y cohesivos; evita archivos monolíticos.
- No reduzcas legibilidad ni fragmentes artificialmente: cada archivo debe representar una responsabilidad clara.
- Los archivos generados automáticamente y los recursos de datos/binarios quedan fuera del límite; no introduzcas código generado manualmente para eludirlo.

### Convención de nombres de tablas
- Todas las tablas persistentes deben comenzar con el prefijo del módulo propietario.
- Formato: `<modulo>_<entidad>`; por ejemplo, `rrhh_empleados`, `ventas_facturas`, `inventario_productos`.
- Usa nombres consistentes, en minúsculas y snake_case. Las claves foráneas deben respetar las convenciones de nombres de sus tablas de origen.
- Aplica la convención también a entidades Room mediante el nombre explícito de tabla; no dependas de nombres implícitos.

### Precisión de dinero y cantidades
- Todos los importes monetarios y las cantidades medibles deben manejar y persistir exactamente dos posiciones decimales.
- En Kotlin utiliza `BigDecimal` para cálculos monetarios y evita `Float` o `Double` para representar dinero.
- Define precisión y escala explícitas en persistencia y conversiones; no redondees silenciosamente durante operaciones intermedias.
- Presenta los valores con dos decimales y separador decimal según la configuración regional. Las reglas de redondeo deben ser explícitas y probadas.

### Sistema centralizado de colores y temas
- Define los colores de la aplicación en archivos de tema dedicados; no disperses valores hexadecimales ni colores literales por pantallas o componentes.
- Mantén paletas semánticas separadas para modo claro y modo oscuro, con nombres por función (fondo, superficie, texto, borde, primario, error, éxito, etc.).
- Los componentes deben consumir los colores del tema y reaccionar al modo activo del sistema o a la preferencia configurada.
- Añadir o modificar colores requiere actualizar la definición centralizada, no crear excepciones locales sin justificación.

### Diseño adaptable: móviles y tablets
- Toda pantalla debe ser responsive y funcionar correctamente en teléfonos y tablets, tanto en orientación vertical como horizontal.
- Adapta navegación, columnas, formularios, diálogos, tablas, tarjetas, márgenes y densidad al espacio disponible; no te limites a escalar la interfaz del teléfono.
- Usa clases de tamaño de ventana o puntos de adaptación de Material 3 para decidir diseños compactos, medios y expandidos.
- Evita dimensiones rígidas que provoquen recortes, desplazamiento horizontal accidental o controles inaccesibles.
- Verifica visual y funcionalmente los flujos principales en teléfono y tablet, incluyendo orientación horizontal.
