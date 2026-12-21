package com.example.todo_list.ui

import androidx.test.core.app.ActivityScenario
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.assertion.ViewAssertions.matches
import androidx.test.espresso.matcher.ViewMatchers.isDisplayed
import androidx.test.espresso.matcher.ViewMatchers.isRoot
import androidx.test.espresso.matcher.ViewMatchers.withId
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.lifecycle.Lifecycle
import com.example.todo_list.MainActivity
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Espresso tests for the app's entry screen.
 *
 * The UI is built with Jetpack Compose, so Espresso's onView() can only see the
 * Android view hierarchy that hosts the Compose content (the window root and
 * android.R.id.content). Detailed widget checks are done in ChatScreenTest
 * using the Compose test APIs.
 */
@RunWith(AndroidJUnit4::class)
class MainActivityEspressoTest {

    @Test
    fun mainActivity_launches_and_contentIsDisplayed() {
        ActivityScenario.launch(MainActivity::class.java).use {
            onView(isRoot()).check(matches(isDisplayed()))
            onView(withId(android.R.id.content)).check(matches(isDisplayed()))
        }
    }

    @Test
    fun mainActivity_reachesResumedState() {
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            scenario.moveToState(Lifecycle.State.RESUMED)
            onView(withId(android.R.id.content)).check(matches(isDisplayed()))
        }
    }

    @Test
    fun mainActivity_survivesRecreation_andStillDisplaysContent() {
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            scenario.recreate() // simulates rotation / configuration change
            onView(withId(android.R.id.content)).check(matches(isDisplayed()))
        }
    }
}