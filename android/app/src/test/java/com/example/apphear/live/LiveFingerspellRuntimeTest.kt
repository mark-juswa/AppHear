package com.example.apphear.live

import androidx.camera.core.ImageProxy
import com.example.apphear.fingerspelling.FingerspellPhase
import com.example.apphear.fingerspelling.FingerspellSnapshot
import com.example.apphear.fingerspelling.RecognitionMode
import com.example.apphear.live.core.TestFrames
import com.example.apphear.live.fingerspell.FingerspellContract
import com.example.apphear.live.fingerspell.FingerspellEngine
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.lang.reflect.Proxy

class LiveFingerspellRuntimeTest {
    private val image = Proxy.newProxyInstance(javaClass.classLoader, arrayOf(ImageProxy::class.java)) { _, _, _ -> null } as ImageProxy
    private val published = mutableListOf<FingerspellSnapshot>()
    private var wordResets = 0
    /** Static model always "A" (90 %); motion model always "_none". */
    private val runtime = LiveFingerspellRuntime(
        FingerspellEngine(
            { FloatArray(FingerspellContract.STATIC_LABELS.size) { if (it == 0) 0.9f else 0.1f / 23 } },
            { floatArrayOf(0f, 0f, 1f) }),
        resetWord = { wordResets++ }, publish = { published += it }, log = {})
    private var t = 0L

    /** [ms] of camera frames at 15 fps, with the hand held still (or absent). */
    private fun feed(ms: Long, hand: Boolean = true) {
        val end = t + ms
        while (t < end) {
            val frame = TestFrames.frame(t, right = if (hand) TestFrames.hand(300f, 250f) else null)
            runtime.consume(LiveObservations.of(frame, 0), image)
            t += 66
        }
    }

    @Test
    fun observationRoundTripGivesTheEngineAppHearLivesFrame() {
        val frame = TestFrames.frame(1234, right = TestFrames.hand(300f, 250f))
        val back = LiveFingerspellRuntime.frameOf(LiveObservations.of(frame, 3))
        assertEquals(1234L, back.tMs)
        assertEquals(null, back.hands[0])
        assertEquals(frame.hands[1]!!.toList(), back.hands[1]!!.toList())
        assertEquals(frame.handScore.toList(), back.handScore.toList())
        assertEquals(frame.bodyXy.toList(), back.bodyXy.toList())
    }

    @Test
    fun wordModeIgnoresFramesAndFingerspellModeSpellsHeldLetters() {
        runtime.select(RecognitionMode.WORD)
        feed(1000)
        assertEquals(RecognitionMode.WORD, runtime.snapshot.mode)
        assertEquals("", runtime.snapshot.preview)

        runtime.select(RecognitionMode.FINGERSPELL)
        assertEquals(1, wordResets) // WORD session reset when fingerspelling takes the camera
        assertTrue(runtime.fingerspellOwnsFrames)
        feed(1000)
        assertEquals("A", runtime.snapshot.preview)
        assertEquals(FingerspellPhase.PREVIEW, runtime.snapshot.phase)
        assertEquals("A", runtime.snapshot.currentLetter)

        feed(1200, hand = false) // hand down: space
        assertEquals("A ", runtime.snapshot.preview)
        assertEquals("", runtime.snapshot.currentLetter)
    }

    @Test
    fun confirmMovesTheSpellingIntoConfirmedAndKeepsWordsApart() {
        runtime.select(RecognitionMode.FINGERSPELL)
        feed(1000)
        runtime.confirm()
        assertEquals("A", runtime.snapshot.confirmed)
        assertEquals("", runtime.snapshot.preview)
        assertEquals(FingerspellPhase.CAPTURING, runtime.snapshot.phase)
        feed(400, hand = false)
        feed(1000)
        assertEquals("A A", runtime.snapshot.confirmed + runtime.snapshot.preview)
        runtime.confirm()
        assertEquals("A A", runtime.snapshot.confirmed)
        runtime.clear()
        assertEquals("", runtime.snapshot.confirmed + runtime.snapshot.preview)
    }

    @Test
    fun pauseStopsLettersUntilSelectedAgain() {
        runtime.select(RecognitionMode.FINGERSPELL)
        runtime.pause()
        feed(1000)
        assertEquals("", runtime.snapshot.preview)
        assertTrue(runtime.fingerspellOwnsFrames) // still FINGERSPELL: frames stay away from WORD
        runtime.select(RecognitionMode.FINGERSPELL)
        feed(1000)
        assertEquals("A", runtime.snapshot.preview)
        runtime.select(RecognitionMode.WORD) // leaving drops the draft, like V3 continuous fingerspelling
        assertEquals(RecognitionMode.WORD, runtime.snapshot.mode)
        assertEquals("", runtime.snapshot.preview)
    }

    @Test
    fun snapshotsArePublishedOnlyWhenTheScreenChanges() {
        runtime.select(RecognitionMode.FINGERSPELL)
        published.clear()
        feed(3000) // 45 frames, one letter
        assertTrue("published ${published.size}", published.size <= 4)
        assertEquals(runtime.snapshot, published.last())
    }

    @Test
    fun watchingInWordModeNeverShowsLettersAndAStillHandIsNotSpelling() {
        runtime.select(RecognitionMode.WORD)
        val before = published.size
        var noticed = false
        while (t < 3000) {
            noticed = runtime.watch(LiveObservations.of(TestFrames.frame(t, right = TestFrames.hand(300f, 250f)), 0)) || noticed
            t += 66
        }
        assertEquals(false, noticed) // letters, but the hand shape never changes: not spelling
        assertEquals(before, published.size)
        assertEquals("", runtime.snapshot.preview)
        runtime.select(RecognitionMode.FINGERSPELL)
        assertEquals("", runtime.snapshot.preview) // nothing carried over without a noticed spelling
    }
}
