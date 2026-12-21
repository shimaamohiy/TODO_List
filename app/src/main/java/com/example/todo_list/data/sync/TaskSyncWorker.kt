
package com.example.todo_list.data.sync

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.example.todo_list.data.TaskDatabase
import com.example.todo_list.data.TaskRepository
import com.example.todo_list.data.remote.RetrofitClient

class TaskSyncWorker(
    context: Context,
    params: WorkerParameters
) : CoroutineWorker(context, params) {

    override suspend fun doWork(): Result {
        val userId = inputData.getInt(KEY_USER_ID, -1)

        if (userId <= 0) {
            return Result.failure()
        }

        return try {
            RetrofitClient.initialize(applicationContext)

            val database = TaskDatabase.getDatabase(applicationContext)

            val repository = TaskRepository(
                taskDao = database.taskDao(),
                taskApi = RetrofitClient.taskApi,
                userId = userId
            )

            repository.syncTasks()

            Result.success()

        } catch (e: Exception) {
            e.printStackTrace()
            Result.retry()
        }
    }

    companion object {
        const val KEY_USER_ID = "sync_user_id"
        const val UNIQUE_WORK_PREFIX = "task_sync_user_"
    }
}
