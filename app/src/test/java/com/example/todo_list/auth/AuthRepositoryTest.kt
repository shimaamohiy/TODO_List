package com.example.todo_list.auth

import com.example.todo_list.data.remote.AuthApi
import com.example.todo_list.data.remote.RegisterRequestDto
import com.example.todo_list.data.remote.TokenDto
import com.example.todo_list.data.remote.TokenManager
import com.example.todo_list.data.remote.UserDto
import kotlinx.coroutines.test.runTest
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test
import org.mockito.kotlin.any
import org.mockito.kotlin.argumentCaptor
import org.mockito.kotlin.inOrder
import org.mockito.kotlin.mock
import org.mockito.kotlin.never
import org.mockito.kotlin.verify
import org.mockito.kotlin.verifyNoInteractions
import org.mockito.kotlin.whenever
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

/**
 * Unit tests for AuthRepository using Mockito.
 * AuthApi (network) and TokenManager (SharedPreferences) are mocked,
 * so no Android device or real server is needed.
 */
class AuthRepositoryTest {

    private val user = UserDto(id = 7, full_name = "Doha", email = "doha@test.com")
    private val cachedUser = UserDto(id = 7, full_name = "Cached", email = "cached@test.com")

    private val api: AuthApi = mock()
    private val tokenManager: TokenManager = mock()
    private lateinit var repository: AuthRepository

    @Before
    fun setUp() {
        repository = AuthRepository(tokenManager, api)
    }

    private fun httpError(code: Int) =
        HttpException(Response.error<Any>(code, "".toResponseBody(null)))

    @Test
    fun `login saves the token first, then the profile, and returns the user`() = runTest {
        whenever(api.login("doha@test.com", "123456"))
            .thenReturn(TokenDto(access_token = "abc", token_type = "bearer"))
        whenever(api.getProfile()).thenReturn(user)

        val result = repository.login("doha@test.com", "123456")

        assertEquals(user, result)
        inOrder(tokenManager) {
            verify(tokenManager).saveToken("abc")
            verify(tokenManager).saveUser(user)
        }
    }

    @Test
    fun `register sends the right request and then logs the user in`() = runTest {
        whenever(api.register(any())).thenReturn(user)
        whenever(api.login("doha@test.com", "123456"))
            .thenReturn(TokenDto("abc", "bearer"))
        whenever(api.getProfile()).thenReturn(user)

        val result = repository.register("Doha", "doha@test.com", "123456")

        val captor = argumentCaptor<RegisterRequestDto>()
        verify(api).register(captor.capture())
        assertEquals(RegisterRequestDto("Doha", "doha@test.com", "123456"), captor.firstValue)
        verify(tokenManager).saveToken("abc")
        assertEquals(user, result)
    }

    @Test
    fun `checkSession returns null without calling the server when there is no token`() = runTest {
        whenever(tokenManager.getToken()).thenReturn(null)

        assertNull(repository.checkSession())
        verifyNoInteractions(api)
    }

    @Test
    fun `checkSession refreshes and saves the profile when the token is valid`() = runTest {
        whenever(tokenManager.getToken()).thenReturn("abc")
        whenever(api.getProfile()).thenReturn(user)

        assertEquals(user, repository.checkSession())
        verify(tokenManager).saveUser(user)
    }

    @Test
    fun `checkSession falls back to the cached user when offline`() = runTest {
        whenever(tokenManager.getToken()).thenReturn("abc")
        // thenAnswer: Kotlin suspend functions don't declare IOException for Mockito
        whenever(api.getProfile()).thenAnswer { throw IOException("no internet") }
        whenever(tokenManager.getCachedUser()).thenReturn(cachedUser)

        assertEquals(cachedUser, repository.checkSession())
        verify(tokenManager, never()).clearToken()
    }

    @Test
    fun `checkSession clears the token and returns null on 401`() = runTest {
        whenever(tokenManager.getToken()).thenReturn("expired")
        whenever(api.getProfile()).thenAnswer { throw httpError(401) }

        assertNull(repository.checkSession())
        verify(tokenManager).clearToken()
    }

    @Test
    fun `checkSession keeps the session and uses the cache on a server error`() = runTest {
        whenever(tokenManager.getToken()).thenReturn("abc")
        whenever(api.getProfile()).thenAnswer { throw httpError(500) }
        whenever(tokenManager.getCachedUser()).thenReturn(cachedUser)

        assertEquals(cachedUser, repository.checkSession())
        verify(tokenManager, never()).clearToken()
    }

    @Test
    fun `logout clears the stored token`() {
        repository.logout()

        verify(tokenManager).clearToken()
    }
}