package com.example.todo_list

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.core.content.ContextCompat
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.todo_list.auth.AuthRepository
import com.example.todo_list.auth.AuthViewModel
import com.example.todo_list.auth.AuthViewModelFactory
import com.example.todo_list.data.TaskDatabase
import com.example.todo_list.data.TaskRepository
import com.example.todo_list.data.remote.RetrofitClient
import com.example.todo_list.data.remote.TokenManager
import com.example.todo_list.notifications.NotificationHelper
import com.example.todo_list.ui.HomeScreen
import com.example.todo_list.ui.LoginScreen
import com.example.todo_list.ui.RegisterScreen
import com.example.todo_list.viewmodel.TaskViewModel
import com.example.todo_list.viewmodel.TaskViewModelFactory

class MainActivity : ComponentActivity() {

    private var incomingSharedText by mutableStateOf<String?>(null)

    private val notificationPermissionLauncher =
        registerForActivityResult(
            ActivityResultContracts.RequestPermission()
        ) { }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        RetrofitClient.initialize(applicationContext)

        handleIncomingIntent(intent)

        enableEdgeToEdge()

        NotificationHelper.createNotificationChannel(this)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val isGranted = ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED

            if (!isGranted) {
                notificationPermissionLauncher.launch(
                    Manifest.permission.POST_NOTIFICATIONS
                )
            }
        }

        val database = TaskDatabase.getDatabase(applicationContext)

        val tokenManager = TokenManager(applicationContext)

        val authRepository = AuthRepository(tokenManager)

        val authFactory = AuthViewModelFactory(authRepository)

        setContent {

            val authViewModel: AuthViewModel =
                viewModel(factory = authFactory)

            val authState by authViewModel.uiState.collectAsState()

            var currentScreen by remember {
                mutableStateOf("Login")
            }

            when {
                authState.isChecking -> {
                    Box(
                        modifier = Modifier.fillMaxSize(),
                        contentAlignment = Alignment.Center
                    ) {
                        CircularProgressIndicator()
                    }
                }

                authState.isLoggedIn && authState.userId != null -> {

                    val userId = authState.userId!!

                    val taskRepository = remember(userId) {
                        TaskRepository(
                            taskDao = database.taskDao(),
                            taskApi = RetrofitClient.taskApi,
                            userId = userId
                        )
                    }

                    val taskFactory = remember(userId) {
                        TaskViewModelFactory(
                            repository = taskRepository,
                            context = applicationContext
                        )
                    }

                    val taskViewModel: TaskViewModel =
                        viewModel(
                            key = "tasks_user_$userId",
                            factory = taskFactory
                        )

                    HomeScreen(
                        viewModel = taskViewModel,
                        initialSharedText = incomingSharedText,
                        onLogout = {
                            authViewModel.logout()
                            currentScreen = "Login"
                        }
                    )
                }

                currentScreen == "Register" -> {
                    RegisterScreen(
                        state = authState,
                        onRegister = { fullName, email, password ->
                            authViewModel.register(
                                fullName,
                                email,
                                password
                            )
                        },
                        onGoToLogin = {
                            authViewModel.clearError()
                            currentScreen = "Login"
                        }
                    )
                }

                else -> {
                    LoginScreen(
                        state = authState,
                        onLogin = { email, password ->
                            authViewModel.login(email, password)
                        },
                        onGoToRegister = {
                            authViewModel.clearError()
                            currentScreen = "Register"
                        }
                    )
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIncomingIntent(intent)
    }

    private fun handleIncomingIntent(intent: Intent?) {
        if (
            intent?.action == Intent.ACTION_SEND &&
            intent.type == "text/plain"
        ) {
            incomingSharedText =
                intent.getStringExtra(Intent.EXTRA_TEXT)
        }
    }
}