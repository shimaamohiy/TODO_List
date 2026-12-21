package com.example.todo_list.data.remote

import com.google.gson.annotations.SerializedName
import retrofit2.http.Body
import retrofit2.http.POST

/** One previous chat turn. role is "user" or "agent". */
data class AgentHistoryItemDto(
    val role: String,
    val text: String
)

data class AgentChatRequestDto(
    val message: String,
    val history: List<AgentHistoryItemDto> = emptyList()
)

data class AgentChatResponseDto(
    val response: String,
    @SerializedName("tools_used")
    val toolsUsed: List<String> = emptyList(),
    @SerializedName("needs_confirmation")
    val needsConfirmation: Boolean = false
)

interface AgentApi {

    @POST("agent/chat")
    suspend fun chatWithAgent(
        @Body request: AgentChatRequestDto
    ): AgentChatResponseDto
}
