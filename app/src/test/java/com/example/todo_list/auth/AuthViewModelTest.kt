package com.example.todo_list.auth

import com.example.todo_list.data.remote.UserDto
import com.example.todo_list.util.MainDispatcherRule
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.mockito.kotlin.mock
import org.mockito.kotlin.verify
import org.mockito.kotlin.whenever
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

@OptIn(ExperimentalCoroutinesApi::class)
class AuthViewModelTest {

    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val repository: AuthRepository = mock()
    private val user = UserDto(id = 3, full_name = "Doha", email = "d@example.com")

    private fun httpError(code: Int) = HttpException(
        Response.error<Any>(
            code,
            "{}".toResponseBody("application/json".toMediaType())
        )
    )

    @Test
    fun `existing session logs the user in on start`() = runTest {
        whenever(repository.checkSession()).thenReturn(user)

        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()

        val state = viewModel.uiState.value
        assertFalse(state.isChecking)
        assertTrue(state.isLoggedIn)
        assertEquals(3, state.userId)
    }

    @Test
    fun `no session leaves the user logged out`() = runTest {
        whenever(repository.checkSession()).thenReturn(null)

        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()

        val state = viewModel.uiState.value
        assertFalse(state.isChecking)
        assertFalse(state.isLoggedIn)
        assertNull(state.userId)
    }

    @Test
    fun `successful login updates state and trims the email`() = runTest {
        whenever(repository.checkSession()).thenReturn(null)
        whenever(repository.login("d@example.com", "password123")).thenReturn(user)
        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()

        viewModel.login("  d@example.com ", "password123")
        advanceUntilIdle()

        assertTrue(viewModel.uiState.value.isLoggedIn)
        assertEquals(3, viewModel.uiState.value.userId)
        assertNull(viewModel.uiState.value.error)
    }

    @Test
    fun `wrong password shows the incorrect credentials message`() = runTest {
        whenever(repository.checkSession()).thenReturn(null)
        whenever(repository.login("d@example.com", "bad")).thenThrow(httpError(401))
        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()

        viewModel.login("d@example.com", "bad")
        advanceUntilIdle()

        val state = viewModel.uiState.value
        assertFalse(state.isLoggedIn)
        assertFalse(state.isLoading)
        assertEquals("Incorrect email or password.", state.error)
    }

    @Test
    fun `network failure shows the connection message`() = runTest {
        whenever(repository.checkSession()).thenReturn(null)
        whenever(repository.login("d@example.com", "pw"))
            .thenAnswer { throw IOException("offline") }
        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()

        viewModel.login("d@example.com", "pw")
        advanceUntilIdle()

        assertEquals(
            "Cannot connect to server. Check your connection.",
            viewModel.uiState.value.error
        )
    }

    @Test
    fun `register logs the user in`() = runTest {
        whenever(repository.checkSession()).thenReturn(null)
        whenever(repository.register("Doha", "d@example.com", "password123"))
            .thenReturn(user)
        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()

        viewModel.register(" Doha ", "d@example.com", "password123")
        advanceUntilIdle()

        assertTrue(viewModel.uiState.value.isLoggedIn)
    }

    @Test
    fun `logout clears the session`() = runTest {
        whenever(repository.checkSession()).thenReturn(user)
        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()

        viewModel.logout()

        verify(repository).logout()
        assertFalse(viewModel.uiState.value.isLoggedIn)
    }

    @Test
    fun `clearError removes the error message`() = runTest {
        whenever(repository.checkSession()).thenReturn(null)
        whenever(repository.login("a@b.com", "x")).thenThrow(httpError(401))
        val viewModel = AuthViewModel(repository)
        advanceUntilIdle()
        viewModel.login("a@b.com", "x")
        advanceUntilIdle()

        viewModel.clearError()

        assertNull(viewModel.uiState.value.error)
    }
}
