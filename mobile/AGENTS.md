# Instrucciones de la aplicación mobile

- Respeta Kotlin, Jetpack Compose y Koin, así como la arquitectura existente.
- Mantén la aplicación como cliente de consulta de reportes; no traslades lógica administrativa del ERP al móvil.
- Reutiliza clientes HTTP, modelos, repositorios y componentes Compose existentes.
- Gestiona estados de carga, error, vacío y datos en caché de forma explícita.
- No registres contraseñas, tokens ni información sensible.
- Comprueba compatibilidad de pantallas pequeñas, tabletas y orientación horizontal.
- Valida compilación y pruebas disponibles antes de cerrar el cambio.
