package com.example.apphear.fingerspelling

import androidx.camera.core.ImageProxy
import com.example.apphear.perceptionvnext.PhoneRawObservation

/**
 * What the Recognition screen, the mode toolbar, recognition coordination and the guided demo drive in
 * FINGERSPELL mode. [FingerspellRuntime] is V3's fingerspelling (CTC / held-letter / streaming);
 * [com.example.apphear.live.LiveFingerspellRuntime] is AppHear Live's A-Z engine (used only with the
 * AppHear Live word engine, flag `fingerspellLive`). Both publish the same [FingerspellSnapshot].
 * Every call comes from the camera executor.
 */
internal interface FingerspellOwner : AutoCloseable {
    val snapshot: FingerspellSnapshot
    /** True while frames go to fingerspelling instead of WORD. */
    val fingerspellOwnsFrames: Boolean
    fun select(mode: RecognitionMode)
    fun consume(observation: PhoneRawObservation, image: ImageProxy)
    /** WORD frame seen while fingerspelling is available (V3 cadence diagnostics). */
    fun recordWordCadence(observation: PhoneRawObservation) {}
    /** Single-attempt capture (V3 non-continuous mode only). */
    fun start() {}
    fun finish() {}
    fun confirm()
    fun retry()
    fun clear()
    fun pause()
}
