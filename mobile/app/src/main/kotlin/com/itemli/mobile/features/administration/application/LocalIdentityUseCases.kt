package com.itemli.mobile.features.administration.application

import com.itemli.mobile.features.administration.domain.LocalIdentityRepository
import com.itemli.mobile.features.administration.domain.LocalLoginResult
import com.itemli.mobile.features.administration.domain.LocalUser

class HasInitialAdministratorUseCase(private val repository: LocalIdentityRepository) {
    suspend operator fun invoke(): Boolean = repository.hasInitialAdministrator()
}

class CreateInitialAdministratorUseCase(private val repository: LocalIdentityRepository) {
    suspend operator fun invoke(
        identityNumber: String,
        firstName: String,
        firstSurname: String,
        alias: String,
        password: CharArray,
    ) = repository.createInitialAdministrator(identityNumber, firstName, firstSurname, alias, password)
}

class AuthenticateLocallyUseCase(private val repository: LocalIdentityRepository) {
    suspend operator fun invoke(alias: String, password: CharArray): LocalLoginResult =
        repository.authenticate(alias, password)
}

class RestoreLocalSessionUseCase(private val repository: LocalIdentityRepository) {
    suspend operator fun invoke(): LocalUser? = repository.restoreSession()
}

class LogoutLocallyUseCase(private val repository: LocalIdentityRepository) {
    suspend operator fun invoke() = repository.logout()
}
