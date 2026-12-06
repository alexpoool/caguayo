package com.itemli.mobile.app.di

import androidx.room.Room
import com.itemli.mobile.features.administration.domain.LocalIdentityRepository
import com.itemli.mobile.features.administration.infrastructure.LocalIdentityRepositoryImpl
import com.itemli.mobile.features.administration.infrastructure.local.AdministrationDatabase
import com.itemli.mobile.features.auth.infrastructure.security.LocalPasswordHasher
import com.itemli.mobile.shared.infrastructure.SecureDatabaseKeyStore
import net.zetetic.database.sqlcipher.SupportOpenHelperFactory
import org.koin.android.ext.koin.androidApplication
import org.koin.core.module.Module
import org.koin.dsl.module

/**
 * Infraestructura local protegida: no depende de Retrofit ni de la sesión HTTP.
 */
val offlineSecurityModule: Module = module {
    single { SecureDatabaseKeyStore(androidApplication()) }
    single {
        val passphrase = get<SecureDatabaseKeyStore>().getOrCreatePassphrase()
        Room.databaseBuilder(
            androidApplication(),
            AdministrationDatabase::class.java,
            AdministrationDatabase.NAME,
        )
            .openHelperFactory(SupportOpenHelperFactory(passphrase))
            .build()
    }
    single { get<AdministrationDatabase>().identityDao() }
    single { LocalPasswordHasher() }
    single<LocalIdentityRepository> {
        LocalIdentityRepositoryImpl(
            database = get(),
            passwordHasher = get(),
        )
    }
}
