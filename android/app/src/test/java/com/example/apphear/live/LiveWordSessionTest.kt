package com.example.apphear.live

import com.example.apphear.live.core.RecognitionEngine
import com.example.apphear.live.core.SignSegmenter
import com.example.apphear.pipeline.recognition.RecognitionState
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class LiveWordSessionTest {
    private val glosses = listOf("HELLO", "TIRED", "GOOD", "HOT", "EAT1", "NO", RecognitionEngine.NONE)
    private val segment = SignSegmenter.Segment(0, 500, emptyList(), SignSegmenter.EndReason.STILL)

    private fun committed(word: String, vararg p: Float) =
        RecognitionEngine.Event.Committed(word, p[glosses.indexOf(word)], emptyList(), segment, p)

    @Test
    fun acceptedWordReachesTheNextFrameWithTop5EvidenceWithoutNone() {
        val session = LiveWordSession(glosses)
        session.offer(session.generation, committed("TIRED", 0.05f, 0.6f, 0.1f, 0.02f, 0.01f, 0.03f, 0.19f))
        val out = session.frame(1000, signing = false)
        val state = out.state as RecognitionState.Committed
        assertEquals("TIRED", state.gloss)
        assertEquals(listOf("TIRED", "GOOD", "HELLO", "NO", "HOT"), state.candidates)
        assertNotNull(out.evidence)
        val evidence = out.evidence!!
        assertEquals(1, evidence.eventId)
        assertEquals("TIRED", evidence.originalGloss)
        assertTrue(evidence.topK.none { it.gloss == RecognitionEngine.NONE })
        assertEquals("TIRED", session.sentenceText)
    }

    @Test
    fun committedWordStaysShownOneSecondUnlessASignStarts() {
        val session = LiveWordSession(glosses)
        session.offer(session.generation, committed("HELLO", 0.9f, 0f, 0f, 0f, 0f, 0f, 0.1f))
        session.frame(1000, signing = false)
        val held = session.frame(1500, signing = false)
        assertTrue(held.state is RecognitionState.Committed)
        assertNull(held.evidence)
        assertTrue(session.frame(1600, signing = true).state is RecognitionState.Signing)
        assertEquals(RecognitionState.Idle, session.frame(2100, signing = false).state)
    }

    @Test
    fun oneWordPerFrameInOrder() {
        val session = LiveWordSession(glosses)
        session.offer(session.generation, committed("HELLO", 0.9f, 0f, 0f, 0f, 0f, 0f, 0.1f))
        session.offer(session.generation, committed("GOOD", 0f, 0f, 0.9f, 0f, 0f, 0f, 0.1f))
        assertEquals(1, session.frame(100, false).evidence!!.eventId)
        assertEquals(2, session.frame(170, false).evidence!!.eventId)
        assertNull(session.frame(240, false).evidence)
        assertEquals("HELLO GOOD", session.sentenceText)
    }

    @Test
    fun resetDropsWordsDecidedForTheOldSession() {
        val session = LiveWordSession(glosses)
        val old = session.generation
        session.offer(old, committed("HOT", 0f, 0f, 0f, 0.9f, 0f, 0f, 0.1f))
        session.reset()
        session.offer(old, committed("EAT1", 0f, 0f, 0f, 0f, 0.9f, 0f, 0.1f)) // decided after the reset
        assertNull(session.frame(100, false).evidence)
        assertEquals("", session.sentenceText)
        session.offer(session.generation, committed("NO", 0f, 0f, 0f, 0f, 0f, 0.9f, 0.1f))
        assertEquals(1, session.frame(170, false).evidence!!.eventId) // ids restart, like Candidate01
    }

    @Test
    fun sentenceEditsUseV3SentenceBuilder() {
        val session = LiveWordSession(glosses)
        session.offer(session.generation, committed("HELLO", 0.9f, 0f, 0f, 0f, 0f, 0f, 0.1f))
        session.frame(100, false)
        session.offer(session.generation, committed("GOOD", 0f, 0f, 0.9f, 0f, 0f, 0f, 0.1f))
        session.frame(170, false)
        assertTrue(session.removeSentenceWord(0, "HELLO GOOD"))
        assertEquals("GOOD", session.sentenceText)
        session.clearSentence()
        assertEquals("", session.sentenceText)
    }
}
