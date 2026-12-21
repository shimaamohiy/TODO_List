package com.example.todo_list.auth

import com.example.todo_list.data.remote.AuthApi
import com.example.todo_list.data.remote.RegisterRequestDto
import com.example.todo_list.data.remote.RetrofitClient
import com.example.todo_list.data.remote.TokenManager
import com.example.todo_list.data.remote.UserDto
import retrofit2.HttpException
import java.io.IOException

class AuthRepository(
    private val tokenManager: TokenManager,
    private val authApi: AuthApi = RetrofitClient.authApi
) {

    suspend fun login(email: String, password: String): UserDto {
        val response = authApi.login(email, password)

        tokenManager.saveToken(response.access_token)

        val user = authApi.getProfile()

        tokenManager.saveUser(user)

        return user
    }

    suspend fun register(
        fullName: String,
        email: String,
        password: String
    ): UserDto {

        authApi.register(
            RegisterRequestDto(
                full_name = fullName,
                email = email,
                password = password
            )
        )

        return login(email, password)
    }

    suspend fun checkSession(): UserDto? {
        if (tokenManager.getToken().isNullOrEmpty()) {
            return null
        }

        return try {
            val user = authApi.getProfile()
            tokenManager.saveUser(user)
            user

        } catch (e: IOException) {
            // Internet unavailable: use the saved account.
            tokenManager.getCachedUser()

        } catch (e: HttpException) {
            if (e.code() == 401 || e.code() == 403) {
                tokenManager.clearToken()
                null
            } else {
                tokenManager.getCachedUser()
            }

        } catch (e: Exception) {
            tokenManager.getCachedUser()
        }
    }

    fun logout() {
        tokenManager.clearToken()
    }
}