
package com.example.todo_list.data.remote

import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

interface TaskApi {

    @GET("tasks")
    suspend fun getTasks(
        @Query("completed") completed: Boolean? = null,
        @Query("search") search: String? = null
    ): List<TaskDto>

    @GET("tasks/{task_id}")
    suspend fun getTask(
        @Path("task_id") taskId: Int
    ): TaskDto

    @POST("tasks")
    suspend fun createTask(
        @Body request: TaskCreateDto
    ): TaskDto

    @PATCH("tasks/{task_id}")
    suspend fun updateTask(
        @Path("task_id") taskId: Int,
        @Body request: TaskUpdateDto
    ): TaskDto

    @DELETE("tasks/{task_id}")
    suspend fun deleteTask(
        @Path("task_id") taskId: Int
    )
}
