
package com.example.todo_list.data

import com.example.todo_list.data.remote.TaskApi
import com.example.todo_list.data.remote.TaskCreateDto
import com.example.todo_list.data.remote.TaskDto
import com.example.todo_list.data.remote.TaskUpdateDto
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import retrofit2.HttpException

class TaskRepository(
    private val taskDao: TaskDao,
    private val taskApi: TaskApi,
    val userId: Int
) {

    val allTasks: Flow<List<Task>> = taskDao.getAllTasks(userId)
    val completedTasks: Flow<List<Task>> = taskDao.getCompletedTasks(userId)
    val pendingTasks: Flow<List<Task>> = taskDao.getPendingTasks(userId)
    val totalCount: Flow<Int> = taskDao.getTotalCount(userId)
    val completedCount: Flow<Int> = taskDao.getCompletedCount(userId)
    val categoriesCount: Flow<Int> = taskDao.getCategoriesCount(userId)

    fun getTaskById(taskId: Int): Flow<Task?> =
        taskDao.getTaskById(userId, taskId)

    fun getTasksBetween(start: Long, end: Long): Flow<List<Task>> =
        taskDao.getTasksBetween(userId, start, end)

    fun searchTasks(query: String): Flow<List<Task>> =
        taskDao.searchTasks(userId, query)

    suspend fun insertTask(task: Task): Task {
        val localTask = task.copy(
            id = 0,
            remoteId = null,
            ownerUserId = userId
        )

        val localId = taskDao.insertTask(localTask).toInt()

        val savedTask = localTask.copy(id = localId)

        taskDao.insertPendingOperation(
            savedTask.toOperation(PendingOperation.CREATE)
        )

        return savedTask
    }

    suspend fun updateTask(task: Task) {
        val updatedTask = task.copy(ownerUserId = userId)

        taskDao.updateTask(updatedTask)

        val existingOperation = taskDao.getPendingOperation(
            userId,
            task.id
        )

        val operationType =
            if (existingOperation?.operationType == PendingOperation.CREATE) {
                PendingOperation.CREATE
            } else {
                PendingOperation.UPDATE
            }

        taskDao.insertPendingOperation(
            updatedTask.toOperation(operationType)
        )
    }

    suspend fun deleteTask(task: Task) {
        if (task.remoteId == null) {
            // The task was created offline and never reached the server.
            taskDao.deletePendingOperationForTask(userId, task.id)
            taskDao.deleteTaskById(userId, task.id)
            return
        }

        taskDao.insertPendingOperation(
            task.toOperation(PendingOperation.DELETE)
        )

        taskDao.deleteTaskById(userId, task.id)
    }

    suspend fun deleteAllTasks() {
        val tasks = allTasks.first()

        tasks.forEach { task ->
            deleteTask(task)
        }
    }

    suspend fun setCompleted(taskId: Int, completed: Boolean) {
        val task = taskDao.getTaskByIdOnce(userId, taskId) ?: return
        updateTask(task.copy(isCompleted = completed))
    }

    /**
     * Upload queued changes first, then refresh tasks from the server.
     * Any network exception is propagated so WorkManager can retry.
     */
    suspend fun syncTasks() = syncMutex.withLock {

        val operations = taskDao.getPendingOperations(userId)

        for (operation in operations) {

            when (operation.operationType) {

                PendingOperation.CREATE -> {
                    val response = taskApi.createTask(
                        TaskCreateDto(
                            title = operation.title,
                            description = operation.description,
                            priority = operation.priority,
                            category = operation.category,
                            due_date = operation.dueDate,
                            is_completed = operation.isCompleted
                        )
                    )

                    taskDao.updateRemoteId(
                        userId,
                        operation.localTaskId,
                        response.id
                    )

                    taskDao.deletePendingOperation(operation.id)
                }

                PendingOperation.UPDATE -> {
                    val remoteId = operation.remoteTaskId
                        ?: taskDao.getTaskByIdOnce(
                            userId,
                            operation.localTaskId
                        )?.remoteId
                        ?: throw IllegalStateException(
                            "Cannot update task without a server ID."
                        )

                    val response = nullIfNotFound {
                        taskApi.updateTask(
                            remoteId,
                            TaskUpdateDto(
                                title = operation.title,
                                description = operation.description,
                                priority = operation.priority,
                                category = operation.category,
                                due_date = operation.dueDate,
                                is_completed = operation.isCompleted
                            )
                        )
                    }

                    if (response == null) {
                        // Deleted on the server (AI agent or another device).
                        taskDao.deleteTaskById(userId, operation.localTaskId)
                        taskDao.deletePendingOperation(operation.id)
                        continue
                    }

                    val currentTask = taskDao.getTaskByIdOnce(
                        userId,
                        operation.localTaskId
                    )

                    if (currentTask != null) {
                        taskDao.updateTask(
                            response.toLocalTask(
                                userId = userId,
                                localId = currentTask.id
                            )
                        )
                    }

                    taskDao.deletePendingOperation(operation.id)
                }

                PendingOperation.DELETE -> {
                    val remoteId = operation.remoteTaskId
                        ?: throw IllegalStateException(
                            "Delete operation has no server ID."
                        )

                    // Already gone on the server counts as deleted.
                    nullIfNotFound { taskApi.deleteTask(remoteId) }

                    taskDao.deletePendingOperation(operation.id)
                }
            }
        }

        // Download server tasks after queued operations succeed.
        val remoteTasks = taskApi.getTasks()

        for (dto in remoteTasks) {
            val existing = taskDao.getTaskByRemoteId(userId, dto.id)

            if (existing != null) {
                val pending = taskDao.getPendingOperation(
                    userId,
                    existing.id
                )

                // Do not overwrite a task with a pending local update.
                if (pending != null) continue
            }

            taskDao.insertTask(
                dto.toLocalTask(
                    userId = userId,
                    localId = existing?.id ?: 0
                )
            )
        }

        // Remove synced tasks that the AI agent or another device deleted.
        val remoteIds = remoteTasks.map { it.id }.toSet()

        for (task in allTasks.first()) {
            if (
                task.remoteId != null &&
                task.remoteId !in remoteIds &&
                taskDao.getPendingOperation(userId, task.id) == null
            ) {
                taskDao.deleteTaskById(userId, task.id)
            }
        }
    }

    private suspend fun <T : Any> nullIfNotFound(call: suspend () -> T): T? =
        try {
            call()
        } catch (e: HttpException) {
            if (e.code() == 404) null else throw e
        }

    private fun Task.toOperation(
        type: String
    ) = PendingOperation(
        ownerUserId = userId,
        localTaskId = id,
        remoteTaskId = remoteId,
        operationType = type,
        title = title,
        description = description,
        priority = priority,
        category = category,
        dueDate = dueDate,
        isCompleted = isCompleted,
        createdAt = createdAt
    )

    private fun TaskDto.toLocalTask(
        userId: Int,
        localId: Int = 0
    ) = Task(
        id = localId,
        title = title,
        description = description,
        priority = priority,
        category = category,
        dueDate = dueDate,
        isCompleted = isCompleted,
        createdAt = createdAt,
        remoteId = id,
        ownerUserId = userId
    )

    private companion object {
        // The worker and the screens use separate repositories. Two syncs at
        // once would upload the same queued task twice.
        val syncMutex = Mutex()
    }
}
