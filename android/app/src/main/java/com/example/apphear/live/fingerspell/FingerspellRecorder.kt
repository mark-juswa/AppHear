package com.example.apphear.live.fingerspell

import com.example.apphear.live.core.LandmarkFrame
import java.io.BufferedWriter
import java.io.File

/**
 * Debug builds only: writes the hand landmarks of every FINGERSPELL-mode frame to
 * `files/fingerspell_capture/session_<epoch ms>.csv`, so real phone spelling can be replayed offline
 * through the Python twin (`ml/fingerspell/replay.py`) and decoders compared on the same frames.
 * Landmarks only (no image). One file per FINGERSPELL activation; at most [MAX_FILES] are kept.
 *
 * Row: t_ms, width, height, then 42 pixel floats for side 0 and 42 for side 1 (empty when absent).
 */
class FingerspellRecorder(private val dir: File) {
    private var out: BufferedWriter? = null

    fun start() {
        stop()
        dir.mkdirs()
        dir.listFiles()?.sortedBy { it.name }?.dropLast(MAX_FILES - 1)?.forEach { it.delete() }
        out = File(dir, "session_${System.currentTimeMillis()}.csv").bufferedWriter()
    }

    fun frame(f: LandmarkFrame) {
        val w = out ?: return
        val sb = StringBuilder(800)
        sb.append(f.tMs).append(',').append(f.width).append(',').append(f.height)
        for (side in 0..1) {
            val h = f.hands[side]
            for (i in 0 until 42) {
                sb.append(',')
                if (h != null) sb.append(h[i])
            }
        }
        w.write(sb.toString())
        w.newLine()
    }

    fun stop() {
        out?.let { runCatching { it.close() } }
        out = null
    }

    companion object {
        const val MAX_FILES = 40
    }
}
