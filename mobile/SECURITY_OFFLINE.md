# Seguridad offline de Caguayo Mobile

## Límites de confianza

- La base de identidad y administración vive en `caguayo_secure.db`, cifrada con SQLCipher.
- La clave aleatoria de SQLCipher se almacena únicamente envuelta con AES-256-GCM mediante una clave no exportable de Android Keystore.
- Las contraseñas locales se derivan con PBKDF2-HMAC-SHA256, salt aleatorio de 16 bytes y 310 000 iteraciones. Nunca se almacenan contraseñas en claro.
- La caché de reportes existente permanece separada en `itemli.db`; no debe utilizarse para usuarios, credenciales ni permisos.
- La autorización offline se basa en códigos de funcionalidades asignados al grupo local. Las pantallas no sustituyen las comprobaciones en los casos de uso.

## Configuración inicial

La primera cuenta administradora se crea una sola vez cuando no existen usuarios. No se distribuyen credenciales predeterminadas. La operación es transaccional y la creación posterior queda bloqueada.

## Recuperación y copias

La clave de base de datos depende de Android Keystore. Restaurar solo las preferencias cifradas en otro dispositivo no permite recuperar la base de datos. Una futura función de copia/restauración deberá exportar un respaldo cifrado con una clave de recuperación definida por el usuario; no se debe copiar el archivo SQLCipher ni su clave envuelta como si fueran portables.

## Migraciones

La base administrativa cifrada es un archivo nuevo y separado. No se abre ni se modifica la antigua caché `itemli.db`, evitando intentar leer con SQLCipher una base SQLite creada sin cifrado.
