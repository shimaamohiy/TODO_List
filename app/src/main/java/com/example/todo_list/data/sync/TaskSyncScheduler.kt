
package com.example.todo_list.data.sync

import android.content.Context
import androidx.work.Constraints
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.workDataOf

object TaskSyncScheduler {

    fun schedule(context: Context, userId: Int) {

        val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build()

        val request = OneTimeWorkRequestBuilder<TaskSyncWorker>()
            .setConstraints(constraints)
            .setInputData(
                workDataOf(
                    TaskSyncWorker.KEY_USER_ID to userId
                )
            )
            .build()

        WorkManager.getInstance(context).enqueueUniqueWork(
            TaskSyncWorker.UNIQUE_WORK_PREFIX + userId,
            ExistingWorkPolicy.APPEND_OR_REPLACE,
            request
        )
    }
}
