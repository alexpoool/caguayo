package com.itemli.mobile.features.administration.infrastructure.local

import androidx.room.Database
import androidx.room.RoomDatabase

/**
 * Base de datos separada y cifrada para identidad, permisos y administración.
 * La caché de reportes existente permanece en itemli.db y no se migra aquí.
 */
@Database(
    entities = [
        LocalGroupEntity::class,
        LocalFeatureEntity::class,
        LocalGroupFeatureEntity::class,
        LocalDependencyEntity::class,
        LocalUserEntity::class,
        LocalSessionEntity::class,
    ],
    version = 1,
    exportSchema = false,
)
abstract class AdministrationDatabase : RoomDatabase() {
    abstract fun identityDao(): LocalIdentityDao

    companion object {
        const val NAME = "caguayo_secure.db"
    }
}
