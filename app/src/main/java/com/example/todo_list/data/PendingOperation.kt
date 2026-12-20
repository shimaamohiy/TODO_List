
package com.example.todo_list.data

import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey

@Entity(
    tableName = "pending_operations",
    indices = [
        Index(
            value = ["ownerUserId", "localTaskId"],
            unique = true
        )
    ]
)
data class PendingOperation(
    @PrimaryKey(autoGenerate = true)
    val id: Int = 0,

    val ownerUserId: Int,
    val localTaskId: Int,
    val remoteTaskId: Int? = null,

    // CREATE, UPDATE, DELETE
    val operationType: String,

    val title: String,
    val description: String,
    val priority: String,
    val category: String,
    val dueDate: Long?,
    val isCompleted: Boolean,
    val createdAt: Long
) {
    companion object {
        const val CREATE = "CREATE"
        const val UPDATE = "UPDATE"
        const val DELETE = "DELETE"
    }
}
