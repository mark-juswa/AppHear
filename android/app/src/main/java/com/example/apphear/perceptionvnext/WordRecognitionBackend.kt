package com.example.apphear.perceptionvnext

import android.content.Context
import android.util.Log
import androidx.camera.core.ImageProxy
import com.example.apphear.data.settings.RecognitionEngineSettings
import com.example.apphear.live.LiveMediaPipeBackend
import com.example.apphear.pipeline.CloseableFrameAnalyzer
import com.example.apphear.pipeline.FrameResult

/**
 * The live WORD recognizer the Recognition screen drives: a camera analyzer that also owns the signed
 * sentence. [Candidate01Backend] is the previous engine (DWPose + hand refiner + S2 + Recognition V2
 * packages) and the rollback; [LiveMediaPipeBackend] is AppHear Live (MediaPipe + stillness segmenter +
 * V4 WORD fine-tuned on MediaPipe). Both emit the same [FrameResult] / [PhoneRawObservation] stream,
 * so every feature on the screen is unchanged. The engine is picked in Settings (debug builds).
 */
internal interface WordRecognitionBackend : CloseableFrameAnalyzer {
    val sentenceText: String
    /** No sign is being decided (recognition coordination routes WORD/FINGERSPELL only when ready). */
    val isReady: Boolean
    val displayLabel: String
    val logLabel: String
    val camera: CameraSpec
    fun clearSentence()
    fun removeSentenceWord(index: Int, expectedText: String): Boolean
    fun resetTemporalSession()
    /** schoolWordLists: only [glosses] may be committed (null = every word). Only AppHear Live supports it. */
    fun setWordContext(name: String?, glosses: Collection<String>?) {}
}

/** Camera analysis request of a backend; the rear camera keeps its own 30 fps rule. */
internal data class CameraSpec(val analysisWidth: Int, val analysisHeight: Int, val frontFps: Int) {
    companion object {
        val CANDIDATE01 = CameraSpec(480, 360, 15)
    }
}

/** The previous engine, unchanged: [PhoneProductionSession] fed by [Candidate01FrameAnalyzer]. */
internal class Candidate01Backend(
    private val session: PhoneProductionSession,
    private val analyzer: Candidate01FrameAnalyzer,
    /** Set when AppHear Live was selected but could not start; shown in the debug engine label. */
    private val liveFailure: String? = null,
) : WordRecognitionBackend {
    override val sentenceText: String get() = session.sentenceText
    override val isReady: Boolean get() = session.isReady
    override val displayLabel: String
        get() = if (liveFailure == null) session.displayLabel else "${session.displayLabel} (AppHear Live unavailable)"
    override val logLabel: String get() = "Candidate01 package=${session.packageId}"
    override val camera = CameraSpec.CANDIDATE01
    override fun analyze(image: ImageProxy) = analyzer.analyze(image)
    override fun clearSentence() = session.clearSentence()
    override fun removeSentenceWord(index: Int, expectedText: String) = session.removeSentenceWord(index, expectedText)
    override fun resetTemporalSession() = analyzer.resetTemporalSession()
    override fun close() {
        analyzer.close()
        session.close()
    }
}

internal object WordRecognitionBackends {
    private const val TAG = "AppHearPhone"

    /**
     * Opens the engine selected in Settings. AppHear Live falls back to Candidate01 (V4 hybrid, then its
     * own fallbacks) when its files are missing or its startup checks fail; nothing else changes.
     */
    fun open(
        context: Context,
        onResult: (FrameResult) -> Unit,
        ownsObservation: ((PhoneRawObservation, ImageProxy) -> Boolean)?,
        poseEveryFrame: () -> Boolean,
        onFailure: (Throwable) -> Unit,
    ): WordRecognitionBackend {
        var liveFailure: String? = null
        if (RecognitionEngineSettings(context).current() == PhoneRecognitionConfiguration.LIVE_MEDIAPIPE) {
            try {
                return LiveMediaPipeBackend.open(context, onResult, ownsObservation, poseEveryFrame, onFailure)
            } catch (error: Throwable) {
                Log.e(TAG, "AppHear Live unavailable; falling back to Candidate01", error)
                liveFailure = error.message ?: error.javaClass.simpleName
            }
        }
        val session = PhoneProductionSession.load(context)
        return try {
            Candidate01Backend(session, Candidate01FrameAnalyzer(context, session, onResult, ownsObservation, onFailure),
                liveFailure)
        } catch (error: Throwable) {
            session.close()
            throw error
        }
    }
}
