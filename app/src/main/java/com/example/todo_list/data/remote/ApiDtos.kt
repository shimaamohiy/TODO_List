
package com.example.todo_list.data.remote

import com.google.gson.annotations.SerializedName

data class RegisterRequestDto(
    val full_name: String,
    val email: String,
    val password: String
)

data class UserDto(
    val id: Int,
    val full_name: String,
    val email: String
)

data class TokenDto(
    val access_token: String,
    val token_type: String
)

data class TaskCreateDto(
    val title: String,
    val description: String = "",
    val priority: String = "Medium",
    val category: String = "Personal",
    val due_date: Long? = null,
    val is_completed: Boolean = false
)


// Nulls are sent to the server (see RetrofitClient), so always set every field.
data class TaskUpdateDto(
    val title: String? = null,
    val description: String? = null,
    val priority: String? = null,
    val category: String? = null,
    val due_date: Long? = null,
    val is_completed: Boolean? = null
)


data class TaskDto(
    val id: Int,
    val title: String,
    val description: String,
    val priority: String,
    val category: String,

    @SerializedName("due_date")
    val dueDate: Long?,

    @SerializedName("is_completed")
    val isCompleted: Boolean,

    @SerializedName("created_at")
    val createdAt: Long
)
