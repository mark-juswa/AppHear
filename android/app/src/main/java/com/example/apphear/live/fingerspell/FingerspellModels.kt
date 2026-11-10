package com.example.apphear.live.fingerspell

// Copied from AppHear Live (I:/AppHearLive/repo @ 3283210). V3 changes: package; models in debug assets live_fingerspell_01/.

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import org.tensorflow.lite.Interpreter
import java.io.FileInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.channels.FileChannel
import java.security.MessageDigest
import kotlin.math.abs

/**
 * The two fingerspelling TFLite models from `assets/fingerspell/` (git-ignored; produced by
 * `ml/fingerspell/export.py`). Loading checks the manifest (schema, labels, sha256 of every model)
 * and then the golden samples (PC TFLite probabilities must be reproduced here). Fail closed: any
 * mismatch throws. Load off the main thread, then hand the classifiers to [FingerspellEngine.setModels].
 */
class FingerspellModels private constructor(
    private val staticInterpreter: Interpreter,
    private val motionInterpreter: Interpreter,
    val motionConfig: MotionConfig,
    val stabilizerConfig: StabilizerConfig,
) : AutoCloseable {
    private val staticIn = direct(FingerspellContract.FLOATS)
    private val staticOut = direct(FingerspellContract.STATIC_LABELS.size)
    private val motionIn = direct(motionConfig.t * FingerspellContract.FLOATS)
    private val motionOut = direct(FingerspellContract.MOTION_LABELS.size)

    val static = StaticLetterClassifier { hand -> runStatic(hand) }
    val motion = MotionLetterClassifier { frames -> runMotion(frames) }

    @Synchronized
    private fun runStatic(hand: FloatArray): FloatArray {
        staticIn.clear()
        staticIn.asFloatBuffer().put(hand, 0, FingerspellContract.FLOATS)
        staticOut.clear()
        staticInterpreter.run(staticIn, staticOut)
        return read(staticOut, FingerspellContract.STATIC_LABELS.size)
    }

    @Synchronized
    private fun runMotion(frames: Array<FloatArray>): FloatArray {
        require(frames.size == motionConfig.t) { "MOTION_FRAMES ${frames.size}" }
        motionIn.clear()
        val fb = motionIn.asFloatBuffer()
        for (f in frames) fb.put(f, 0, FingerspellContract.FLOATS)
        motionOut.clear()
        motionInterpreter.run(motionIn, motionOut)
        return read(motionOut, FingerspellContract.MOTION_LABELS.size)
    }

    override fun close() {
        staticInterpreter.close()
        motionInterpreter.close()
    }

    companion object {
        const val DIR = "live_fingerspell_01"

        /** Loads and verifies the models; throws IllegalStateException/IllegalArgumentException on any mismatch. */
        fun load(context: Context): FingerspellModels {
            val assets = context.applicationContext.assets
            val manifest = JSONObject(text(context, "$DIR/manifest.json"))
            require(manifest.getString("schema") == FingerspellContract.SCHEMA) { "FINGERSPELL_SCHEMA_MISMATCH" }
            require(strings(manifest.getJSONArray("static_labels")) == FingerspellContract.STATIC_LABELS) { "STATIC_LABELS_MISMATCH" }
            require(strings(manifest.getJSONArray("motion_labels")) == FingerspellContract.MOTION_LABELS) { "MOTION_LABELS_MISMATCH" }
            fun open(entry: JSONObject): Interpreter {
                val asset = "$DIR/" + entry.getString("asset")
                val bytes = assets.open(asset).use { it.readBytes() }
                require(sha256(bytes) == entry.getString("sha256")) { "MODEL_HASH_MISMATCH $asset" }
                val buffer = assets.openFd(asset).use { fd ->
                    FileInputStream(fd.fileDescriptor).channel.use { it.map(FileChannel.MapMode.READ_ONLY, fd.startOffset, fd.declaredLength) }
                }
                return Interpreter(buffer, Interpreter.Options().setNumThreads(1).setUseXNNPACK(true))
            }
            val models = FingerspellModels(
                open(manifest.getJSONObject("static_model")),
                open(manifest.getJSONObject("motion_model")),
                motionConfig(manifest.getJSONObject("motion_config")),
                stabilizerConfig(manifest.getJSONObject("stabilizer_config")),
            )
            golden(context, models)?.let { models.close(); throw IllegalStateException(it) }
            return models
        }

        /** Golden check: the PC's TFLite probabilities for recorded samples must be reproduced on device. */
        private fun golden(context: Context, m: FingerspellModels): String? {
            val root = JSONObject(text(context, "$DIR/golden.json"))
            val tol = root.getDouble("tolerance")
            val st = root.getJSONArray("static")
            for (i in 0 until st.length()) {
                val c = st.getJSONObject(i)
                val probs = m.runStatic(floats(c.getJSONArray("landmarks")))
                val exp = c.getJSONArray("probabilities")
                for (k in 0 until exp.length()) if (abs(probs[k] - exp.getDouble(k)) > tol) return "GOLDEN_STATIC_MISMATCH case=$i"
            }
            val mo = root.getJSONArray("motion")
            for (i in 0 until mo.length()) {
                val c = mo.getJSONObject(i)
                val fr = c.getJSONArray("frames")
                val probs = m.runMotion(Array(fr.length()) { floats(fr.getJSONArray(it)) })
                val exp = c.getJSONArray("probabilities")
                for (k in 0 until exp.length()) if (abs(probs[k] - exp.getDouble(k)) > tol) return "GOLDEN_MOTION_MISMATCH case=$i"
            }
            return null
        }

        fun motionConfig(j: JSONObject): MotionConfig {
            val shapes = j.getJSONObject("start_shapes")
            return MotionConfig(
                t = j.getInt("t"),
                startSpeed = j.getDouble("start_speed").toFloat(),
                stopSpeed = j.getDouble("stop_speed").toFloat(),
                stopHoldMs = j.getLong("stop_hold_ms"),
                padMs = j.getLong("pad_ms"),
                minMs = j.getLong("min_ms"),
                maxMs = j.getLong("max_ms"),
                maxMissing = j.getDouble("max_missing").toFloat(),
                minConfidence = j.getDouble("min_confidence").toFloat(),
                replaceWindowMs = j.getLong("replace_window_ms"),
                startShapes = shapes.keys().asSequence().associateWith { strings(shapes.getJSONArray(it)) },
            )
        }

        fun stabilizerConfig(j: JSONObject) = StabilizerConfig(
            minConfidence = j.getDouble("min_confidence").toFloat(),
            windowMs = j.getLong("window_ms"),
            minVotes = j.getInt("min_votes"),
            voteRatio = j.getDouble("vote_ratio").toFloat(),
            gapMs = j.getLong("gap_ms"),
            spaceAfterMs = j.getLong("space_after_ms"),
        )

        private fun text(context: Context, asset: String) =
            context.applicationContext.assets.open(asset).use { it.readBytes() }.toString(Charsets.UTF_8)

        private fun strings(a: JSONArray) = List(a.length()) { a.getString(it) }
        private fun floats(a: JSONArray) = FloatArray(a.length()) { a.getDouble(it).toFloat() }
        private fun direct(n: Int): ByteBuffer = ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder())
        private fun read(b: ByteBuffer, n: Int): FloatArray {
            b.position(0)
            return FloatArray(n).also { b.asFloatBuffer().get(it) }
        }

        private fun sha256(bytes: ByteArray): String =
            MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
    }
}
