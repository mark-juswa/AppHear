package com.example.apphear.live

import android.content.Context
import android.os.SystemClock
import android.util.Log
import androidx.camera.core.ImageProxy
import com.example.apphear.live.camera.LandmarkPipeline
import com.example.apphear.live.core.LandmarkFrame
import com.example.apphear.live.core.RecognitionEngine
import com.example.apphear.live.core.SignSegmenter
import com.example.apphear.live.core.WordContext
import com.example.apphear.live.ml.GoldenCheck
import com.example.apphear.live.ml.WordModel
import com.example.apphear.perceptionvnext.CameraSpec
import com.example.apphear.perceptionvnext.PhoneRawObservation
import com.example.apphear.perceptionvnext.PhoneRecognitionConfiguration
import com.example.apphear.perceptionvnext.WordRecognitionBackend
import com.example.apphear.pipeline.FpsTracker
import com.example.apphear.pipeline.FrameResult
import com.example.apphear.pipeline.recognition.RecognitionState
import com.example.apphear.ui.PhoneOverlayFrame
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

/**
 * AppHear Live recognition (I:/AppHearLive/repo @ 13846da) behind V3's [WordRecognitionBackend]:
 * MediaPipe hands every frame + pose lite every 3rd frame -> stillness segmenter -> V4 WORD fine-tuned on
 * MediaPipe (with a not-a-sign class) -> commit gate. Emits the same [FrameResult] and
 * [PhoneRawObservation] stream as Candidate01, so the screen and every feature on it are unchanged.
 *
 * Threads: [analyze] runs on V3's camera executor (MediaPipe hands, observation hooks, segmenter); pose
 * runs on the pipeline's own thread; the word model and commit gate run on [modelExecutor]. Accepted
 * words return through [LiveWordSession] and are shown on the next camera frame.
 */
internal class LiveMediaPipeBackend private constructor(
    private val model: WordModel,
    private val engine: RecognitionEngine,
    private val onResult: (FrameResult) -> Unit,
    private val ownsObservation: ((PhoneRawObservation, ImageProxy) -> Boolean)?,
    private val onFailure: (Throwable) -> Unit,
) : WordRecognitionBackend {
    private val session = LiveWordSession(engine.glosses)
    private val modelExecutor: ExecutorService = Executors.newSingleThreadExecutor { Thread(it, "apphear-live-word") }
    /** Guards the engine's word memory (repeat block) between [RecognitionEngine.decide] and [RecognitionEngine.reset]. */
    private val engineLock = Any()
    private val pendingSegments = AtomicInteger(0)
    private val fps = FpsTracker()
    private lateinit var pipeline: LandmarkPipeline
    private var sourceIndex = 0
    private var frames = 0L
    @Volatile private var closed = false
    @Volatile private var failed = false

    override val camera = CameraSpec(LIVE_WIDTH, LIVE_HEIGHT, LIVE_FPS)
    override val displayLabel: String = PhoneRecognitionConfiguration.LIVE_MEDIAPIPE.label
    override val logLabel: String
        get() = "AppHearLive words=${engine.glosses.size} hands=${pipeline.handDelegate} pose=${pipeline.poseDelegate}"
    override val sentenceText: String get() = session.sentenceText
    override val isReady: Boolean get() = !engine.isSigning && pendingSegments.get() == 0 && !session.hasPendingDecisions

    /** Camera executor only. The pipeline closes [image] after the frame callback. */
    @Synchronized override fun analyze(image: ImageProxy) {
        if (closed || failed) {
            image.close()
            return
        }
        pipeline.analyze(image)
    }

    /** Camera thread, inside [analyze]. */
    private fun onLandmarks(frame: LandmarkFrame, times: LandmarkPipeline.StageTimes, image: ImageProxy) {
        if (failed) return
        try {
            val observation = LiveObservations.of(frame, sourceIndex++, times.totalMs)
            // Same hook as Candidate01: placement gate, reply pause, guided demo, fingerspelling.
            val owned = ownsObservation?.invoke(observation, image) == true
            val output = if (owned) null else {
                val step = engine.onFrame(frame)
                step.finished?.let(::submit)
                session.frame(frame.tMs, step.active)
            }
            val processedFps = fps.tick()
            if (++frames % PERF_LOG_EVERY == 0L) {
                Log.i(TAG, "perf fps=${"%.1f".format(processedFps)} handMs=${"%.1f".format(times.handMs)} " +
                    "poseMs=${"%.1f".format(times.poseMs)} totalMs=${"%.1f".format(times.totalMs)} " +
                    "wordMs=${"%.1f".format(model.lastInvokeMs)}")
            }
            onResult(FrameResult(
                hands = null,
                pose = null,
                imageWidth = observation.sourceWidth,
                imageHeight = observation.sourceHeight,
                fps = processedFps,
                isFrontCamera = true,
                qualityLabel = if (owned) "FINGERSPELL" else QUALITY_LABEL,
                poseEveryN = 1,
                recognition = output?.state ?: RecognitionState.Idle,
                phoneOverlay = PhoneOverlayFrame(
                    observation.sourceWidth, observation.sourceHeight,
                    observation.handXy, observation.handJointValid, observation.handObserved,
                    observation.handPresence, observation.handRoiCenterSide,
                    observation.bodyXy, observation.bodySupport, observation.bodyValid,
                ),
                phoneReady = sourceIndex >= READY_AFTER_FRAMES,
                phoneSentence = session.sentenceText,
                recognitionEvidence = output?.evidence,
            ))
        } catch (error: Throwable) {
            failed = true
            Log.e(TAG, "AppHear Live recognition stopped", error)
            onFailure(error)
        }
    }

    /** Camera thread: a finished sign segment goes to the word model; its word shows on a later frame. */
    private fun submit(segment: SignSegmenter.Segment) {
        if (closed) return
        val generation = session.generation
        pendingSegments.incrementAndGet()
        try {
            modelExecutor.execute {
                try {
                    if (closed) return@execute
                    val event = synchronized(engineLock) {
                        if (generation != session.generation) null else engine.decide(segment)
                    } ?: return@execute
                    val latency = SystemClock.elapsedRealtime() - segment.endMs
                    Log.i(TAG, "event=${event.javaClass.simpleName} ${describe(event)} dur=${segment.durationMs} " +
                        "end=${segment.reason} frames=${segment.frames.size} segFps=${"%.1f".format(segmentFps(segment))} wordMs=${"%.1f".format(model.lastInvokeMs)} " +
                        "latencyMs=${latency.takeIf { it in 0..10_000 } ?: -1}" +
                        engine.lastUnlisted.let { if (it.isEmpty()) "" else " list=${engine.context?.name} before=$it" })
                    if (event is RecognitionEngine.Event.Committed) session.offer(generation, event)
                } catch (error: Throwable) {
                    Log.e(TAG, "word decision failed; segment skipped", error)
                } finally {
                    pendingSegments.decrementAndGet()
                }
            }
        } catch (error: java.util.concurrent.RejectedExecutionException) {
            pendingSegments.decrementAndGet()
        }
    }

    /** Frames per second inside the segment (the rate the model saw while signing; the perf line averages idle too). */
    private fun segmentFps(segment: SignSegmenter.Segment): Double {
        val f = segment.frames
        val span = if (f.size < 2) 0L else f.last().tMs - f.first().tMs
        return if (span <= 0L) 0.0 else (f.size - 1) * 1000.0 / span
    }

    private fun describe(event: RecognitionEngine.Event) = when (event) {
        is RecognitionEngine.Event.Committed -> "word=${event.word} p=${"%.2f".format(event.probability)} " +
            "alts=${event.alternatives.joinToString("|") { it.first }}"
        is RecognitionEngine.Event.Uncertain -> "alts=${event.alternatives.joinToString("|") { "${it.first}:${"%.2f".format(it.second)}" }}"
        is RecognitionEngine.Event.Rejected -> "reason=${event.reason}"
    }

    override fun clearSentence() {
        session.clearSentence()
        engine.onTranscriptEdited()
    }

    override fun removeSentenceWord(index: Int, expectedText: String): Boolean =
        session.removeSentenceWord(index, expectedText).also { if (it) engine.onTranscriptEdited() }

    override fun setWordContext(name: String?, glosses: Collection<String>?) {
        val context = if (name == null || glosses == null) null else WordContext.of(name, glosses, engine.glosses)
        val changed = context?.name != engine.context?.name
        engine.context = context
        if (changed) Log.i(TAG, "word list ${context?.let { "${it.name} (${it.size} words)" } ?: "off"}")
    }

    /** A new camera generation, a placement/reply pause or fingerspelling hand-back: no stale segment or word. */
    @Synchronized override fun resetTemporalSession() {
        if (closed) return
        synchronized(engineLock) { engine.reset() }
        session.reset()
        pipeline.resetTracking()
        sourceIndex = 0
    }

    @Synchronized override fun close() {
        if (closed) return
        closed = true
        pipeline.close()
        modelExecutor.shutdown()
        runCatching { modelExecutor.awaitTermination(2, TimeUnit.SECONDS) }
        model.close()
    }

    companion object {
        private const val TAG = "AppHearLive"
        const val QUALITY_LABEL = "LIVE_MEDIAPIPE"
        /** AppHear Live was trained for and measured with 640x480 analysis at a fixed 30 fps. */
        const val LIVE_WIDTH = 640
        const val LIVE_HEIGHT = 480
        const val LIVE_FPS = 30
        private const val READY_AFTER_FRAMES = 4
        private const val PERF_LOG_EVERY = 150L

        /**
         * Loads and verifies the word model (manifest hashes, on-device golden parity), then MediaPipe.
         * Throws when anything is missing or differs; the caller then falls back to Candidate01.
         * [poseEveryFrame]: while true, every frame gets a fresh body pose (guided demo answers).
         */
        fun open(
            context: Context,
            onResult: (FrameResult) -> Unit,
            ownsObservation: ((PhoneRawObservation, ImageProxy) -> Boolean)?,
            poseEveryFrame: () -> Boolean,
            onFailure: (Throwable) -> Unit,
        ): LiveMediaPipeBackend {
            val model = WordModel(context)
            var backend: LiveMediaPipeBackend? = null
            try {
                val engine = RecognitionEngine(model, model.glosses,
                    SignSegmenter(SignSegmenter.Config(leadFrame = com.example.apphear.BuildConfig.LIVE_SEG_LEAD_FRAME)))
                GoldenCheck.run(context, engine, model)?.let { error(it) }
                val created = LiveMediaPipeBackend(model, engine, onResult, ownsObservation, onFailure)
                backend = created
                created.pipeline = LandmarkPipeline(
                    context,
                    poseEvery = com.example.apphear.BuildConfig.LIVE_POSE_EVERY,
                    poseEveryFrame = poseEveryFrame,
                    gpuHands = false,
                    gpuPose = false,
                    runProbe = false,
                    onFrame = created::onLandmarks,
                    onFatal = { message ->
                        created.failed = true
                        onFailure(IllegalStateException("AppHear Live camera pipeline stopped: $message"))
                    },
                    pixelCheck = { Log.i(TAG, "pixelCheck $it") },
                )
                return created
            } catch (error: Throwable) {
                backend?.modelExecutor?.shutdownNow()
                model.close()
                throw error
            }
        }
    }
}
