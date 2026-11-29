package com.example.apphear.data.settings

import android.content.Context
import com.example.apphear.BuildConfig
import com.example.apphear.domain.texttoasl.AslSigner

/** The user's Text-to-ASL signer (flag `avatarSigners`). Off, unset or unknown = the Original, as before. */
class AslSignerSettings(context: Context) {
    private val app = context.applicationContext
    private val preferences = app.getSharedPreferences("text_to_asl", Context.MODE_PRIVATE)

    /** Signers whose files are in this build (the Original always). */
    val available: List<AslSigner>
        get() = if (!BuildConfig.AVATAR_SIGNERS_ENABLED) listOf(AslSigner.ORIGINAL)
            else AslSigner.entries.filter { it == AslSigner.ORIGINAL || hasAsset(it.manifestPath) }

    val selectionAvailable: Boolean get() = available.size > 1

    fun current(): AslSigner {
        val saved = AslSigner.resolve(runCatching { preferences.getString(KEY_SIGNER, null) }.getOrNull(),
            BuildConfig.AVATAR_SIGNERS_ENABLED)
        return if (saved in available) saved else AslSigner.ORIGINAL
    }

    fun select(signer: AslSigner) {
        if (signer in available) preferences.edit().putString(KEY_SIGNER, signer.preferenceValue).apply()
    }

    /** The GLB to preload for the chosen signer, or null for the Original (callers keep their own path). */
    fun warmUpPath(): String? = current().takeIf { it != AslSigner.ORIGINAL }?.glbPath

    private fun hasAsset(path: String): Boolean = runCatching {
        app.assets.open(path).close()
        true
    }.getOrDefault(false)

    private companion object {
        const val KEY_SIGNER = "signer"
    }
}
