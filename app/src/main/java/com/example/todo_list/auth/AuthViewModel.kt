package com.example.todo_list.auth

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import retrofit2.HttpException
import java.io.IOException

data class AuthUiState(
    val isChecking: Boolean = true,
    val isLoading: Boolean = false,
    val isLoggedIn: Boolean = false,
    val userId: Int? = null,
    val error: String? = null
)

class AuthViewModel(
    private val repository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(AuthUiState())
    val uiState: StateFlow<AuthUiState> = _uiState.asStateFlow()

    init {
        checkSession()
    }

    private fun checkSession() {
        viewModelScope.launch {
            val user = repository.checkSession()

            _uiState.value = AuthUiState(
                isChecking = false,
                isLoggedIn = user != null,
                userId = user?.id
            )
        }
    }

    fun login(email: String, password: String) {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(
                isLoading = true,
                error = null
            )

            try {
                val user = repository.login(email.trim(), password)

                _uiState.value = AuthUiState(
                    isChecking = false,
                    isLoggedIn = true,
                    userId = user.id
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    isLoading = false,
                    error = getErrorMessage(e)
                )
            }
        }
    }

    fun register(
        fullName: String,
        email: String,
        password: String
    ) {
        viewModelScope.launch {
            _uiState.value = _uiState.value.copy(
                isLoading = true,
                error = null
            )

            try {
                val user = repository.register(
                    fullName.trim(),
                    email.trim(),
                    password
                )

                _uiState.value = AuthUiState(
                    isChecking = false,
                    isLoggedIn = true,
                    userId = user.id
                )
            } catch (e: Exception) {
                _uiState.value = _uiState.value.copy(
                    isLoading = false,
                    error = getErrorMessage(e)
                )
            }
        }
    }

    fun logout() {
        repository.logout()
        _uiState.value = AuthUiState(
            isChecking = false,
            isLoggedIn = false
        )
    }

    fun clearError() {
        _uiState.value = _uiState.value.copy(error = null)
    }

    private fun getErrorMessage(e: Exception): String {
        return when (e) {
            is HttpException -> when (e.code()) {
                400 -> "Invalid request or email already exists."
                401 -> "Incorrect email or password."
                else -> "Server error: ${e.code()}"
            }

            is IOException ->
                "Cannot connect to server. Check your connection."

            else -> e.message ?: "Something went wrong."
        }
    }
}