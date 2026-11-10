package com.example.apphear.live

import com.example.apphear.contextassist.RecognitionEvidence
import com.example.apphear.live.core.RecognitionEngine
import com.example.apphear.pipeline.recognition.RecognitionState
import com.example.apphear.pipeline.recognition.SentenceBuilder
import java.util.concurrent.ConcurrentLinkedQueue

/**
 * What V3's Recognition screen sees from the AppHear Live engine: the [RecognitionState], the committed
 * word's top-5 [RecognitionEvidence] and the signed sentence ([SentenceBuilder], as with Candidate01).
 *
 * Word decisions come from the model thread ([offer]); the camera thread applies at most one per frame
 * ([frame]), so a commit reaches the screen in the same FrameResult stream, in order, with the same
 * camera-generation checks as before. [reset] starts a new session: decisions made for the old one are
 * dropped, event ids restart (as Candidate01's do).
 */
internal class LiveWordSession(private val glosses: List<String>, private val heldMs: Long = HELD_MS) {
    data class Output(val state: RecognitionState, val evidence: RecognitionEvidence?)

    private class Decision(val generation: Int, val event: RecognitionEngine.Event.Committed)

    private val decisions = ConcurrentLinkedQueue<Decision>()
    private val sentence = SentenceBuilder()
    private val noneIndex = glosses.indexOf(RecognitionEngine.NONE)
    @Volatile var generation = 0
        private set
    private var eventId = 0
    private var held: RecognitionState.Committed? = null
    private var heldUntilMs = Long.MIN_VALUE

    val sentenceText: String get() = sentence.text()
    val hasPendingDecisions: Boolean get() = decisions.isNotEmpty()

    fun clearSentence() = sentence.clear()

    fun removeSentenceWord(index: Int, expectedText: String): Boolean = sentence.removeAt(index, expectedText)

    /** Model thread: a word the commit gate accepted for the segment submitted in [generationAtSubmit]. */
    fun offer(generationAtSubmit: Int, event: RecognitionEngine.Event.Committed) {
        if (generationAtSubmit == generation) decisions.add(Decision(generationAtSubmit, event))
    }

    @Synchronized fun reset() {
        generation++
        decisions.clear()
        eventId = 0
        held = null
        heldUntilMs = Long.MIN_VALUE
    }

    /** Camera thread, once per frame the word engine saw. [signing]: a sign segment is in progress. */
    @Synchronized fun frame(tMs: Long, signing: Boolean): Output {
        var evidence: RecognitionEvidence? = null
        while (evidence == null) {
            val next = decisions.poll() ?: break
            if (next.generation == generation) evidence = commit(next.event, tMs)
        }
        val current = held
        val state = when {
            evidence != null -> checkNotNull(current)
            signing -> RecognitionState.Signing(emptyList())
            current != null && tMs < heldUntilMs -> current
            else -> {
                held = null
                RecognitionState.Idle
            }
        }
        return Output(state, evidence)
    }

    private fun commit(event: RecognitionEngine.Event.Committed, tMs: Long): RecognitionEvidence {
        val word = glosses.indexOf(event.word)
        val p = event.probabilities.takeIf { it.size == glosses.size }
            ?: FloatArray(glosses.size).also { if (word >= 0) it[word] = event.probability }
        // Top-5 over the 236 words only: "_none" is never a candidate for Context Assist.
        val top5 = glosses.indices.filter { it != noneIndex }.sortedByDescending { p[it] }.take(5)
            .let { ranked -> if (word >= 0) listOf(word) + ranked.filter { it != word }.take(4) else ranked }
            .toIntArray()
        sentence.add(event.word)
        eventId++
        held = RecognitionState.Committed(event.word, top5.first(), top5.map { glosses[it] })
        heldUntilMs = tMs + heldMs
        return RecognitionEvidence.fromExistingTop5(eventId, tMs, top5, p, glosses)
    }

    companion object {
        /** How long a committed word stays on the RECOGNIZED card when no new sign starts. */
        const val HELD_MS = 1000L
    }
}
