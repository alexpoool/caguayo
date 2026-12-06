package com.itemli.mobile.features.administration.infrastructure.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Transaction

@Dao
interface LocalIdentityDao {
    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertGroup(group: LocalGroupEntity): Long

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertFeature(feature: LocalFeatureEntity): Long

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertGroupFeatures(items: List<LocalGroupFeatureEntity>)

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertUser(user: LocalUserEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun saveSession(session: LocalSessionEntity)

    @Query("SELECT COUNT(*) FROM local_users")
    suspend fun userCount(): Int

    @Query("SELECT * FROM local_users WHERE alias = :alias COLLATE NOCASE LIMIT 1")
    suspend fun findUserByAlias(alias: String): LocalUserEntity?

    @Query("SELECT * FROM local_groups WHERE id = :groupId LIMIT 1")
    suspend fun findGroup(groupId: Long): LocalGroupEntity?

    @Query("""
        SELECT f.code FROM local_features f
        INNER JOIN local_group_features gf ON gf.featureId = f.id
        WHERE gf.groupId = :groupId ORDER BY f.module, f.name
    """)
    suspend fun featureCodesForGroup(groupId: Long): List<String>

    @Query("SELECT * FROM local_sessions WHERE id = 1 LIMIT 1")
    suspend fun currentSession(): LocalSessionEntity?

    @Query("DELETE FROM local_sessions")
    suspend fun clearSession()

    @Query("UPDATE local_sessions SET lastAccessAt = :timestamp WHERE id = 1")
    suspend fun touchSession(timestamp: Long)

    @Query("UPDATE local_users SET active = :active WHERE id = :userId")
    suspend fun setUserActive(userId: Long, active: Boolean)

    @Query("SELECT * FROM local_users WHERE id = :userId LIMIT 1")
    suspend fun findUserById(userId: Long): LocalUserEntity?

    @Transaction
    suspend fun clearLocalSession() = clearSession()
}
