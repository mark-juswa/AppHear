package com.example.apphear.live.ml

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da). V3 changes: package; golden file in live_word_mpn_01/.

import android.content.Context
import com.example.apphear.live.core.RawObservationAdapter
import com.example.apphear.live.core.RecognitionEngine
import org.json.JSONObject
import kotlin.math.abs

/**
 * On-device end-to-end check run once at startup (Senya's golden-file idea): recorded MediaPipe
 * detections -> Kotlin adapter -> V2 features -> TFLite must reproduce the probabilities that the
 * Python adapter + V4 features + TFLite produced on the PC. Any drift = refuse to recognise.
 */
object GoldenCheck {
    /** liveWordAsset: the golden file of the selected word model folder (default live_word_mpn_01). */
    val ASSET: String get() = "${com.example.apphear.BuildConfig.LIVE_WORD_ASSET_DIR}/golden.json"

    fun run(context: Context, engine: RecognitionEngine, model: WordModel): String? {
        val root = JSONObject(context.assets.open(ASSET).use { it.readBytes() }.toString(Charsets.UTF_8))
        val cases = root.getJSONArray("cases")
        val tol = root.getDouble("tolerance")
        for (c in 0 until cases.length()) {
            val case = cases.getJSONObject(c)
            val w = case.getInt("width")
            val h = case.getInt("height")
            val framesJson = case.getJSONArray("frames")
            val frames = (0 until framesJson.length()).map { i ->
                val f = framesJson.getJSONObject(i)
                val dets = f.getJSONArray("hands")
                val hands = (0 until dets.length()).map { d -> dets.getJSONObject(d).getJSONArray("xy").let { a -> FloatArray(a.length()) { a.getDouble(it).toFloat() } } }
                val scores = (0 until dets.length()).map { d -> dets.getJSONObject(d).getDouble("score").toFloat() }
                val pose = if (f.isNull("pose")) null else f.getJSONArray("pose").let { a -> FloatArray(a.length()) { a.getDouble(it).toFloat() } }
                RawObservationAdapter.frame(f.getLong("t_ms"), w, h, hands, scores, pose)
            }
            val probs = model.classify(engine.view(frames))
            val expected = case.getJSONArray("expected_probabilities")
            var worst = 0.0
            for (i in 0 until expected.length()) worst = maxOf(worst, abs(probs[i] - expected.getDouble(i)))
            if (worst > tol) return "GOLDEN_MISMATCH case=$c max=$worst"
        }
        return null
    }
}
