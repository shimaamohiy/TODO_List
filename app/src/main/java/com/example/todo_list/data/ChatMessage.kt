package com.example.todo_list.data

enum class ChatSender {
    USER, AGENT
}

data class ChatMessage(
    val id: String,
    val sender: ChatSender,
    val text: String,
    val timestamp: Long = System.currentTimeMillis(),
    val isLoading: Boolean = false,
    // The agent is waiting for the user to confirm a destructive action
    val needsConfirmation: Boolean = false,
    // Local error bubble (not part of the conversation sent to the agent)
    val isError: Boolean = false
)
