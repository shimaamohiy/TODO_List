package com.example.todo_list.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.todo_list.data.ChatMessage
import com.example.todo_list.data.ChatSender
import com.example.todo_list.data.remote.AgentApi
import com.example.todo_list.data.remote.AgentChatRequestDto
import com.example.todo_list.data.remote.AgentHistoryItemDto
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.util.UUID

class ChatViewModel(
    private val agentApi: AgentApi,
    private val onTasksUpdated: (() -> Unit)? = null
) : ViewModel() {

    companion object {
        /** Number of previous messages sent to the agent as memory. */
        const val MAX_HISTORY_TURNS = 10

        const val CONFIRM_DELETE_TEXT = "Yes, confirm the deletion"
        const val CANCEL_DELETE_TEXT = "No, cancel the deletion"

        private val TASK_CHANGING_TOOLS =
            setOf("create_task", "update_task", "delete_task")
    }

    private val _messages = MutableStateFlow<List<ChatMessage>>(
        listOf(
            ChatMessage(
                id = UUID.randomUUID().toString(),
                sender = ChatSender.AGENT,
                text = "Welcome! I am your AI task assistant 🤖 How can I help you today?"
            )
        )
    )
    val messages: StateFlow<List<ChatMessage>> = _messages.asStateFlow()

    private val _isSending = MutableStateFlow(false)
    val isSending: StateFlow<Boolean> = _isSending.asStateFlow()

    /**
     * The previous conversation, so the agent understands follow-ups such as
     * "make it high priority". The greeting, loading bubbles and local error
     * bubbles are not part of the real conversation.
     */
    private fun buildHistory(): List<AgentHistoryItemDto> =
        _messages.value
            .drop(1)
            .filter { !it.isLoading && !it.isError }
            .takeLast(MAX_HISTORY_TURNS)
            .map {
                AgentHistoryItemDto(
                    role = if (it.sender == ChatSender.USER) "user" else "agent",
                    text = it.text
                )
            }

    fun sendMessage(text: String) {
        val trimmed = text.trim()
        if (trimmed.isEmpty() || _isSending.value) return

        val history = buildHistory()

        val userMsg = ChatMessage(
            id = UUID.randomUUID().toString(),
            sender = ChatSender.USER,
            text = trimmed
        )

        val loadingMsgId = UUID.randomUUID().toString()
        val loadingMsg = ChatMessage(
            id = loadingMsgId,
            sender = ChatSender.AGENT,
            text = "Thinking...",
            isLoading = true
        )

        _messages.value = _messages.value + userMsg + loadingMsg
        _isSending.value = true

        viewModelScope.launch {
            try {
                val response = agentApi.chatWithAgent(
                    AgentChatRequestDto(message = trimmed, history = history)
                )

                _messages.value = _messages.value.filter { it.id != loadingMsgId } +
                    ChatMessage(
                        id = UUID.randomUUID().toString(),
                        sender = ChatSender.AGENT,
                        text = response.response,
                        needsConfirmation = response.needsConfirmation
                    )

                if (response.toolsUsed.any { it in TASK_CHANGING_TOOLS }) {
                    onTasksUpdated?.invoke()
                }

            } catch (e: Exception) {
                _messages.value = _messages.value.filter { it.id != loadingMsgId } +
                    ChatMessage(
                        id = UUID.randomUUID().toString(),
                        sender = ChatSender.AGENT,
                        text = "Could not reach the AI assistant: ${e.localizedMessage ?: "unknown error"}",
                        isError = true
                    )
            } finally {
                _isSending.value = false
            }
        }
    }
}
