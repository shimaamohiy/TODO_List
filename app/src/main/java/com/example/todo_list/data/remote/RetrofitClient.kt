
package com.example.todo_list.data.remote

import android.content.Context
import com.google.gson.GsonBuilder
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory

object RetrofitClient {

    private val BASE_URL = com.example.todo_list.BuildConfig.API_BASE_URL
    private lateinit var tokenManager: TokenManager

    // Never log request/response bodies: login bodies contain passwords and
    // response headers may contain authentication tokens.
    private val loggingInterceptor =
        HttpLoggingInterceptor().apply {
            level = if (com.example.todo_list.BuildConfig.DEBUG) {
                HttpLoggingInterceptor.Level.BASIC
            } else {
                HttpLoggingInterceptor.Level.NONE
            }
        }

    fun initialize(context: Context) {
        tokenManager = TokenManager(context.applicationContext)
    }

    private val okHttpClient: OkHttpClient by lazy {

        OkHttpClient.Builder()
            .addInterceptor { chain ->

                val originalRequest = chain.request()

                val token = tokenManager.getToken()

                val newRequest = originalRequest.newBuilder().apply {
                    if (!token.isNullOrEmpty()) {
                        addHeader(
                            "Authorization",
                            "Bearer $token"
                        )
                    }
                }.build()

                chain.proceed(newRequest)
            }
            .addInterceptor(loggingInterceptor)
            .build()
    }

    private val retrofit: Retrofit by lazy {

        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .client(okHttpClient)
            .addConverterFactory(
                // Send nulls, otherwise clearing a due date never reaches the server.
                GsonConverterFactory.create(
                    GsonBuilder().serializeNulls().create()
                )
            )
            .build()
    }

    val authApi: AuthApi by lazy {
        retrofit.create(AuthApi::class.java)
    }

    val taskApi: TaskApi by lazy {
        retrofit.create(TaskApi::class.java)
    }

    val agentApi: AgentApi by lazy {
        retrofit.create(AgentApi::class.java)
    }

}
