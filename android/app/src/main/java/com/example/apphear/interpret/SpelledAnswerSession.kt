package com.example.apphear.interpret

import android.content.Context
import android.util.Log
import com.example.apphear.conversation.ConversationTimeline
import com.example.apphear.coordination.CoordinationPolicyFile
import com.example.apphear.coordination.RecognitionCoordinator
import com.example.apphear.fingerspelling.RecognitionMode
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

/**
 * turnInterpreter, on the Recognition screen: reads each fingerspelled answer against the hearing person's
 * question. After the letters settle it shows the phone's reading at once, then (when that is not clear and the
 * AI is available) the AI's checked reading. All calls on the main thread.
 */
class SpelledAnswerSession private constructor(
    private val scope: CoroutineScope,
    private val appContext: Context,
    /** The reading for [words] changed; [aiPending] while the AI's reading is still coming. */
    private val onResult: (words: String, reading: SpelledInterpretation, aiPending: Boolean) -> Unit,
) {
    private var school: SchoolContext? = null
    private var classifier: RecognitionCoordinator? = null
    private var job: Job? = null
    private var pendingFor: Pair<String, String>? = null
    private var latest: Pair<String, SpelledInterpretation>? = null

    private fun load() {
        scope.launch {
            try {
                val (values, rules) = withContext(Dispatchers.IO) {
                    val json = appContext.assets.open(SchoolContext.ASSET).bufferedReader().use { JSONObject(it.readText()) }
                    require(json.getInt("schemaVersion") == SchoolContext.SCHEMA_VERSION)
                    val list = json.getJSONArray("values")
                    (0 until list.length()).map { i ->
                        val v = list.getJSONObject(i)
                        fun strings(key: String) = v.optJSONArray(key)?.let { a -> (0 until a.length()).map(a::getString) }.orEmpty()
                        KnownValue(v.getString("kind"), v.getString("name"), v.optString("full").ifEmpty { null },
                            strings("aliases"), strings("schools"))
                    } to CoordinationPolicyFile.read(appContext)
                }
                school = SchoolContext(values)
                classifier = RecognitionCoordinator(rules.first, RecognitionMode.WORD, rules.second)
                Log.i(TAG, "turn interpreter ready: values=${values.size} ai=${SpelledAnswerAi.available}")
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Log.w(TAG, "turn interpreter disabled: school context unavailable", error)
            }
        }
    }

    /** The answer kind [question] asks for, or null (no interpretation: the letters stay as they are). */
    fun kindFor(question: String?): AnswerKind? =
        question?.takeIf { it.isNotBlank() }?.let { AnswerKinds.of(classifier?.classify(it), it) }

    /** The fingerspelled words on screen changed (letters as read so far). */
    fun spellingChanged(words: String, question: String?, conversation: List<String>) {
        val reading = words.trim()
        val context = school ?: return
        val kind = kindFor(question)
        if (kind == null || SpellingResolver.letters(reading).length < 2) return clear()
        val key = reading to question.orEmpty()
        if (pendingFor == key) return
        job?.cancel()
        pendingFor = key
        latest = null
        val asked = question.orEmpty()
        job = scope.launch {
            delay(SETTLE_MS) // letters arrive one by one; read the answer once they pause
            // Literal by default: the letters as read. spelledAutocomplete: known values and the AI may correct them.
            val autocomplete = com.example.apphear.BuildConfig.SPELLED_AUTOCOMPLETE_ENABLED
            val local = if (autocomplete) SpelledAnswers.local(reading, kind, asked, context)
                else SpelledAnswers.literal(reading, kind, asked)
            val askAi = autocomplete && local.unsure && SpelledAnswerAi.available && SpelledAnswerCheck.asksAi(kind, reading)
            latest = reading to local
            onResult(reading, local, askAi)
            // The letters read help tune the matching; names (personal) are never logged.
            ConversationTimeline.mark("spelled_answer", "kind" to kind.name, "letters" to SpellingResolver.letters(reading).length,
                "read" to reading.takeIf { kind != AnswerKind.NAME }, "value" to local.value.takeIf { kind != AnswerKind.NAME },
                "source" to local.source.name, "options" to local.options.size, "ai" to askAi)
            if (!askAi) return@launch
            val started = System.currentTimeMillis()
            val ranked = SpellingResolver.rank(reading, context.forKind(kind))
            val ai = SpelledAnswerAi.interpret(reading, kind, asked, conversation, ranked)
            ConversationTimeline.mark("spelled_answer_ai", "ms" to (System.currentTimeMillis() - started),
                "result" to (ai?.source?.name ?: "none"))
            val final = ai ?: local
            latest = reading to final
            onResult(reading, final, false)
        }
    }

    /** The reading shown for [words], if any (SAY IT offers its options). */
    fun interpretationFor(words: String): SpelledInterpretation? = latest?.takeIf { it.first == words.trim() }?.second

    fun clear() {
        job?.cancel()
        job = null
        pendingFor = null
        latest = null
    }

    companion object {
        private const val TAG = "AppHearInterpret"
        /** Wait this long after the last letter before reading the answer. */
        const val SETTLE_MS = 900L

        fun create(scope: CoroutineScope, context: Context,
                   onResult: (String, SpelledInterpretation, Boolean) -> Unit): SpelledAnswerSession =
            SpelledAnswerSession(scope, context.applicationContext, onResult).also { it.load() }
    }
}
