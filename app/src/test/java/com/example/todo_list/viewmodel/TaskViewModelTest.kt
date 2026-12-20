package com.example.todo_list.viewmodel

import com.example.todo_list.data.Task
import com.example.todo_list.data.TaskRepository
import com.example.todo_list.util.MainDispatcherRule
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.launchIn
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.mockito.kotlin.mock
import org.mockito.kotlin.verify
import org.mockito.kotlin.whenever

@OptIn(ExperimentalCoroutinesApi::class)
class TaskViewModelTest {

    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val study = Task(
        id = 1, title = "Study Kotlin", priority = "High", category = "Study", isCompleted = true
    )
    private val gym = Task(id = 2, title = "Gym", priority = "Low", category = "Health")

    private val repository: TaskRepository = mock()

    @Before
    fun setUp() {
        whenever(repository.allTasks).thenReturn(MutableStateFlow(listOf(study, gym)))
        whenever(repository.completedTasks).thenReturn(MutableStateFlow(listOf(study)))
        whenever(repository.pendingTasks).thenReturn(MutableStateFlow(listOf(gym)))
        whenever(repository.totalCount).thenReturn(MutableStateFlow(2))
        whenever(repository.completedCount).thenReturn(MutableStateFlow(1))
        whenever(repository.categoriesCount).thenReturn(MutableStateFlow(2))
    }

    /** filteredTasks only updates while something is collecting it. */
    private fun TestScope.observedViewModel() = TaskViewModel(repository).also {
        it.filteredTasks.launchIn(backgroundScope)
        it.progress.launchIn(backgroundScope)
        advanceUntilIdle()
    }

    @Test
    fun `search, priority and category narrow the list and clearFilters resets it`() =
        runTest(mainDispatcherRule.testDispatcher) {
            val viewModel = observedViewModel()
            assertEquals(listOf(study, gym), viewModel.filteredTasks.value)

            viewModel.updateSearch("kotlin")
            advanceUntilIdle()
            assertEquals(listOf(study), viewModel.filteredTasks.value)

            viewModel.updatePriority("Low")
            advanceUntilIdle()
            assertEquals(emptyList<Task>(), viewModel.filteredTasks.value)

            viewModel.clearFilters()
            viewModel.updateCategory("Health")
            advanceUntilIdle()
            assertEquals(listOf(gym), viewModel.filteredTasks.value)
        }

    @Test
    fun `progress is the completed share of all tasks`() =
        runTest(mainDispatcherRule.testDispatcher) {
            assertEquals(0.5f, observedViewModel().progress.value)
        }

    @Test
    fun `toggleCompleted saves the task with the opposite state`() =
        runTest(mainDispatcherRule.testDispatcher) {
            TaskViewModel(repository).toggleCompleted(gym)
            advanceUntilIdle()

            verify(repository).updateTask(gym.copy(isCompleted = true))
        }

    @Test
    fun `deleteTask is passed to the repository`() =
        runTest(mainDispatcherRule.testDispatcher) {
            TaskViewModel(repository).deleteTask(gym)
            advanceUntilIdle()

            verify(repository).deleteTask(gym)
        }
}
