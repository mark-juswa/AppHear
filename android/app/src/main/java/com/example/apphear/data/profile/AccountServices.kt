package com.example.apphear.data.profile

import android.content.Context
import android.util.Log
import com.example.apphear.BuildConfig
import com.example.apphear.domain.profile.AccountException
import com.example.apphear.ui.settings.AppConfiguration
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

object AccountServices {
    /** Flag `profileAccounts` and a configured backend; a build without keys stays guest-only. */
    val enabled: Boolean get() = BuildConfig.PROFILE_ACCOUNTS_ENABLED && AppConfiguration.supabaseConfigured
    @Volatile private var instance: AccountRepository? = null
    private val background = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    fun repository(context: Context): AccountRepository = instance ?: synchronized(this) {
        instance ?: AccountRepository(
            SupabaseAccountApi(AppConfiguration.supabaseUrl, AppConfiguration.supabaseAnonKey),
            EncryptedAccountSessionStore(context.applicationContext, AppConfiguration.supabaseUrl.trimEnd('/')),
        ).also { instance = it }
    }

    /**
     * App start: load the remembered session so the account name is known everywhere (two-device display name),
     * not only after the Profile page opens. Never blocks the UI; a failure leaves the user as they were.
     */
    fun restoreAtStart(context: Context) {
        if (!enabled) return
        val app = context.applicationContext
        background.launch {
            try {
                repository(app).restore()
            } catch (exception: AccountException) {
                Log.i("AppHearAccount", "Session restore at start: ${exception.issue}")
            } catch (exception: RuntimeException) {
                Log.w("AppHearAccount", "Session restore at start failed", exception)
            }
        }
    }
}
