
package com.example.todo_list.viewmodel

import android.content.Context
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.todo_list.data.Task
import com.example.todo_list.data.TaskRepository
import com.example.todo_list.data.sync.TaskSyncScheduler
import com.example.todo_list.notifications.NotificationHelper
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.util.Calendar

class TaskViewModel(
    private val repository: TaskRepository,
    private val context: Context? = null
) : ViewModel() {

    init {
        scheduleSync()
    }

    private fun scheduleSync() {
        context?.let { ctx ->
            TaskSyncScheduler.schedule(
                context = ctx,
                userId = repository.userId
            )
        }
    }

    fun syncTasks() {
        viewModelScope.launch {
            try {
                repository.syncTasks()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    val allTasks: StateFlow<List<Task>> =
        repository.allTasks.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            emptyList()
        )

    val completedTasks: StateFlow<List<Task>> =
        repository.completedTasks.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            emptyList()
        )

    val pendingTasks: StateFlow<List<Task>> =
        repository.pendingTasks.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            emptyList()
        )

    val totalCount =
        repository.totalCount.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            0
        )

    val completedCount =
        repository.completedCount.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            0
        )

    val projectsCount =
        repository.categoriesCount.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            0
        )

    val progress: StateFlow<Float> =
        combine(completedCount, totalCount) { done, total ->
            if (total == 0) 0f else done.toFloat() / total
        }.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            0f
        )

    val searchQuery = MutableStateFlow("")

    fun updateSearch(query: String) {
        searchQuery.value = query
    }

    val selectedPriority = MutableStateFlow("All")
    val selectedCategory = MutableStateFlow("All")

    fun updatePriority(priority: String) {
        selectedPriority.value = priority
    }

    fun updateCategory(category: String) {
        selectedCategory.value = category
    }

    fun clearFilters() {
        searchQuery.value = ""
        selectedPriority.value = "All"
        selectedCategory.value = "All"
    }

    val filteredTasks: StateFlow<List<Task>> =
        combine(
            allTasks,
            searchQuery,
            selectedPriority,
            selectedCategory
        ) { tasks, query, priority, category ->

            tasks.filter { task ->

                val matchesSearch =
                    task.title.contains(query, ignoreCase = true) ||
                            task.description.contains(query, ignoreCase = true)

                val matchesPriority =
                    priority == "All" ||
                            task.priority.equals(priority, ignoreCase = true)

                val matchesCategory =
                    category == "All" ||
                            task.category.equals(category, ignoreCase = true)

                matchesSearch && matchesPriority && matchesCategory
            }

        }.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            emptyList()
        )

    private val selectedDay =
        MutableStateFlow(startOfDay(System.currentTimeMillis()))

    @OptIn(ExperimentalCoroutinesApi::class)
    val tasksForSelectedDay: StateFlow<List<Task>> =
        selectedDay.flatMapLatest { start ->
            repository.getTasksBetween(
                start,
                nextDay(start)
            )
        }.stateIn(
            viewModelScope,
            SharingStarted.WhileSubscribed(5000),
            emptyList()
        )

    fun selectDay(dayStart: Long) {
        selectedDay.value = dayStart
    }

    fun insertTask(
        task: Task,
        targetContext: Context? = context,
        onInserted: ((Task) -> Unit)? = null
    ) {
        viewModelScope.launch {
            try {
                // Save locally first. No internet is required.
                val insertedTask = repository.insertTask(task)

                targetContext?.let { ctx ->
                    NotificationHelper.scheduleReminder(ctx, insertedTask)
                }

                scheduleSync()

                onInserted?.invoke(insertedTask)

            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun updateTask(
        task: Task,
        targetContext: Context? = context
    ) {
        viewModelScope.launch {
            try {
                // Update Room and queue the operation.
                repository.updateTask(task)

                targetContext?.let { ctx ->
                    if (task.isCompleted) {
                        NotificationHelper.cancelReminder(ctx, task.id)
                    } else {
                        NotificationHelper.scheduleReminder(ctx, task)
                    }
                }

                scheduleSync()

            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun deleteTask(
        task: Task,
        targetContext: Context? = context
    ) {
        viewModelScope.launch {
            try {
                // Delete locally and queue remote deletion.
                repository.deleteTask(task)

                targetContext?.let { ctx ->
                    NotificationHelper.cancelReminder(ctx, task.id)
                }

                scheduleSync()

            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun deleteAllTasks() {
        viewModelScope.launch {
            try {
                repository.deleteAllTasks()
                scheduleSync()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun toggleCompleted(
        task: Task,
        targetContext: Context? = context
    ) {
        viewModelScope.launch {
            val updatedTask = task.copy(
                isCompleted = !task.isCompleted
            )

            try {
                repository.updateTask(updatedTask)

                targetContext?.let { ctx ->
                    if (updatedTask.isCompleted) {
                        NotificationHelper.cancelReminder(ctx, task.id)
                    } else {
                        NotificationHelper.scheduleReminder(ctx, updatedTask)
                    }
                }

                scheduleSync()

            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun search(query: String): Flow<List<Task>> =
        repository.searchTasks(query)

    fun getTaskById(taskId: Int): Flow<Task?> =
        repository.getTaskById(taskId)

    private fun startOfDay(time: Long): Long {
        return Calendar.getInstance().apply {
            timeInMillis = time
            set(Calendar.HOUR_OF_DAY, 0)
            set(Calendar.MINUTE, 0)
            set(Calendar.SECOND, 0)
            set(Calendar.MILLISECOND, 0)
        }.timeInMillis
    }

    private fun nextDay(start: Long): Long {
        return Calendar.getInstance().apply {
            timeInMillis = start
            add(Calendar.DAY_OF_YEAR, 1)
        }.timeInMillis
    }
}
