package com.example.apphear.live.ml

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da). V3 changes: package; manifest in debug assets live_word_mpn_01/.

import android.content.Context
import com.example.apphear.perceptionvnext.RecognitionV2
import com.example.apphear.live.core.WordClassifier
import org.json.JSONObject
import org.tensorflow.lite.DataType
import org.tensorflow.lite.Interpreter
import java.io.FileInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.channels.FileChannel
import java.security.MessageDigest

/**
 * V4 WORD (two transformer seeds averaged) on TFLite, 236 words (+ "_none" = not a sign when present). Loads `model/manifest.json`,
 * verifies schema and sha256 of every file (fail closed), then runs the 32-row model when the view
 * fits in 32 rows and the 96-row model otherwise (same weights, identical output).
 */
class WordModel(context: Context) : WordClassifier, AutoCloseable {
    val glosses: List<String>
    private val manifest: JSONObject
    private val short: Runner
    private var full: Runner? = null
    private val appContext = context.applicationContext
    @Volatile var lastInvokeMs = 0.0
        private set

    private class Runner(val rows: Int, val interpreter: Interpreter, val outputs: Int) {
        val features: ByteBuffer = ByteBuffer.allocateDirect(rows * 350 * 4).order(ByteOrder.nativeOrder())
        val mask: ByteBuffer = ByteBuffer.allocateDirect(rows).order(ByteOrder.nativeOrder())
        val output: ByteBuffer = ByteBuffer.allocateDirect(outputs * 4).order(ByteOrder.nativeOrder())
        var featureInput = -1
        var maskInput = -1

        init {
            for (i in 0 until interpreter.inputTensorCount) {
                val t = interpreter.getInputTensor(i)
                if (t.dataType() == DataType.FLOAT32 && t.shape().contentEquals(intArrayOf(1, rows, 350))) featureInput = i
                if (t.dataType() == DataType.BOOL && t.shape().contentEquals(intArrayOf(1, rows))) maskInput = i
            }
            require(featureInput >= 0 && maskInput >= 0) { "MODEL_IO_MISMATCH rows=$rows" }
            require(interpreter.getOutputTensor(0).shape().contentEquals(intArrayOf(1, outputs))) { "MODEL_OUTPUT_MISMATCH" }
        }

        fun run(view: RecognitionV2.TemporalView): FloatArray {
            features.clear()
            features.asFloatBuffer().put(view.features, 0, rows * 350)
            mask.clear()
            for (i in 0 until rows) mask.put(if (view.mask[i]) 1 else 0)
            mask.flip()
            output.clear()
            val inputs = arrayOfNulls<Any>(interpreter.inputTensorCount)
            inputs[featureInput] = features
            inputs[maskInput] = mask
            interpreter.runForMultipleInputsOutputs(inputs, mutableMapOf<Int, Any>(0 to output))
            output.position(0)
            return FloatArray(outputs).also { output.asFloatBuffer().get(it) }
        }
    }

    init {
        manifest = JSONObject(context.assets.open(MANIFEST).use { it.readBytes() }.toString(Charsets.UTF_8))
        require(manifest.getString("feature_schema") == RecognitionV2.FEATURE_SCHEMA) { "FEATURE_SCHEMA_MISMATCH" }
        val labels = manifest.getJSONArray("class_index_to_gloss")
        // 236 words, + "_none" at 236, optionally + newer glosses after it (liveWordAsset live_word_mpns_01).
        require(labels.length() == 236 || (labels.length() >= 237 && labels.getString(236) == "_none")) { "VOCAB_MISMATCH" }
        glosses = List(labels.length()) { labels.getString(it) }
        short = Runner(32, open(manifest.getJSONObject("short_model")), glosses.size)
    }

    private fun open(entry: JSONObject): Interpreter {
        val asset = entry.getString("asset")
        val bytes = appContext.assets.open(asset).use { it.readBytes() }
        require(sha256(bytes) == entry.getString("sha256")) { "MODEL_HASH_MISMATCH $asset" }
        val buffer = appContext.assets.openFd(asset).use { fd ->
            FileInputStream(fd.fileDescriptor).channel.use {
                it.map(FileChannel.MapMode.READ_ONLY, fd.startOffset, fd.declaredLength)
            }
        }
        return Interpreter(buffer, Interpreter.Options().setNumThreads(2).setUseXNNPACK(true))
    }

    override fun classify(view: RecognitionV2.TemporalView): FloatArray {
        val started = System.nanoTime()
        val n = view.realLength
        val runner = if (n <= short.rows && (0 until n).all { view.mask[it] }) short
        else full ?: Runner(96, open(manifest.getJSONObject("full_model")), glosses.size).also { full = it }
        val p = runner.run(view)
        lastInvokeMs = (System.nanoTime() - started) / 1e6
        return p
    }

    override fun close() {
        short.interpreter.close()
        full?.interpreter?.close()
    }

    companion object {
        /** liveWordAsset: the selected word model folder (default live_word_mpn_01, the shipped mpn_mean2). */
        val MANIFEST: String get() = "${com.example.apphear.BuildConfig.LIVE_WORD_ASSET_DIR}/manifest.json"
        fun sha256(bytes: ByteArray): String =
            MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
    }
}
