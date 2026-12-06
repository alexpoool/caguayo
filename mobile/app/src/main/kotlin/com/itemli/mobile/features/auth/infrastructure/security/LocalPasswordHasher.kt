package com.itemli.mobile.features.auth.infrastructure.security

import android.util.Base64
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

/**
 * PBKDF2-HMAC-SHA256 con salt aleatorio por usuario. El formato almacenado
 * incluye algoritmo y coste para permitir futuras actualizaciones.
 */
class LocalPasswordHasher(
    private val iterations: Int = DEFAULT_ITERATIONS,
) {
    fun hash(password: CharArray): String {
        require(password.size >= MIN_PASSWORD_LENGTH) { "La contraseña debe tener al menos 10 caracteres" }
        val salt = ByteArray(SALT_SIZE).also(SecureRandom()::nextBytes)
        val derived = derive(password, salt, iterations)
        return listOf(
            ALGORITHM,
            iterations.toString(),
            Base64.encodeToString(salt, Base64.NO_WRAP),
            Base64.encodeToString(derived, Base64.NO_WRAP),
        ).joinToString("\\$")
    }

    fun verify(password: CharArray, encoded: String): Boolean {
        val parts = encoded.split("\\$")
        if (parts.size != 4 || parts[0] != ALGORITHM) return false
        val rounds = parts[1].toIntOrNull()?.takeIf { it in MIN_ITERATIONS..MAX_ITERATIONS } ?: return false
        return runCatching {
            val salt = Base64.decode(parts[2], Base64.NO_WRAP)
            val expected = Base64.decode(parts[3], Base64.NO_WRAP)
            val actual = derive(password, salt, rounds)
            MessageDigest.isEqual(expected, actual)
        }.getOrDefault(false)
    }

    private fun derive(password: CharArray, salt: ByteArray, rounds: Int): ByteArray {
        val spec = PBEKeySpec(password, salt, rounds, KEY_LENGTH_BITS)
        return try {
            SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                .generateSecret(spec)
                .encoded
        } finally {
            spec.clearPassword()
        }
    }

    companion object {
        private const val ALGORITHM = "pbkdf2-sha256"
        private const val DEFAULT_ITERATIONS = 310_000
        private const val MIN_ITERATIONS = 100_000
        private const val MAX_ITERATIONS = 2_000_000
        private const val MIN_PASSWORD_LENGTH = 10
        private const val SALT_SIZE = 16
        private const val KEY_LENGTH_BITS = 256
    }
}
