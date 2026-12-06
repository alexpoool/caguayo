package com.itemli.mobile.features.administration.domain

data class LocalUser(
    val id: Long,
    val alias: String,
    val fullName: String,
    val groupName: String,
    val systemAdministrator: Boolean,
    val featureCodes: Set<String>,
)

sealed interface LocalLoginResult {
    data class Authenticated(val user: LocalUser) : LocalLoginResult
    data object InvalidCredentials : LocalLoginResult
    data object UserDisabled : LocalLoginResult
}

interface LocalIdentityRepository {
    suspend fun hasInitialAdministrator(): Boolean
    suspend fun createInitialAdministrator(
        identityNumber: String,
        firstName: String,
        firstSurname: String,
        alias: String,
        password: CharArray,
    )
    suspend fun authenticate(alias: String, password: CharArray): LocalLoginResult
    suspend fun restoreSession(): LocalUser?
    suspend fun logout()
}
