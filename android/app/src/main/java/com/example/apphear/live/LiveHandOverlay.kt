package com.example.apphear.live

// Drawing copied from AppHear Live ui/LandmarkOverlayView.kt (I:/AppHearLive/repo @ 3283210). V3 changes: a
// renderer used by V3's OverlayView (one overlay view on the screen) instead of a separate View.

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import androidx.core.content.ContextCompat
import com.example.apphear.R

/**
 * AppHear Live's hand overlay: both MediaPipe hands as brand-coloured bones with white joints, amber while a
 * sign is being segmented; no body skeleton, crop boxes or labels. Landmarks are upright unmirrored source
 * pixels; mapping follows PreviewView FILL_CENTER, x flipped for the mirrored front preview.
 */
internal class LiveHandOverlay(context: Context) {
    private val bone = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        strokeWidth = 6f; strokeCap = Paint.Cap.ROUND
        color = ContextCompat.getColor(context, R.color.color_brand_primary)
    }
    private val joint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = 0xFFFFFFFF.toInt() }
    private val activeBone = Paint(bone).apply { color = ContextCompat.getColor(context, R.color.color_status_warning) }

    /** [hands]: 2 sides x 42 pixel floats; [observed]: which sides are present. */
    fun draw(canvas: Canvas, width: Int, height: Int, sourceWidth: Int, sourceHeight: Int,
             hands: Array<FloatArray>, observed: BooleanArray, mirror: Boolean, signing: Boolean) {
        if (width <= 0 || height <= 0 || sourceWidth <= 0 || sourceHeight <= 0) return
        val scale = maxOf(width / sourceWidth.toFloat(), height / sourceHeight.toFloat())
        val dx = (width - sourceWidth * scale) / 2f
        val dy = (height - sourceHeight * scale) / 2f
        fun x(px: Float) = if (mirror) width - (px * scale + dx) else px * scale + dx
        fun y(py: Float) = py * scale + dy
        val paint = if (signing) activeBone else bone
        for (side in 0..1) {
            if (!observed[side]) continue
            val hand = hands[side]
            for ((a, b) in EDGES) {
                canvas.drawLine(x(hand[a * 2]), y(hand[a * 2 + 1]), x(hand[b * 2]), y(hand[b * 2 + 1]), paint)
            }
            for (j in 0 until 21) canvas.drawCircle(x(hand[j * 2]), y(hand[j * 2 + 1]), 6f, joint)
        }
    }

    private companion object {
        val EDGES = listOf(
            0 to 1, 1 to 2, 2 to 3, 3 to 4, 0 to 5, 5 to 6, 6 to 7, 7 to 8,
            5 to 9, 9 to 10, 10 to 11, 11 to 12, 9 to 13, 13 to 14, 14 to 15, 15 to 16,
            13 to 17, 0 to 17, 17 to 18, 18 to 19, 19 to 20,
        )
    }
}
