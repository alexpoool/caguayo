package com.itemli.mobile.features.administration.infrastructure.local

import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.Index
import androidx.room.PrimaryKey

@Entity(tableName = "local_groups", indices = [Index(value = ["code"], unique = true)])
data class LocalGroupEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val code: String,
    val name: String,
    val description: String? = null,
    val isSystem: Boolean = false,
)

@Entity(
    tableName = "local_features",
    indices = [Index(value = ["code"], unique = true)],
)
data class LocalFeatureEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val code: String,
    val name: String,
    val module: String,
)

@Entity(
    tableName = "local_group_features",
    primaryKeys = ["groupId", "featureId"],
    foreignKeys = [
        ForeignKey(entity = LocalGroupEntity::class, parentColumns = ["id"], childColumns = ["groupId"], onDelete = ForeignKey.CASCADE),
        ForeignKey(entity = LocalFeatureEntity::class, parentColumns = ["id"], childColumns = ["featureId"], onDelete = ForeignKey.CASCADE),
    ],
    indices = [Index("featureId")],
)
data class LocalGroupFeatureEntity(
    val groupId: Long,
    val featureId: Long,
)

@Entity(
    tableName = "local_dependencies",
    indices = [Index(value = ["code"], unique = true)],
)
data class LocalDependencyEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val code: String,
    val name: String,
    val parentId: Long? = null,
    val description: String? = null,
)

@Entity(
    tableName = "local_users",
    foreignKeys = [
        ForeignKey(entity = LocalGroupEntity::class, parentColumns = ["id"], childColumns = ["groupId"], onDelete = ForeignKey.RESTRICT),
        ForeignKey(entity = LocalDependencyEntity::class, parentColumns = ["id"], childColumns = ["dependencyId"], onDelete = ForeignKey.SET_NULL),
    ],
    indices = [
        Index(value = ["alias"], unique = true),
        Index("groupId"),
        Index("dependencyId"),
    ],
)
data class LocalUserEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val identityNumber: String,
    val firstName: String,
    val firstSurname: String,
    val secondSurname: String? = null,
    val position: String? = null,
    val alias: String,
    val passwordHash: String,
    val groupId: Long,
    val dependencyId: Long? = null,
    val active: Boolean = true,
    val systemAdministrator: Boolean = false,
    val createdAt: Long = System.currentTimeMillis(),
)

@Entity(
    tableName = "local_sessions",
    foreignKeys = [
        ForeignKey(entity = LocalUserEntity::class, parentColumns = ["id"], childColumns = ["userId"], onDelete = ForeignKey.CASCADE),
    ],
    indices = [Index("userId")],
)
data class LocalSessionEntity(
    @PrimaryKey val id: Int = 1,
    val userId: Long,
    val createdAt: Long,
    val lastAccessAt: Long,
)
