package com.example.todo_list.viewmodel

import com.example.todo_list.data.ChatSender
import com.example.todo_list.data.remote.AgentApi
import com.example.todo_list.data.remote.AgentChatRequestDto
import com.example.todo_list.data.remote.AgentChatResponseDto
import com.example.todo_list.util.MainDispatcherRule
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.mockito.kotlin.any
import org.mockito.kotlin.argumentCaptor
import org.mockito.kotlin.mock
import org.mockito.kotlin.never
import org.mockito.kotlin.times
import org.mockito.kotlin.verify
import org.mockito.kotlin.whenever

@OptIn(ExperimentalCoroutinesApi::class)
class ChatViewModelTest {

    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val agentApi: AgentApi = mock()

    @Test
    fun `initial state contains greeting message`() {
        val viewModel = ChatViewModel(agentApi)
        val messages = viewModel.messages.value

        assertEquals(1, messages.size)
        assertEquals(ChatSender.AGENT, messages.first().sender)
        assertTrue(messages.first().text.contains("AI task assistant"))
    }

    @Test
    fun `sendMessage success updates message flow and invokes onTasksUpdated`() = runTest {
        var tasksUpdatedTriggered = false
        val viewModel = ChatViewModel(
            agentApi = agentApi,
            onTasksUpdated = { tasksUpdatedTriggered = true }
        )

        whenever(agentApi.chatWithAgent(any())).thenReturn(
            AgentChatResponseDto(
                response = "تمت إضافة المهمة بنجاح!",
                toolsUsed = listOf("create_task")
            )
        )

        viewModel.sendMessage("أضف مهمة اختبار")
        advanceUntilIdle()

        val messages = viewModel.messages.value

        // Greeting + User msg + Agent response = 3 messages
        assertEquals(3, messages.size)
        assertEquals(ChatSender.USER, messages[1].sender)
        assertEquals("أضف مهمة اختبار", messages[1].text)
        assertEquals(ChatSender.AGENT, messages[2].sender)
        assertEquals("تمت إضافة المهمة بنجاح!", messages[2].text)
        assertTrue(tasksUpdatedTriggered)
        assertFalse(viewModel.isSending.value)
    }

    @Test
    fun `read-only tool does not trigger onTasksUpdated`() = runTest {
        var tasksUpdatedTriggered = false
        val viewModel = ChatViewModel(agentApi) { tasksUpdatedTriggered = true }

        whenever(agentApi.chatWithAgent(any())).thenReturn(
            AgentChatResponseDto("عندك مهمتين", listOf("get_tasks"))
        )

        viewModel.sendMessage("اعرض مهامي")
        advanceUntilIdle()

        assertFalse(tasksUpdatedTriggered)
    }

    @Test
    fun `blank message is ignored and never reaches the agent`() = runTest {
        val viewModel = ChatViewModel(agentApi)

        viewModel.sendMessage("   ")
        advanceUntilIdle()

        verify(agentApi, never()).chatWithAgent(any())
        assertEquals(1, viewModel.messages.value.size)
    }

    @Test
    fun `second message is ignored while the first is still sending`() = runTest {
        val viewModel = ChatViewModel(agentApi)
        whenever(agentApi.chatWithAgent(any())).thenReturn(
            AgentChatResponseDto("ok")
        )

        viewModel.sendMessage("first")
        viewModel.sendMessage("second")
        advanceUntilIdle()

        verify(agentApi, times(1)).chatWithAgent(any())
    }

    @Test
    fun `api failure shows an error bubble and does not refresh tasks`() = runTest {
        var tasksUpdatedTriggered = false
        val viewModel = ChatViewModel(agentApi) { tasksUpdatedTriggered = true }

        whenever(agentApi.chatWithAgent(any())).thenThrow(RuntimeException("no network"))

        viewModel.sendMessage("أضف مهمة")
        advanceUntilIdle()

        val last = viewModel.messages.value.last()
        assertEquals(ChatSender.AGENT, last.sender)
        assertTrue(last.isError)
        assertTrue(last.text.contains("no network"))
        assertFalse(viewModel.isSending.value)
        assertFalse(tasksUpdatedTriggered)
        // the loading bubble was removed
        assertTrue(viewModel.messages.value.none { it.isLoading })
    }

    @Test
    fun `second request carries the previous turns as history`() = runTest {
        val viewModel = ChatViewModel(agentApi)
        whenever(agentApi.chatWithAgent(any())).thenReturn(
            AgentChatResponseDto("added", listOf("create_task"))
        )

        viewModel.sendMessage("add milk")
        advanceUntilIdle()
        viewModel.sendMessage("make it high priority")
        advanceUntilIdle()

        val captor = argumentCaptor<AgentChatRequestDto>()
        verify(agentApi, times(2)).chatWithAgent(captor.capture())

        assertTrue(captor.firstValue.history.isEmpty())

        val second = captor.secondValue
        assertEquals("make it high priority", second.message)
        assertEquals(listOf("user", "agent"), second.history.map { it.role })
        assertEquals(listOf("add milk", "added"), second.history.map { it.text })
    }

    @Test
    fun `error bubbles are not sent back to the agent as history`() = runTest {
        val viewModel = ChatViewModel(agentApi)
        whenever(agentApi.chatWithAgent(any()))
            .thenThrow(RuntimeException("boom"))
            .thenReturn(AgentChatResponseDto("done"))

        viewModel.sendMessage("first")
        advanceUntilIdle()
        viewModel.sendMessage("second")
        advanceUntilIdle()

        val captor = argumentCaptor<AgentChatRequestDto>()
        verify(agentApi, times(2)).chatWithAgent(captor.capture())

        assertEquals(listOf("first"), captor.secondValue.history.map { it.text })
    }

    @Test
    fun `history is limited to the most recent turns`() = runTest {
        val viewModel = ChatViewModel(agentApi)
        whenever(agentApi.chatWithAgent(any())).thenReturn(AgentChatResponseDto("ok"))

        repeat(8) { i ->
            viewModel.sendMessage("message $i")
            advanceUntilIdle()
        }

        val captor = argumentCaptor<AgentChatRequestDto>()
        verify(agentApi, times(8)).chatWithAgent(captor.capture())

        assertEquals(
            ChatViewModel.MAX_HISTORY_TURNS,
            captor.lastValue.history.size
        )
    }

    @Test
    fun `needsConfirmation from the agent is kept on the reply message`() = runTest {
        val viewModel = ChatViewModel(agentApi)
        whenever(agentApi.chatWithAgent(any())).thenReturn(
            AgentChatResponseDto(
                response = "هل تريد حذف المهمة؟",
                toolsUsed = listOf("delete_task"),
                needsConfirmation = true
            )
        )

        viewModel.sendMessage("احذف مهمة الجيم")
        advanceUntilIdle()

        assertTrue(viewModel.messages.value.last().needsConfirmation)
    }
}
