
package com.example.todo_list.data

import androidx.room.Dao
import androidx.room.Delete
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Update
import kotlinx.coroutines.flow.Flow

@Dao
interface TaskDao {

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId
        ORDER BY createdAt DESC
    """)
    fun getAllTasks(userId: Int): Flow<List<Task>>

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId AND id = :taskId
    """)
    fun getTaskById(userId: Int, taskId: Int): Flow<Task?>

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId AND id = :taskId
        LIMIT 1
    """)
    suspend fun getTaskByIdOnce(userId: Int, taskId: Int): Task?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTask(task: Task): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTasks(tasks: List<Task>)

    @Update
    suspend fun updateTask(task: Task)

    @Delete
    suspend fun deleteTask(task: Task)

    @Query("""
        DELETE FROM tasks
        WHERE ownerUserId = :userId
    """)
    suspend fun deleteAllTasks(userId: Int)

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId AND isCompleted = 1
        ORDER BY createdAt DESC
    """)
    fun getCompletedTasks(userId: Int): Flow<List<Task>>

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId AND isCompleted = 0
        ORDER BY createdAt DESC
    """)
    fun getPendingTasks(userId: Int): Flow<List<Task>>

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId
        AND dueDate >= :start
        AND dueDate < :end
        ORDER BY isCompleted ASC, createdAt DESC
    """)
    fun getTasksBetween(
        userId: Int,
        start: Long,
        end: Long
    ): Flow<List<Task>>

    @Query("""
        SELECT COUNT(*) FROM tasks
        WHERE ownerUserId = :userId
    """)
    fun getTotalCount(userId: Int): Flow<Int>

    @Query("""
        SELECT COUNT(*) FROM tasks
        WHERE ownerUserId = :userId AND isCompleted = 1
    """)
    fun getCompletedCount(userId: Int): Flow<Int>

    @Query("""
        SELECT COUNT(DISTINCT category) FROM tasks
        WHERE ownerUserId = :userId
    """)
    fun getCategoriesCount(userId: Int): Flow<Int>

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId
        AND (
            title LIKE '%' || :query || '%'
            OR description LIKE '%' || :query || '%'
        )
        ORDER BY createdAt DESC
    """)
    fun searchTasks(
        userId: Int,
        query: String
    ): Flow<List<Task>>

    @Query("""
        UPDATE tasks
        SET isCompleted = :completed
        WHERE ownerUserId = :userId AND id = :taskId
    """)
    suspend fun setCompleted(
        userId: Int,
        taskId: Int,
        completed: Boolean
    )

    @Query("""
        SELECT * FROM tasks
        WHERE ownerUserId = :userId AND remoteId = :remoteId
        LIMIT 1
    """)
    suspend fun getTaskByRemoteId(
        userId: Int,
        remoteId: Int
    ): Task?

    // Pending operations

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertPendingOperation(operation: PendingOperation)

    @Query("""
        SELECT * FROM pending_operations
        WHERE ownerUserId = :userId
        ORDER BY id ASC
    """)
    suspend fun getPendingOperations(
        userId: Int
    ): List<PendingOperation>

    @Query("""
        SELECT * FROM pending_operations
        WHERE ownerUserId = :userId
        AND localTaskId = :localTaskId
        LIMIT 1
    """)
    suspend fun getPendingOperation(
        userId: Int,
        localTaskId: Int
    ): PendingOperation?

    @Query("""
        DELETE FROM pending_operations
        WHERE id = :operationId
    """)
    suspend fun deletePendingOperation(operationId: Int)

    @Query("""
        DELETE FROM pending_operations
        WHERE ownerUserId = :userId
        AND localTaskId = :localTaskId
    """)
    suspend fun deletePendingOperationForTask(
        userId: Int,
        localTaskId: Int
    )

    @Query("""
        UPDATE tasks
        SET remoteId = :remoteId
        WHERE ownerUserId = :userId AND id = :localTaskId
    """)
    suspend fun updateRemoteId(
        userId: Int,
        localTaskId: Int,
        remoteId: Int
    )

    @Query("""
        DELETE FROM tasks
        WHERE ownerUserId = :userId AND id = :localTaskId
    """)
    suspend fun deleteTaskById(
        userId: Int,
        localTaskId: Int
    )
}
