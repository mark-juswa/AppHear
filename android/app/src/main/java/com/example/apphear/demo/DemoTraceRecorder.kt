package com.example.apphear.demo

import com.example.apphear.perceptionvnext.PhoneRawObservation
import java.io.BufferedWriter
import java.io.File
import java.util.concurrent.Executors

/**
 * Guided demo v2, step 1: practice recordings for fitting the stroke detector
 * (docs/guided-demo-flow-v2.md section 6). Debug builds only (guidedDemo flag).
 *
 * Writes one JSON line per analysed camera frame (hand and body landmark positions only, never images)
 * plus event lines that label the turns: which question was answered, the answer's expected sign count,
 * the pace, and 30-second rest / phone-handling captures. Files stay in the app's private storage until
 * pulled with tools/guided_demo/pull_traces.sh; they hold signers' movement data, so keep them out of git.
 */
object DemoTraceRecorder {
    const val SCHEMA = 1
    const val DIRECTORY = "demo_traces"

    @Volatile var recording = false
        private set
    @Volatile var signer = ""
        private set
    @Volatile var pace = "normal"
        set(value) {
            field = value
            event("pace", "pace" to value)
        }
    /** Signer answers recorded in this session. */
    @Volatile var answers = 0
        private set

    @Volatile private var turn = "idle"
    @Volatile private var turnId = 0
    private var startedMs = 0L
    private var writer: BufferedWriter? = null
    private val io = Executors.newSingleThreadExecutor()

    fun start(directory: File, signerId: String, device: String) {
        if (recording) stop()
        directory.mkdirs()
        val clean = signerId.trim().filter { it.isLetterOrDigit() || it == '-' || it == '_' }.take(20).ifEmpty { "signer" }
        startedMs = System.currentTimeMillis()
        val file = File(directory, "trace_${clean}_$startedMs.jsonl")
        signer = clean
        answers = 0
        turn = "idle"
        turnId = 0
        io.execute { writer = file.bufferedWriter() }
        recording = true
        write(DemoTraceFormat.obj("type" to "session", "schema" to SCHEMA, "signer" to clean, "device" to device,
            "started_ms" to startedMs, "pace" to pace))
    }

    fun stop() {
        if (!recording) return
        event("stop", "answers" to answers)
        recording = false
        io.execute {
            writer?.flush()
            writer?.close()
            writer = null
        }
    }

    /** Main thread: the current turn label ("ask", "sign", "speak", "rest", "handling", "idle"). */
    fun setTurn(name: String, vararg details: Pair<String, Any?>) {
        if (!recording || name == turn) return
        turn = name
        turnId++
        event("turn", "turn" to name, "k" to turnId, *details)
    }

    fun answerFinished(vararg details: Pair<String, Any?>) {
        if (!recording) return
        answers++
        event("sign_end", "k" to turnId, *details)
    }

    fun event(name: String, vararg fields: Pair<String, Any?>) {
        if (!recording) return
        write(DemoTraceFormat.obj("type" to "event", "name" to name, "ms" to System.currentTimeMillis() - startedMs, *fields))
    }

    /** Camera thread, every analysed frame: cheap when not recording. */
    internal fun frame(observation: PhoneRawObservation) {
        if (!recording) return
        write(DemoTraceFormat.frame(observation, turn, turnId))
    }

    private fun write(line: String) {
        io.execute {
            val out = writer ?: return@execute
            out.write(line)
            out.newLine()
        }
    }

    fun files(directory: File): List<File> =
        directory.listFiles { file -> file.name.endsWith(".jsonl") }.orEmpty().sortedBy { it.name }

    fun deleteAll(directory: File): Int = files(directory).count { it.delete() }
}

/** Trace lines as JSON text (no Android JSON classes, so it is unit-tested on the host). */
internal object DemoTraceFormat {
    fun frame(o: PhoneRawObservation, turn: String, turnId: Int): String = buildString {
        append("{\"type\":\"f\",\"i\":").append(o.sourceIndex)
        append(",\"t\":").append(num(o.timestampMs, 1))
        append(",\"w\":").append(o.sourceWidth).append(",\"h\":").append(o.sourceHeight)
        append(",\"turn\":").append(quote(turn)).append(",\"k\":").append(turnId)
        append(",\"hand\":[").append(o.handXy.joinToString(",") { side -> side.joinToString(",", "[", "]") { num(it.toDouble(), 1) } }).append(']')
        append(",\"hv\":[").append(o.handJointValid.joinToString(",") { quote(bits(it)) }).append(']')
        append(",\"ho\":[").append(o.handObserved.joinToString(",") { if (it) "1" else "0" }).append(']')
        append(",\"hp\":[").append(o.handPresence.joinToString(",") { num(it.toDouble(), 2) }).append(']')
        append(",\"body\":[").append(o.bodyXy.joinToString(",") { num(it.toDouble(), 1) }).append(']')
        append(",\"bv\":").append(quote(bits(o.bodyValid)))
        append(",\"bs\":[").append(o.bodySupport.joinToString(",") { num(it.toDouble(), 2) }).append(']')
        append('}')
    }

    fun obj(vararg fields: Pair<String, Any?>): String = fields.joinToString(",", "{", "}") { (key, value) ->
        quote(key) + ":" + when (value) {
            null -> "null"
            is Boolean -> value.toString()
            is Int, is Long -> value.toString()
            is Number -> num(value.toDouble(), 3)
            else -> quote(value.toString())
        }
    }

    private fun bits(values: BooleanArray) = values.joinToString("") { if (it) "1" else "0" }

    /** Rounded number; non-finite values become null so every line stays valid JSON. */
    private fun num(value: Double, decimals: Int): String {
        if (!value.isFinite()) return "null"
        val scale = Math.pow(10.0, decimals.toDouble())
        val rounded = Math.round(value * scale) / scale
        return if (rounded == Math.floor(rounded) && kotlin.math.abs(rounded) < 1e15) rounded.toLong().toString()
        else rounded.toBigDecimal().stripTrailingZeros().toPlainString()
    }

    fun quote(text: String): String = buildString {
        append('"')
        for (c in text) when (c) {
            '"' -> append("\\\"")
            '\\' -> append("\\\\")
            '\n' -> append("\\n")
            '\r' -> append("\\r")
            '\t' -> append("\\t")
            else -> if (c < ' ') append("\\u%04x".format(c.code)) else append(c)
        }
        append('"')
    }
}
