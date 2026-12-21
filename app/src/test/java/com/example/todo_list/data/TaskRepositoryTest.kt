package com.example.todo_list.data

import com.example.todo_list.data.remote.TaskApi
import com.example.todo_list.data.remote.TaskCreateDto
import com.example.todo_list.data.remote.TaskDto
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.mockito.kotlin.any
import org.mockito.kotlin.anyOrNull
import org.mockito.kotlin.argumentCaptor
import org.mockito.kotlin.mock
import org.mockito.kotlin.never
import org.mockito.kotlin.verify
import org.mockito.kotlin.whenever
import java.io.IOException
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.mockito.kotlin.eq
import retrofit2.HttpException
import retrofit2.Response

@OptIn(ExperimentalCoroutinesApi::class)
class TaskRepositoryTest {

    private val userId = 7
    private val taskDao: TaskDao = mock()
    private val taskApi: TaskApi = mock()
    private lateinit var repository: TaskRepository

    @Before
    fun setUp() {
        // The repository reads these flows when it is created.
        whenever(taskDao.getAllTasks(userId)).thenReturn(flowOf(emptyList()))
        whenever(taskDao.getCompletedTasks(userId)).thenReturn(flowOf(emptyList()))
        whenever(taskDao.getPendingTasks(userId)).thenReturn(flowOf(emptyList()))
        whenever(taskDao.getTotalCount(userId)).thenReturn(flowOf(0))
        whenever(taskDao.getCompletedCount(userId)).thenReturn(flowOf(0))
        whenever(taskDao.getCategoriesCount(userId)).thenReturn(flowOf(0))

        repository = TaskRepository(taskDao, taskApi, userId)
    }

    private fun pendingOp(type: String, localId: Int = 1, remoteId: Int? = null) =
        PendingOperation(
            id = 100,
            ownerUserId = userId,
            localTaskId = localId,
            remoteTaskId = remoteId,
            operationType = type,
            title = "t",
            description = "",
            priority = "Medium",
            category = "Personal",
            dueDate = null,
            isCompleted = false,
            createdAt = 0L
        )

    private fun dto(id: Int, title: String = "remote") = TaskDto(
        id = id,
        title = title,
        description = "",
        priority = "Medium",
        category = "Personal",
        dueDate = null,
        isCompleted = false,
        createdAt = 1L
    )

    // ---------- insert ----------

    @Test
    fun `insertTask stores task for current user and queues a CREATE operation`() = runTest {
        whenever(taskDao.insertTask(any())).thenReturn(5L)

        val saved = repository.insertTask(Task(id = 99, title = "Study", remoteId = 3))

        assertEquals(5, saved.id)
        assertEquals(userId, saved.ownerUserId)
        assertNull(saved.remoteId)

        val captor = argumentCaptor<PendingOperation>()
        verify(taskDao).insertPendingOperation(captor.capture())
        assertEquals(PendingOperation.CREATE, captor.firstValue.operationType)
        assertEquals(5, captor.firstValue.localTaskId)
        assertEquals(userId, captor.firstValue.ownerUserId)
    }

    // ---------- update ----------

    @Test
    fun `updating a task that was never synced keeps the CREATE operation`() = runTest {
        whenever(taskDao.getPendingOperation(userId, 1))
            .thenReturn(pendingOp(PendingOperation.CREATE))

        repository.updateTask(Task(id = 1, title = "Edited"))

        val captor = argumentCaptor<PendingOperation>()
        verify(taskDao).insertPendingOperation(captor.capture())
        assertEquals(PendingOperation.CREATE, captor.firstValue.operationType)
    }

    @Test
    fun `updating a synced task queues an UPDATE operation`() = runTest {
        whenever(taskDao.getPendingOperation(userId, 1)).thenReturn(null)

        repository.updateTask(Task(id = 1, title = "Edited", remoteId = 9))

        val captor = argumentCaptor<PendingOperation>()
        verify(taskDao).insertPendingOperation(captor.capture())
        assertEquals(PendingOperation.UPDATE, captor.firstValue.operationType)
    }

    // ---------- delete ----------

    @Test
    fun `deleting an offline-only task removes it without calling the server queue`() = runTest {
        repository.deleteTask(Task(id = 4, title = "local", remoteId = null))

        verify(taskDao).deletePendingOperationForTask(userId, 4)
        verify(taskDao).deleteTaskById(userId, 4)
        verify(taskDao, never()).insertPendingOperation(any())
    }

    @Test
    fun `deleting a synced task queues a DELETE operation`() = runTest {
        repository.deleteTask(Task(id = 4, title = "synced", remoteId = 11))

        val captor = argumentCaptor<PendingOperation>()
        verify(taskDao).insertPendingOperation(captor.capture())
        assertEquals(PendingOperation.DELETE, captor.firstValue.operationType)
        assertEquals(11, captor.firstValue.remoteTaskId)
        verify(taskDao).deleteTaskById(userId, 4)
    }

    // ---------- setCompleted ----------

    @Test
    fun `setCompleted updates the task`() = runTest {
        whenever(taskDao.getTaskByIdOnce(userId, 2))
            .thenReturn(Task(id = 2, title = "Gym", isCompleted = false))

        repository.setCompleted(2, true)

        val captor = argumentCaptor<Task>()
        verify(taskDao).updateTask(captor.capture())
        assertTrue(captor.firstValue.isCompleted)
    }

    @Test
    fun `setCompleted does nothing for an unknown task`() = runTest {
        whenever(taskDao.getTaskByIdOnce(userId, 2)).thenReturn(null)

        repository.setCompleted(2, true)

        verify(taskDao, never()).updateTask(any())
    }

    // ---------- sync ----------

    @Test
    fun `syncTasks uploads a CREATE operation then stores the server id`() = runTest {
        whenever(taskDao.getPendingOperations(userId))
            .thenReturn(listOf(pendingOp(PendingOperation.CREATE, localId = 3)))
        whenever(taskApi.createTask(any())).thenReturn(dto(id = 42))
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull()))
            .thenReturn(emptyList())

        repository.syncTasks()

        val captor = argumentCaptor<TaskCreateDto>()
        verify(taskApi).createTask(captor.capture())
        assertEquals("t", captor.firstValue.title)
        verify(taskDao).updateRemoteId(userId, 3, 42)
        verify(taskDao).deletePendingOperation(100)
    }

    @Test
    fun `syncTasks does not overwrite a task that has a pending local change`() = runTest {
        val local = Task(id = 1, title = "local edit", remoteId = 8)
        whenever(taskDao.getPendingOperations(userId)).thenReturn(emptyList())
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull()))
            .thenReturn(listOf(dto(id = 8, title = "server version")))
        whenever(taskDao.getTaskByRemoteId(userId, 8)).thenReturn(local)
        whenever(taskDao.getPendingOperation(userId, 1))
            .thenReturn(pendingOp(PendingOperation.UPDATE, localId = 1, remoteId = 8))

        repository.syncTasks()

        verify(taskDao, never()).insertTask(any())
    }

    @Test
    fun `syncTasks inserts tasks that exist only on the server`() = runTest {
        whenever(taskDao.getPendingOperations(userId)).thenReturn(emptyList())
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull()))
            .thenReturn(listOf(dto(id = 8, title = "from server")))
        whenever(taskDao.getTaskByRemoteId(userId, 8)).thenReturn(null)
        whenever(taskDao.insertTask(any())).thenReturn(1L)

        repository.syncTasks()

        val captor = argumentCaptor<Task>()
        verify(taskDao).insertTask(captor.capture())
        assertEquals("from server", captor.firstValue.title)
        assertEquals(8, captor.firstValue.remoteId)
        assertEquals(userId, captor.firstValue.ownerUserId)
    }

    private fun httpError(code: Int) = HttpException(
        Response.error<Any>(code, "{}".toResponseBody("application/json".toMediaType()))
    )

    @Test
    fun `syncTasks uploads a task completed offline as completed`() = runTest {
        whenever(taskDao.getPendingOperations(userId)).thenReturn(
            listOf(pendingOp(PendingOperation.CREATE).copy(isCompleted = true))
        )
        whenever(taskApi.createTask(any())).thenReturn(dto(id = 42))
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull())).thenReturn(emptyList())

        repository.syncTasks()

        val captor = argumentCaptor<TaskCreateDto>()
        verify(taskApi).createTask(captor.capture())
        assertTrue(captor.firstValue.is_completed)
    }

    @Test
    fun `syncTasks removes only synced tasks that the server no longer has`() = runTest {
        whenever(taskDao.getAllTasks(userId)).thenReturn(
            flowOf(
                listOf(
                    Task(id = 1, title = "deleted by the agent", remoteId = 8),
                    Task(id = 2, title = "still on the server", remoteId = 9),
                    Task(id = 3, title = "not uploaded yet", remoteId = null),
                    Task(id = 4, title = "edited during sync", remoteId = 10)
                )
            )
        )
        whenever(taskDao.getPendingOperations(userId)).thenReturn(emptyList())
        whenever(taskDao.getPendingOperation(userId, 4))
            .thenReturn(pendingOp(PendingOperation.UPDATE, localId = 4, remoteId = 10))
        whenever(taskDao.insertTask(any())).thenReturn(2L)
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull()))
            .thenReturn(listOf(dto(id = 9)))

        TaskRepository(taskDao, taskApi, userId).syncTasks()

        verify(taskDao).deleteTaskById(userId, 1)
        verify(taskDao, never()).deleteTaskById(userId, 2)
        verify(taskDao, never()).deleteTaskById(userId, 3)
        verify(taskDao, never()).deleteTaskById(userId, 4)
    }

    @Test
    fun `updating a task the server already deleted removes it locally`() = runTest {
        whenever(taskDao.getPendingOperations(userId))
            .thenReturn(listOf(pendingOp(PendingOperation.UPDATE, remoteId = 8)))
        whenever(taskApi.updateTask(eq(8), any())).thenThrow(httpError(404))
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull())).thenReturn(emptyList())

        repository.syncTasks()

        verify(taskDao).deleteTaskById(userId, 1)
        verify(taskDao).deletePendingOperation(100)
    }

    @Test
    fun `deleting a task the server already deleted clears the queue`() = runTest {
        whenever(taskDao.getPendingOperations(userId))
            .thenReturn(listOf(pendingOp(PendingOperation.DELETE, remoteId = 8)))
        whenever(taskApi.deleteTask(8)).thenThrow(httpError(404))
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull())).thenReturn(emptyList())

        repository.syncTasks()

        verify(taskDao).deletePendingOperation(100)
    }

    @Test
    fun `a server error keeps the operation queued for a retry`() = runTest {
        whenever(taskDao.getPendingOperations(userId))
            .thenReturn(listOf(pendingOp(PendingOperation.DELETE, remoteId = 8)))
        whenever(taskApi.deleteTask(8)).thenThrow(httpError(500))

        val result = runCatching { repository.syncTasks() }

        assertTrue(result.exceptionOrNull() is HttpException)
        verify(taskDao, never()).deletePendingOperation(100)
    }

    @Test
    fun `syncTasks propagates network errors so WorkManager can retry`() = runTest {
        whenever(taskDao.getPendingOperations(userId)).thenReturn(emptyList())
        whenever(taskApi.getTasks(anyOrNull(), anyOrNull()))
            .thenAnswer { throw IOException("offline") }

        val result = runCatching { repository.syncTasks() }

        assertTrue(result.exceptionOrNull() is IOException)
    }
}
