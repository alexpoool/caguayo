package com.itemli.mobile.features.administration.infrastructure

import androidx.room.withTransaction
import com.itemli.mobile.features.administration.domain.LocalIdentityRepository
import com.itemli.mobile.features.administration.domain.LocalLoginResult
import com.itemli.mobile.features.administration.domain.LocalUser
import com.itemli.mobile.features.administration.infrastructure.local.AdministrationDatabase
import com.itemli.mobile.features.administration.infrastructure.local.LocalGroupEntity
import com.itemli.mobile.features.administration.infrastructure.local.LocalGroupFeatureEntity
import com.itemli.mobile.features.administration.infrastructure.local.LocalSessionEntity
import com.itemli.mobile.features.administration.infrastructure.local.LocalUserEntity
import com.itemli.mobile.features.auth.infrastructure.security.LocalPasswordHasher

class LocalIdentityRepositoryImpl(
    private val database: AdministrationDatabase,
    private val passwordHasher: LocalPasswordHasher,
) : LocalIdentityRepository {
    private val dao = database.identityDao()

    override suspend fun hasInitialAdministrator(): Boolean = dao.userCount() > 0

    override suspend fun createInitialAdministrator(
        identityNumber: String,
        firstName: String,
        firstSurname: String,
        alias: String,
        password: CharArray,
    ) {
        require(identityNumber.isNotBlank()) { "El documento de identidad es obligatorio" }
        require(firstName.isNotBlank() && firstSurname.isNotBlank()) { "El nombre y el primer apellido son obligatorios" }
        require(alias.isNotBlank()) { "El alias es obligatorio" }

        val passwordHash = try {
            passwordHasher.hash(password)
        } finally {
            password.fill('\u0000')
        }
        database.withTransaction {
            check(dao.userCount() == 0) { "La configuración inicial ya fue completada" }

            val adminGroupId = dao.insertGroup(
                LocalGroupEntity(
                    code = "SYSTEM_ADMIN",
                    name = "Administrador del dispositivo",
                    description = "Administración local de esta instalación",
                    isSystem = true,
                ),
            )

            val featureDefinitions = listOf(
                Triple("home.open", "Acceso a Inicio", "core"),
                Triple("administration.open", "Acceso a Administración", "administration"),
                Triple("administration.users.manage", "Gestionar usuarios", "administration"),
                Triple("administration.groups.manage", "Gestionar grupos y permisos", "administration"),
                Triple("administration.dependencies.manage", "Gestionar dependencias", "administration"),
                Triple("settings.manage", "Gestionar ajustes", "core"),
                Triple("profile.manage", "Gestionar perfil", "core"),
            )

            val featureIds = featureDefinitions.map { (code, name, module) ->
                dao.insertFeature(
                    com.itemli.mobile.features.administration.infrastructure.local.LocalFeatureEntity(
                        code = code,
                        name = name,
                        module = module,
                    ),
                )
            }
            dao.insertGroupFeatures(
                featureIds.filter { it > 0 }.map { LocalGroupFeatureEntity(adminGroupId, it) },
            )

            dao.insertUser(
                LocalUserEntity(
                    identityNumber = identityNumber.trim(),
                    firstName = firstName.trim(),
                    firstSurname = firstSurname.trim(),
                    alias = alias.trim(),
                    passwordHash = passwordHash,
                    groupId = adminGroupId,
                    systemAdministrator = true,
                ),
            )
        }
    }

    override suspend fun authenticate(alias: String, password: CharArray): LocalLoginResult {
        val user = dao.findUserByAlias(alias.trim()) ?: return LocalLoginResult.InvalidCredentials
        if (!user.active) return LocalLoginResult.UserDisabled
        val passwordMatches = try {
            passwordHasher.verify(password, user.passwordHash)
        } finally {
            password.fill('\u0000')
        }
        if (!passwordMatches) return LocalLoginResult.InvalidCredentials

        val group = dao.findGroup(user.groupId) ?: return LocalLoginResult.InvalidCredentials
        val now = System.currentTimeMillis()
        dao.saveSession(LocalSessionEntity(userId = user.id, createdAt = now, lastAccessAt = now))
        return LocalLoginResult.Authenticated(user.toDomain(group.name, dao.featureCodesForGroup(group.id).toSet()))
    }

    override suspend fun restoreSession(): LocalUser? {
        val session = dao.currentSession() ?: return null
        val user = dao.findUserById(session.userId) ?: return null
        if (!user.active) {
            dao.clearSession()
            return null
        }
        val group = dao.findGroup(user.groupId) ?: return null
        dao.touchSession(System.currentTimeMillis())
        return user.toDomain(group.name, dao.featureCodesForGroup(group.id).toSet())
    }

    override suspend fun logout() = dao.clearSession()

    private fun LocalUserEntity.toDomain(groupName: String, features: Set<String>) = LocalUser(
        id = id,
        alias = alias,
        fullName = listOfNotNull(firstName, firstSurname, secondSurname).joinToString(" "),
        groupName = groupName,
        systemAdministrator = systemAdministrator,
        featureCodes = features,
    )
}
