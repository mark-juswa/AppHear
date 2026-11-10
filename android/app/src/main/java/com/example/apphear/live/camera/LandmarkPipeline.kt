package com.example.apphear.live.camera

// Copied from AppHear Live (I:/AppHearLive/repo @ 13846da). V3 changes: package; the frame callback also gets the ImageProxy; poseEveryFrame.

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.os.SystemClock
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import com.example.apphear.live.core.LandmarkFrame
import com.example.apphear.live.core.RawObservationAdapter
import com.google.mediapipe.framework.image.BitmapImageBuilder
import com.google.mediapipe.tasks.components.containers.NormalizedLandmark
import com.google.mediapipe.tasks.core.BaseOptions
import com.google.mediapipe.tasks.core.Delegate
import com.google.mediapipe.tasks.vision.core.RunningMode
import com.google.mediapipe.tasks.vision.handlandmarker.HandLandmarker
import com.google.mediapipe.tasks.vision.poselandmarker.PoseLandmarker
import java.io.Closeable

/**
 * CameraX analyzer: frame -> upright UNMIRRORED bitmap -> MediaPipe hands (2, every frame) + pose
 * lite (every [poseEvery] frames on its own thread, latest pose used) -> [LandmarkFrame].
 *
 * MediaPipe runs in VIDEO mode: the same tracking as Senya's LIVE_STREAM (the palm detector only
 * runs when a hand is lost), but synchronous, so stage times are measurable and frames stay ordered.
 * Faults on one frame skip that frame (collaborator's analyzer-supervisor idea); more than
 * [FAULT_BUDGET] faults in 10 s stop the pipeline and report once.
 *
 * GPU: [gpuHands] / [gpuPose] try the GPU delegate per landmarker (CPU fallback). Because the model was
 * trained on CPU landmarks, a parity probe first runs CPU copies on the same frames and measures the
 * difference ([ParityProbe]); the caller keeps the GPU only if [Parity.pass].
 */
class LandmarkPipeline(
    context: Context,
    private val poseEvery: Int = 3,
    /**
     * AppHear V3: while true, pose runs on the camera thread for every frame, so every frame carries a
     * fresh body pose (the guided demo's stroke detector was fitted on per-frame body points; a reused
     * pose looks like a held wrist). Used while the word model is paused, so the CPU is free.
     */
    private val poseEveryFrame: () -> Boolean = { false },
    /** Try the GPU delegate for hands and pose (falls back to CPU if it cannot be created). */
    gpuHands: Boolean = false,
    gpuPose: Boolean = false,
    /** Run the GPU-vs-CPU parity probe (once per install is enough; the caller remembers a pass). */
    runProbe: Boolean = true,
    private val onFrame: (LandmarkFrame, StageTimes, ImageProxy) -> Unit,
    private val onFatal: (String) -> Unit,
    /** Called once after the reused-buffer pixel check (first frames). */
    private val pixelCheck: (String) -> Unit = {},
    /** Called once when the GPU-vs-CPU parity probe finishes (only when a GPU delegate is in use). */
    private val onParity: (Parity) -> Unit = {},
) : ImageAnalysis.Analyzer, Closeable {

    /** GPU vs CPU landmark agreement on the same frames, in hand sizes / shoulder widths. */
    data class Parity(
        val handSamples: Int, val handMean: Double, val handP95: Double, val detectionAgreement: Double,
        val poseSamples: Int, val poseMean: Double,
    ) {
        /** Hands on GPU give the same landmarks as on CPU (within MediaPipe jitter). */
        val handPass: Boolean get() = handSamples >= 20 && handMean <= 0.03 && handP95 <= 0.08 && detectionAgreement >= 0.9
        /** Pose on GPU gives the same body points as on CPU. */
        val posePass: Boolean get() = poseSamples >= 5 && poseMean <= 0.03
        val pass: Boolean get() = handPass && posePass
        override fun toString() = "hands n=$handSamples mean=${"%.4f".format(handMean)} p95=${"%.4f".format(handP95)} " +
            "detAgree=${"%.2f".format(detectionAgreement)} pose n=$poseSamples mean=${"%.4f".format(poseMean)} handPass=$handPass posePass=$posePass"
    }

    data class StageTimes(val convertMs: Double, val handMs: Double, val poseMs: Double, val totalMs: Double)

    /** Delegates actually in use, e.g. "GPU" / "CPU". */
    val handDelegate: String
    val poseDelegate: String
    private val hands: HandLandmarker
    private val pose: PoseLandmarker
    private var probeHands: HandLandmarker? = null
    private var probePose: PoseLandmarker? = null
    private val probe = ParityProbe()

    init {
        val gpuHands = if (gpuHands) runCatching { buildHands(context, Delegate.GPU) }.getOrNull() else null
        hands = gpuHands ?: buildHands(context, Delegate.CPU)
        handDelegate = if (gpuHands != null) "GPU" else "CPU"
        val gpuPose = if (gpuPose) runCatching { buildPose(context, Delegate.GPU) }.getOrNull() else null
        pose = gpuPose ?: buildPose(context, Delegate.CPU)
        poseDelegate = if (gpuPose != null) "GPU" else "CPU"
        if (runProbe && gpuHands != null) probeHands = buildHands(context, Delegate.CPU)
        if (runProbe && gpuPose != null) probePose = buildPose(context, Delegate.CPU)
    }

    private fun buildPose(context: Context, delegate: Delegate): PoseLandmarker = PoseLandmarker.createFromOptions(
        context,
        PoseLandmarker.PoseLandmarkerOptions.builder()
            .setBaseOptions(BaseOptions.builder().setModelAssetPath(POSE_TASK).setDelegate(delegate).build())
            .setNumPoses(1)
            .setMinPoseDetectionConfidence(0.5f)
            .setMinPosePresenceConfidence(0.5f)
            .setMinTrackingConfidence(0.5f)
            .setRunningMode(RunningMode.VIDEO)
            .build(),
    )

    private fun buildHands(context: Context, delegate: Delegate): HandLandmarker = HandLandmarker.createFromOptions(
        context,
        HandLandmarker.HandLandmarkerOptions.builder()
            .setBaseOptions(BaseOptions.builder().setModelAssetPath(HAND_TASK).setDelegate(delegate).build())
            .setNumHands(2)
            .setMinHandDetectionConfidence(0.5f)
            .setMinHandPresenceConfidence(0.5f)
            .setMinTrackingConfidence(0.5f)
            .setRunningMode(RunningMode.VIDEO)
            .build(),
    )

    private var frameCount = 0L
    private var lastTs = -1L
    @Volatile private var lastPose: FloatArray? = null
    @Volatile private var lastPoseMs = 0L
    @Volatile private var lastPoseCostMs = 0.0
    private val poseBusy = java.util.concurrent.atomic.AtomicBoolean(false)
    /** Pose input copy, reused; only written while [poseBusy] is false. */
    private var poseBuffer: Bitmap? = null
    private val poseExecutor = java.util.concurrent.Executors.newSingleThreadExecutor()
    private val faultTimes = ArrayDeque<Long>()
    @Volatile private var stopped = false

    override fun analyze(image: ImageProxy) {
        if (stopped) { image.close(); return }
        try {
            val t0 = SystemClock.elapsedRealtimeNanos()
            val upright = upright(image)
            val t1 = SystemClock.elapsedRealtimeNanos()
            var ts = image.imageInfo.timestamp / 1_000_000L
            if (ts <= lastTs) ts = lastTs + 1
            lastTs = ts
            val mp = BitmapImageBuilder(upright).build()
            val handResult = hands.detectForVideo(mp, ts)
            val t2 = SystemClock.elapsedRealtimeNanos()
            probeHands?.let { cpu -> probe.hands(handResult.landmarks(), cpu.detectForVideo(mp, ts).landmarks()) }
            // Body pose runs on its own thread so it never delays hand tracking; the latest result is used.
            if (poseEveryFrame() && poseBusy.compareAndSet(false, true)) {
                try {
                    val started = SystemClock.elapsedRealtimeNanos()
                    pose.detectForVideo(mp, ts).landmarks().firstOrNull()?.let { p ->
                        lastPose = poseArray(p)
                        lastPoseMs = ts
                    }
                    lastPoseCostMs = ms(SystemClock.elapsedRealtimeNanos() - started)
                } finally {
                    poseBusy.set(false)
                }
            } else if ((frameCount % poseEvery == 0L || lastPose == null) && poseBusy.compareAndSet(false, true)) {
                val poseCopy = poseBuffer?.takeIf { it.width == upright.width && it.height == upright.height }
                    ?: Bitmap.createBitmap(upright.width, upright.height, Bitmap.Config.ARGB_8888).also { poseBuffer = it }
                android.graphics.Canvas(poseCopy).drawBitmap(upright, 0f, 0f, null)
                val poseImage = BitmapImageBuilder(poseCopy).build()
                poseExecutor.execute {
                    try {
                        val started = SystemClock.elapsedRealtimeNanos()
                        val p = if (stopped) null else pose.detectForVideo(poseImage, ts).landmarks().firstOrNull()
                        probePose?.let { cpu -> if (!stopped) probe.pose(p, cpu.detectForVideo(poseImage, ts).landmarks().firstOrNull()) }
                        if (p != null) {
                            lastPose = poseArray(p)
                            lastPoseMs = ts
                        }
                        lastPoseCostMs = ms(SystemClock.elapsedRealtimeNanos() - started)
                    } catch (_: Exception) {
                    } finally {
                        poseBusy.set(false)
                    }
                }
            }
            val t3 = SystemClock.elapsedRealtimeNanos()
            frameCount++
            if ((probeHands != null || probePose != null) && probe.done()) finishProbe()
            @Suppress("DEPRECATION")
            val scores = handResult.handednesses().map { it.firstOrNull()?.score() ?: 0f }
            val detections = handResult.landmarks().map { lms -> FloatArray(42) { i -> if (i % 2 == 0) lms[i / 2].x() else lms[i / 2].y() } }
            val poseNow = lastPose?.takeIf { ts - lastPoseMs < 1000 }
            val frame = RawObservationAdapter.frame(ts, upright.width, upright.height, detections, scores, poseNow)
            onFrame(frame, StageTimes(ms(t1 - t0), ms(t2 - t1), lastPoseCostMs, ms(t3 - t0)), image)
        } catch (e: Exception) {
            val now = SystemClock.elapsedRealtime()
            faultTimes.addLast(now)
            while (faultTimes.isNotEmpty() && now - faultTimes.first() > 10_000) faultTimes.removeFirst()
            if (faultTimes.size > FAULT_BUDGET && !stopped) {
                stopped = true
                onFatal(e.javaClass.simpleName + ": " + (e.message ?: ""))
            }
        } finally {
            image.close()
        }
    }

    /**
     * Rotates to upright. Never mirrors: the model was trained on unmirrored frames.
     *
     * Reuses two bitmaps instead of allocating ~2.4 MB per frame (garbage-collection pauses on the camera
     * thread). For the first [PIXEL_CHECK_FRAMES] frames the old allocating path also runs and the pixels
     * are compared; any difference switches back to the old path for good (logged via [pixelCheck]).
     */
    private fun upright(image: ImageProxy): Bitmap {
        val rotation = image.imageInfo.rotationDegrees
        val fast = if (reuseBuffers) uprightReused(image, rotation) else null
        if (fast != null && pixelChecks < PIXEL_CHECK_FRAMES) {
            val reference = uprightAllocating(image, rotation)
            pixelChecks++
            if (!fast.sameAs(reference)) pixelMismatches++
            if (pixelChecks == PIXEL_CHECK_FRAMES) {
                if (pixelMismatches > 0) reuseBuffers = false
                pixelCheck("frames=$pixelChecks mismatches=$pixelMismatches reuse=$reuseBuffers")
            }
            if (!reuseBuffers) return reference
        }
        return fast ?: uprightAllocating(image, rotation)
    }

    private fun uprightAllocating(image: ImageProxy, rotation: Int): Bitmap {
        val bitmap = image.toBitmap()
        if (rotation == 0) return bitmap
        val m = Matrix().apply { postRotate(rotation.toFloat()) }
        return Bitmap.createBitmap(bitmap, 0, 0, bitmap.width, bitmap.height, m, true)
    }

    private var reuseBuffers = true
    private var pixelChecks = 0
    private var pixelMismatches = 0
    private var srcBuffer: Bitmap? = null
    private var dstBuffer: Bitmap? = null
    private val filterPaint = android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG)

    /** Same pixels as [uprightAllocating] when the RGBA plane is tightly packed; null otherwise. */
    private fun uprightReused(image: ImageProxy, rotation: Int): Bitmap? {
        val plane = image.planes.firstOrNull() ?: return null
        if (plane.pixelStride != 4 || plane.rowStride != image.width * 4) return null
        val src = srcBuffer?.takeIf { it.width == image.width && it.height == image.height }
            ?: Bitmap.createBitmap(image.width, image.height, Bitmap.Config.ARGB_8888).also { srcBuffer = it }
        plane.buffer.rewind()
        src.copyPixelsFromBuffer(plane.buffer)
        if (rotation == 0) return src
        val swap = rotation == 90 || rotation == 270
        val w = if (swap) src.height else src.width
        val h = if (swap) src.width else src.height
        val dst = dstBuffer?.takeIf { it.width == w && it.height == h }
            ?: Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888).also { dstBuffer = it }
        val m = Matrix().apply {
            postRotate(rotation.toFloat())
            // Same placement as Bitmap.createBitmap(..., matrix, true): map the rotated bounds to (0, 0).
            val r = android.graphics.RectF(0f, 0f, src.width.toFloat(), src.height.toFloat())
            mapRect(r)
            postTranslate(-r.left, -r.top)
        }
        android.graphics.Canvas(dst).drawBitmap(src, m, filterPaint)
        return dst
    }

    /** Ends the probe: closes the CPU copies and reports the result once. */
    private fun finishProbe() {
        val result = probe.result()
        probeHands?.close()
        probeHands = null
        val p = probePose
        probePose = null
        poseExecutor.execute { p?.close() }
        onParity(result)
    }

    /** Collects GPU-vs-CPU differences. Hands: matched by wrist, mean joint distance / hand size. */
    private class ParityProbe {
        private val handDiffs = ArrayList<Double>()
        private val poseDiffs = ArrayList<Double>()
        private var frames = 0
        private var agree = 0

        @Synchronized fun hands(gpu: List<List<NormalizedLandmark>>, cpu: List<List<NormalizedLandmark>>) {
            frames++
            if (gpu.size == cpu.size) agree++
            for (g in gpu) {
                val c = cpu.minByOrNull { dist(it[0], g[0]) } ?: continue
                var size = 0.0
                for (j in 1 until 21) size = maxOf(size, dist(c[j], c[0]))
                if (size <= 0.0) continue
                var sum = 0.0
                for (j in 0 until 21) sum += dist(g[j], c[j])
                handDiffs.add(sum / 21 / size)
            }
        }

        @Synchronized fun pose(gpu: List<NormalizedLandmark>?, cpu: List<NormalizedLandmark>?) {
            if (gpu == null || cpu == null) return
            val width = dist(cpu[11], cpu[12])
            if (width <= 0.0) return
            var sum = 0.0
            for (i in BODY) sum += dist(gpu[i], cpu[i])
            poseDiffs.add(sum / BODY.size / width)
        }

        @Synchronized fun done() = handDiffs.size >= PROBE_HANDS || frames >= PROBE_MAX_FRAMES

        @Synchronized fun result(): Parity {
            val h = handDiffs.sorted()
            return Parity(
                h.size,
                if (h.isEmpty()) 0.0 else h.average(),
                if (h.isEmpty()) 0.0 else h[(h.size * 95 / 100).coerceAtMost(h.size - 1)],
                if (frames == 0) 0.0 else agree.toDouble() / frames,
                poseDiffs.size,
                if (poseDiffs.isEmpty()) 0.0 else poseDiffs.average(),
            )
        }

        private fun dist(a: NormalizedLandmark, b: NormalizedLandmark) =
            kotlin.math.hypot((a.x() - b.x()).toDouble(), (a.y() - b.y()).toDouble())

        companion object {
            const val PROBE_HANDS = 60
            const val PROBE_MAX_FRAMES = 600
            val BODY = intArrayOf(11, 12, 13, 14, 15, 16)
        }
    }

    fun resetTracking() {
        lastPose = null
    }

    override fun close() {
        stopped = true
        poseExecutor.shutdown()
        runCatching { poseExecutor.awaitTermination(2, java.util.concurrent.TimeUnit.SECONDS) }
        hands.close()
        pose.close()
        probeHands?.close()
        probePose?.close()
    }

    private fun ms(ns: Long) = ns / 1_000_000.0

    private fun poseArray(p: List<NormalizedLandmark>) = FloatArray(33 * 3) { i ->
        val lm = p[i / 3]
        when (i % 3) { 0 -> lm.x(); 1 -> lm.y(); else -> lm.visibility().orElse(0f) }
    }

    companion object {
        const val HAND_TASK = "mediapipe/hand_landmarker.task"
        const val POSE_TASK = "mediapipe/pose_landmarker_lite.task"
        const val FAULT_BUDGET = 5
        const val PIXEL_CHECK_FRAMES = 30
    }
}
