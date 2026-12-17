package com.example.todo_list.data

import android.content.Context
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Room DAO tests (run on a device/emulator with an in-memory database).
 * Every query is scoped by userId, so each task is created for USER_ID.
 */
@RunWith(AndroidJUnit4::class)
class TaskDaoTest {

    private companion object {
        const val USER_ID = 1
        const val OTHER_USER_ID = 2
    }

    private lateinit var database: TaskDatabase
    private lateinit var taskDao: TaskDao

    @Before
    fun setup() {
        val context = ApplicationProvider.getApplicationContext<Context>()

        database = Room.inMemoryDatabaseBuilder(context, TaskDatabase::class.java)
            .allowMainThreadQueries()
            .build()

        taskDao = database.taskDao()
    }

    @After
    fun closeDatabase() {
        database.close()
    }

    private fun task(
        title: String,
        description: String = "",
        priority: String = "Medium",
        category: String = "Personal",
        dueDate: Long? = null,
        isCompleted: Boolean = false,
        owner: Int = USER_ID
    ) = Task(
        title = title,
        description = description,
        priority = priority,
        category = category,
        dueDate = dueDate,
        isCompleted = isCompleted,
        ownerUserId = owner
    )

    @Test
    fun insertTaskAndGetAllTasks() = runBlocking {
        taskDao.insertTask(
            task("Study Android", "Finish Room database", priority = "High")
        )

        val tasks = taskDao.getAllTasks(USER_ID).first()

        assertEquals(1, tasks.size)
        assertEquals("Study Android", tasks[0].title)
    }

    @Test
    fun updateTask() = runBlocking {
        taskDao.insertTask(task("Old Task"))
        val inserted = taskDao.getAllTasks(USER_ID).first()[0]

        taskDao.updateTask(inserted.copy(title = "Updated Task"))

        val tasks = taskDao.getAllTasks(USER_ID).first()
        assertEquals("Updated Task", tasks[0].title)
    }

    @Test
    fun deleteTask() = runBlocking {
        taskDao.insertTask(task("Delete Me"))
        val inserted = taskDao.getAllTasks(USER_ID).first()[0]

        taskDao.deleteTask(inserted)

        assertTrue(taskDao.getAllTasks(USER_ID).first().isEmpty())
    }

    @Test
    fun getCompletedAndPendingTasks() = runBlocking {
        taskDao.insertTask(task("Completed", isCompleted = true))
        taskDao.insertTask(task("Pending", isCompleted = false))

        val completed = taskDao.getCompletedTasks(USER_ID).first()
        val pending = taskDao.getPendingTasks(USER_ID).first()

        assertEquals(1, completed.size)
        assertEquals(1, pending.size)
        assertEquals("Completed", completed[0].title)
        assertEquals("Pending", pending[0].title)
    }

    @Test
    fun deleteAllTasks() = runBlocking {
        taskDao.insertTask(task("Task 1"))
        taskDao.insertTask(task("Task 2"))

        taskDao.deleteAllTasks(USER_ID)

        assertTrue(taskDao.getAllTasks(USER_ID).first().isEmpty())
    }

    @Test
    fun getTaskById() = runBlocking {
        taskDao.insertTask(task("Find Me"))
        val inserted = taskDao.getAllTasks(USER_ID).first()[0]

        val result = taskDao.getTaskById(USER_ID, inserted.id).first()

        assertNotNull(result)
        assertEquals("Find Me", result?.title)
    }

    @Test
    fun getTasksBetween() = runBlocking {
        val start = 1_800_000_000_000L
        val end = start + 86_400_000L

        taskDao.insertTask(task("Today Task", dueDate = start + 1000))
        taskDao.insertTask(task("Tomorrow Task", dueDate = end + 1000))
        taskDao.insertTask(task("No Date Task", dueDate = null))

        val tasks = taskDao.getTasksBetween(USER_ID, start, end).first()

        assertEquals(1, tasks.size)
        assertEquals("Today Task", tasks[0].title)
    }

    @Test
    fun getTotalCount() = runBlocking {
        taskDao.insertTask(task("Task 1"))
        taskDao.insertTask(task("Task 2"))
        taskDao.insertTask(task("Task 3"))

        assertEquals(3, taskDao.getTotalCount(USER_ID).first())
    }

    @Test
    fun getCompletedCount() = runBlocking {
        taskDao.insertTask(task("Done 1", isCompleted = true))
        taskDao.insertTask(task("Done 2", isCompleted = true))
        taskDao.insertTask(task("Pending", isCompleted = false))

        assertEquals(2, taskDao.getCompletedCount(USER_ID).first())
    }

    @Test
    fun getCategoriesCount() = runBlocking {
        taskDao.insertTask(task("Task 1", category = "Work"))
        taskDao.insertTask(task("Task 2", category = "Work"))
        taskDao.insertTask(task("Task 3", category = "Personal"))

        assertEquals(2, taskDao.getCategoriesCount(USER_ID).first())
    }

    @Test
    fun searchTasks() = runBlocking {
        taskDao.insertTask(task("Study Kotlin", "Android development"))
        taskDao.insertTask(task("Buy groceries", "Shopping"))

        val results = taskDao.searchTasks(USER_ID, "Kotlin").first()

        assertEquals(1, results.size)
        assertEquals("Study Kotlin", results[0].title)
    }

    @Test
    fun setCompleted() = runBlocking {
        taskDao.insertTask(task("My Task", isCompleted = false))
        val inserted = taskDao.getAllTasks(USER_ID).first()[0]

        taskDao.setCompleted(USER_ID, inserted.id, true)

        val updated = taskDao.getTaskById(USER_ID, inserted.id).first()
        assertEquals(true, updated?.isCompleted)
    }

    // ---------- new: one user must never see another user's data ----------

    @Test
    fun tasksAreIsolatedBetweenUsers() = runBlocking {
        taskDao.insertTask(task("Mine"))
        taskDao.insertTask(task("Theirs", owner = OTHER_USER_ID))

        val mine = taskDao.getAllTasks(USER_ID).first()
        val theirs = taskDao.getAllTasks(OTHER_USER_ID).first()

        assertEquals(listOf("Mine"), mine.map { it.title })
        assertEquals(listOf("Theirs"), theirs.map { it.title })
        assertNull(taskDao.getTaskByIdOnce(USER_ID, theirs[0].id))
    }

    // ---------- new: offline sync queue ----------

    @Test
    fun pendingOperationIsStoredAndCanBeRemoved() = runBlocking {
        val localId = taskDao.insertTask(task("Offline task")).toInt()
        taskDao.insertPendingOperation(
            PendingOperation(
                ownerUserId = USER_ID,
                localTaskId = localId,
                operationType = PendingOperation.CREATE,
                title = "Offline task",
                description = "",
                priority = "Medium",
                category = "Personal",
                dueDate = null,
                isCompleted = false,
                createdAt = 0L
            )
        )

        val operations = taskDao.getPendingOperations(USER_ID)
        assertEquals(1, operations.size)
        assertEquals(PendingOperation.CREATE, operations[0].operationType)

        taskDao.deletePendingOperation(operations[0].id)

        assertTrue(taskDao.getPendingOperations(USER_ID).isEmpty())
    }
}