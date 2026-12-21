
package com.example.todo_list.data.remote

import android.content.Context

class TokenManager(context: Context) {

    private val preferences = context.getSharedPreferences(
        "todo_auth",
        Context.MODE_PRIVATE
    )

    fun saveToken(token: String) {
        preferences.edit()
            .putString("access_token", token)
            .apply()
    }

    fun getToken(): String? {
        return preferences.getString("access_token", null)
    }

    fun saveUser(user: UserDto) {
        preferences.edit()
            .putInt("user_id", user.id)
            .putString("user_full_name", user.full_name)
            .putString("user_email", user.email)
            .apply()
    }

    fun getUserId(): Int {
        return preferences.getInt("user_id", -1)
    }

    fun getCachedUser(): UserDto? {
        val id = getUserId()
        if (id == -1) return null

        return UserDto(
            id = id,
            full_name = preferences.getString("user_full_name", "") ?: "",
            email = preferences.getString("user_email", "") ?: ""
        )
    }

    fun clearToken() {
        preferences.edit()
            .remove("access_token")
            .remove("user_id")
            .remove("user_full_name")
            .remove("user_email")
            .apply()
    }
}
