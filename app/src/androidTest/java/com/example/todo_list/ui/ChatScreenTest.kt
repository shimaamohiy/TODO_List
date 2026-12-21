package com.example.todo_list.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.todo_list.data.remote.AgentApi
import com.example.todo_list.data.remote.AgentChatRequestDto
import com.example.todo_list.data.remote.AgentChatResponseDto
import com.example.todo_list.viewmodel.ChatViewModel
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/**
 * UI tests for the AI chat screen (Compose UI testing, the Espresso
 * equivalent for Compose). The backend is replaced by a fake AgentApi.
 */
@RunWith(AndroidJUnit4::class)
class ChatScreenTest {

    @get:Rule
    val composeRule = createComposeRule()

    private class FakeAgentApi(
        private val reply: AgentChatResponseDto
    ) : AgentApi {
        val requests = mutableListOf<AgentChatRequestDto>()

        override suspend fun chatWithAgent(
            request: AgentChatRequestDto
        ): AgentChatResponseDto {
            requests += request
            return reply
        }
    }

    private fun showScreen(api: AgentApi) {
        val viewModel = ChatViewModel(api)
        composeRule.setContent {
            MaterialTheme { ChatScreen(viewModel = viewModel) }
        }
    }

    private fun waitForText(text: String) {
        composeRule.waitUntil(timeoutMillis = 5_000) {
            composeRule.onAllNodesWithText(text, substring = true)
                .fetchSemanticsNodes().isNotEmpty()
        }
    }

    @Test
    fun greeting_isShownOnStart() {
        showScreen(FakeAgentApi(AgentChatResponseDto("ok")))

        composeRule.onAllNodesWithText("AI task assistant", substring = true)[0]
            .assertIsDisplayed()
    }

    @Test
    fun sendButton_isDisabledUntilTextIsTyped() {
        showScreen(FakeAgentApi(AgentChatResponseDto("ok")))

        composeRule.onNodeWithTag("send_button").assertIsNotEnabled()

        composeRule.onNodeWithTag("chat_input").performTextInput("hello")

        composeRule.onNodeWithTag("send_button").assertIsEnabled()
    }

    @Test
    fun sendingMessage_showsUserMessageAndAgentReply() {
        val api = FakeAgentApi(AgentChatResponseDto("Task added!", listOf("create_task")))
        showScreen(api)

        composeRule.onNodeWithTag("chat_input").performTextInput("add milk")
        composeRule.onNodeWithTag("send_button").performClick()

        waitForText("Task added!")
        composeRule.onAllNodesWithText("add milk")[0].assertIsDisplayed()
        assertEquals("add milk", api.requests.single().message)
    }

    @Test
    fun confirmationButtons_appearAndSendTheConfirmation() {
        val api = FakeAgentApi(
            AgentChatResponseDto(
                response = "Delete the task Gym?",
                toolsUsed = listOf("delete_task"),
                needsConfirmation = true
            )
        )
        showScreen(api)

        composeRule.onNodeWithTag("chat_input").performTextInput("delete gym")
        composeRule.onNodeWithTag("send_button").performClick()

        waitForText("Delete the task Gym?")
        composeRule.onNodeWithTag("confirm_delete_button").assertIsDisplayed()

        composeRule.onNodeWithTag("confirm_delete_button").performClick()

        composeRule.waitUntil(timeoutMillis = 5_000) { api.requests.size == 2 }
        assertEquals(ChatViewModel.CONFIRM_DELETE_TEXT, api.requests[1].message)
    }
}
