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
