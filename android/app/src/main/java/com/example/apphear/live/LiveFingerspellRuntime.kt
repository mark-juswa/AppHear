package com.example.apphear.live

import android.util.Log
import androidx.camera.core.ImageProxy
import com.example.apphear.fingerspelling.FingerspellOwner
import com.example.apphear.fingerspelling.FingerspellPhase
import com.example.apphear.fingerspelling.FingerspellSnapshot
import com.example.apphear.fingerspelling.RecognitionMode
import com.example.apphear.fingerspelling.RecognitionModeController
import com.example.apphear.live.core.LandmarkFrame
import com.example.apphear.live.fingerspell.FingerspellEngine
import com.example.apphear.live.fingerspell.FingerspellEvent
import com.example.apphear.live.fingerspell.SpellingSpotter
import com.example.apphear.live.fingerspell.FingerspellModels
import com.example.apphear.live.fingerspell.FingerspellOutput
import com.example.apphear.live.fingerspell.FingerspellRecorder
import com.example.apphear.live.fingerspell.FingerspellText
import com.example.apphear.perceptionvnext.PhoneRawObservation

/**
 * AppHear Live's A-Z fingerspelling (hold-vote static letters, J/Z motion model, space after the hand
 * drops) behind V3's [FingerspellOwner], so the mode toolbar, SAY IT confirm dialog, recognition
 * coordination, Context Assist and the guided demo work as with V3's continuous fingerspelling:
 * [FingerspellSnapshot.preview] is the spelling in progress, [FingerspellSnapshot.confirmed] what SAY IT /
 * the review dialog confirmed, [FingerspellSnapshot.currentLetter] the letter being held.
 *
 * Input is the [PhoneRawObservation] the AppHear Live word backend emits: its hand joints are the
 * MediaPipe pixels of [LandmarkFrame] (copied unchanged), so the engine sees exactly what AppHear Live does.
 * Camera executor only; the static model runs per frame on it, like in AppHear Live.
 */
internal class LiveFingerspellRuntime(
    private val engine: FingerspellEngine,
    resetWord: () -> Unit,
    private val publish: (FingerspellSnapshot) -> Unit,
    private val onClose: () -> Unit = {},
    private val log: (String) -> Unit = { Log.i(TAG, it) },
    /** Debug builds: FINGERSPELL-mode landmarks to files for offline replay (null = off). */
    private val recorder: FingerspellRecorder? = null,
) : FingerspellOwner {
    private val owner = RecognitionModeController(resetWord)
    private val text = FingerspellText(engine)
    private var confirmed = ""
    private var letter = ""
    private var frames = 0
    private var active = false
    private var closed = false
    /** WORD mode: notices fingerspelling (turnInterpreter); [seed] = its letters, kept for the switch. */
    private val spotter = SpellingSpotter()
    private var seed: String? = null

    @Volatile override var snapshot = FingerspellSnapshot(RecognitionMode.WORD, FingerspellPhase.CAPTURING, "", "", 0, MESSAGE_WORD)
        private set
    override val fingerspellOwnsFrames: Boolean get() = owner.mode == RecognitionMode.FINGERSPELL

    @Synchronized override fun select(mode: RecognitionMode) {
        owner.select(mode)
        // Like V3 continuous fingerspelling: a mode switch drops the spelling in progress, keeps confirmed text.
        // A switch because fingerspelling was noticed keeps the letters already read.
        restart(clearText = true)
        if (mode == RecognitionMode.FINGERSPELL) applySeed() else seed = null
        spotter.reset()
        active = fingerspellOwnsFrames && !closed
        if (active) recorder?.start() else recorder?.stop()
        log("fingerspell mode=$mode")
        emit(force = true)
    }

    @Synchronized override fun watch(observation: PhoneRawObservation): Boolean {
        if (fingerspellOwnsFrames || closed) return false
        val frame = frameOf(observation)
        val out = engine.onFrame(frame)
        if (out.events.isNotEmpty()) text.apply(out.events)
        val letters = out.events.count { it is FingerspellEvent.Letter || it is FingerspellEvent.ReplaceLast }
        val spelling = spotter.onFrame(frame.tMs, frame.hands, letters)
        // Letters read during word signs are noise: forget them once no letter came for a while.
        if (!spotter.lettersRecent && text.text.isNotEmpty()) text.clear()
        if (!spelling) return false
        seed = text.text.filter { it in 'A'..'Z' }
        log("fingerspelling noticed in WORD mode letters=${seed?.length}")
        spotter.reset()
        return true
    }

    @Synchronized override fun consume(observation: PhoneRawObservation, image: ImageProxy) {
        if (!fingerspellOwnsFrames || !active || closed) return
        seed = null
        val frame = frameOf(observation)
        recorder?.frame(frame)
        val out = engine.onFrame(frame)
        frames++
        if (out.events.isNotEmpty()) {
            text.apply(out.events)
            log("fs events=${out.events} letter=${out.letter} conf=${"%.2f".format(out.confidence)} text=${text.text}")
        }
        letter = if (out.status == FingerspellOutput.Status.NO_HAND) "" else (out.letter ?: out.leadingLetter).orEmpty()
        emit(message = when {
            out.status == FingerspellOutput.Status.NO_HAND -> MESSAGE_NO_HAND
            text.text.isNotBlank() -> MESSAGE_CHECK
            else -> MESSAGE_HOLD
        })
    }

    /** SAY IT / review dialog: the spelling in progress joins the confirmed text (words separated by spaces). */
    @Synchronized override fun confirm() {
        val spelled = text.text.trim()
        if (!fingerspellOwnsFrames || spelled.isEmpty()) return
        confirmed = listOf(confirmed, spelled).filter { it.isNotEmpty() }.joinToString(" ")
        restart(clearText = true)
        emit(MESSAGE_ADDED, force = true)
    }

    @Synchronized override fun retry() {
        restart(clearText = true)
        emit(force = true)
    }

    @Synchronized override fun clear() {
        confirmed = ""
        restart(clearText = true)
        applySeed() // the switch that noticed spelling clears first: keep its letters
        emit(force = true)
    }

    /** Reply pause / placement hold: no letters until [select] re-arms it. */
    @Synchronized override fun pause() {
        active = false
        owner.pause()
        restart(clearText = false)
        emit(MESSAGE_PAUSED, force = true)
    }

    @Synchronized override fun close() {
        if (closed) return
        closed = true
        active = false
        recorder?.stop()
        onClose()
    }

    private fun applySeed() {
        seed?.takeIf { it.isNotEmpty() && fingerspellOwnsFrames }?.let { letters ->
            text.apply(letters.map { FingerspellEvent.Letter(it.toString()) })
        }
    }

    private fun restart(clearText: Boolean) {
        engine.reset()
        if (clearText) text.clear() else engine.onTextEdited(text.text.isEmpty() || text.text.endsWith(' '))
        letter = ""
        frames = 0
    }

    /** Publishes only when what the screen shows changed (AppHear Live: UI text only on change). */
    private fun emit(message: String? = null, force: Boolean = false) {
        val spelled = text.text
        // Displayed as confirmed + preview: keep a space between a confirmed word and the next one.
        val preview = if (confirmed.isNotEmpty() && spelled.isNotBlank() && !spelled.startsWith(' ')) " $spelled" else spelled
        val mode = owner.mode
        val next = FingerspellSnapshot(mode, if (preview.isBlank()) FingerspellPhase.CAPTURING else FingerspellPhase.PREVIEW,
            preview, confirmed, frames,
            message ?: if (mode == RecognitionMode.FINGERSPELL) MESSAGE_HOLD else MESSAGE_WORD,
            currentLetter = if (mode == RecognitionMode.FINGERSPELL) letter else "")
        val previous = snapshot
        if (!force && next.copy(observations = previous.observations) == previous) return
        snapshot = next
        publish(next)
    }

    companion object {
        private const val TAG = "AppHearLive"
        private const val MESSAGE_WORD = "WORD mode"
        private const val MESSAGE_NO_HAND = "Show your hand. Hold each letter still."
        private const val MESSAGE_HOLD = "Hold each letter still. Drop your hand for a space."
        private const val MESSAGE_CHECK = "Keep spelling, or SAY IT to check and speak."
        private const val MESSAGE_ADDED = "Spelling added. Spell the next word."
        private const val MESSAGE_PAUSED = "Recognition paused"

        /** [models]: loaded and verified off the main thread with [FingerspellModels.load]; closed with the runtime. */
        fun of(models: FingerspellModels, resetWord: () -> Unit, publish: (FingerspellSnapshot) -> Unit,
               recorder: FingerspellRecorder? = null,
               /** Non-null: streaming decoder v2 (natural + held spelling) instead of hold-vote. */
               streamConfig: com.example.apphear.live.fingerspell.StreamConfig? = null,
               /** Precision-first hold rules ([com.example.apphear.live.fingerspell.StabilizerConfig.precise]). */
               precise: Boolean = false,
               /** With [precise]: hold lock v2 + anchored J / Z ([com.example.apphear.live.fingerspell.StabilizerConfig.fixes]). */
               fixes: Boolean = false) =
            LiveFingerspellRuntime(
                FingerspellEngine(models.static, models.motion,
                    when { fixes -> models.motionConfig.fixes(); precise -> models.motionConfig.precise(); else -> models.motionConfig },
                    when { fixes -> models.stabilizerConfig.fixes(); precise -> models.stabilizerConfig.precise(); else -> models.stabilizerConfig },
                    streamConfig),
                resetWord, publish, onClose = models::close, recorder = recorder)

        /** The Live word backend's observation as AppHear Live's frame (hands copied unchanged, see [LiveObservations]). */
        fun frameOf(o: PhoneRawObservation): LandmarkFrame = LandmarkFrame(
            tMs = o.timestampMs.toLong(),
            width = o.sourceWidth,
            height = o.sourceHeight,
            hands = Array(2) { side -> if (o.handObserved[side]) o.handXy[side] else null },
            handScore = FloatArray(2) { side -> o.handPresence[side].takeIf { it.isFinite() } ?: 0f },
            bodyXy = o.bodyXy,
            bodyVisibility = o.bodySupport,
        )
    }
}
