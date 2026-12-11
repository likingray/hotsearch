package com.hotsearch.widget

import android.app.Application
import androidx.work.WorkManager
import androidx.work.Configuration
import kotlinx.coroutines.CoroutineExceptionHandler
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob

class HotSearchApplication : Application(), Configuration.Provider {

    private val supervisorJob = SupervisorJob()
    private val exceptionHandler = CoroutineExceptionHandler { _, throwable ->
        throwable.printStackTrace()
    }
    val coroutineScope = CoroutineScope(supervisorJob + exceptionHandler)

    override fun onCreate() {
        super.onCreate()
        // Initialize WorkManager with default configuration
        WorkManager.initialize(this, Configuration.Builder().build())
    }

    override fun onTerminate() {
        super.onTerminate()
        supervisorJob.cancel()
    }

    override fun getWorkManagerConfiguration(): Configuration {
        return Configuration.Builder()
            .setMinimumLoggingLevel(android.util.Log.DEBUG)
            .build()
    }
}