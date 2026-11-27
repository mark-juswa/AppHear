package com.example.apphear.remote

import android.content.Context
import android.util.Log
import com.example.apphear.domain.texttoasl.AslAnimationAsset
import com.example.apphear.domain.texttoasl.AslPhrasePlanner
import com.example.apphear.domain.texttoasl.AslTranslationPlanner
import com.example.apphear.ui.texttoasl.AndroidAssetAslCatalogLoader
import com.example.apphear.ui.texttoasl.AndroidAslGrammarLoader
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/**
 * What the avatar signs for one message, sent with it so the other phone plays exactly the clips this phone
 * would (no sign dictionary on the web). JSON: {"s": [{"a": source file, "n": animation, "t": type, "w": word}],
 * "u": [unsupported words]}. The web receiver maps "a#n" to a clip of its avatar pack.
 */
object TwoDeviceSignPlan {
    data class Step(val file: String, val animation: String?, val type: AslAnimationAsset.Type, val word: String)

    /** The server refuses plans over 16 KB; a plan this long is dropped and the text alone is shown. */
    const val MAX_CHARS = 12_000

    fun encode(steps: List<Step>, unsupported: List<String>): String? {
        if (steps.isEmpty()) return null
        val text = buildString {
            append("{\"s\":[")
            steps.forEachIndexed { i, step ->
                if (i > 0) append(',')
                append("{\"a\":").append(quote(step.file)).append(",\"n\":")
                append(step.animation?.let(::quote) ?: "null")
                append(",\"t\":").append(quote(step.type.name)).append(",\"w\":").append(quote(step.word)).append('}')
            }
            append("],\"u\":[").append(unsupported.joinToString(",", transform = ::quote)).append("]}")
        }
        return text.takeIf { it.length <= MAX_CHARS }
    }

    /** JSON string literal (plain Kotlin, so JVM tests need no Android JSON). */
    fun quote(value: String): String = buildString {
        append('"')
        for (c in value) when {
            c == '"' -> append("\\\"")
            c == '\\' -> append("\\\\")
            c < ' ' -> append("\\u%04x".format(c.code))
            else -> append(c)
        }
        append('"')
    }

    fun steps(queue: List<AslAnimationAsset>): List<Step> = queue.map {
        Step(it.assetPath.substringAfterLast('/'), it.replacement?.animationName, it.type, it.displayText)
    }
}

/** Plans text with the same catalog, grammar and planners as the avatar on this screen ([ReplyAvatarStage]). */
internal class TwoDeviceSignPlanner(context: Context) {
    private val app = context.applicationContext
    private val lock = Mutex()
    private var planner: AslTranslationPlanner? = null
    private var unavailable = false

    /** The plan for [text] as JSON, or null when nothing can be signed (the receiver then shows text only). */
    suspend fun plan(text: String): String? = withContext(Dispatchers.IO) {
        try {
            val current = lock.withLock { planner ?: if (unavailable) null else load() } ?: return@withContext null
            val plan = current.plan(text)
            TwoDeviceSignPlan.encode(TwoDeviceSignPlan.steps(plan.queue), plan.unsupportedTokens)
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.w(TAG, "[two-device] sign plan failed", error)
            null
        }
    }

    private fun load(): AslTranslationPlanner? = try {
        val catalog = AndroidAssetAslCatalogLoader(app, false).load()
        val grammar = AndroidAslGrammarLoader(app).load()
        AslTranslationPlanner(catalog, grammar, AslPhrasePlanner(catalog,
            completeWordFallback = com.example.apphear.BuildConfig.ASL_ALPHABET_FALLBACK_ENABLED,
            dictionarySequenceMode = com.example.apphear.BuildConfig.ASL_ASSET_PILOT_ENABLED,
                    glossRules = if (com.example.apphear.BuildConfig.AVATAR_VOCAB_V4_ENABLED) com.example.apphear.domain.texttoasl.AslGlossRules() else null)).also { planner = it }
    } catch (error: Exception) {
        Log.w(TAG, "[two-device] avatar catalog unavailable; sending text only", error)
        unavailable = true
        null
    }

    private companion object {
        const val TAG = "AppHearRemote"
    }
}
