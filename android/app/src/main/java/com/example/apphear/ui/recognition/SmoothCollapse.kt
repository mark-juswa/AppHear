package com.example.apphear.ui.recognition

import android.view.View

/**
 * Opens and closes a section of the Recognition screen with a short fade and slide instead of a one-frame
 * jump. Only alpha and translation animate (drawn on the render thread with a hardware layer), so the
 * busy camera loop on the main thread does not make it stutter; the layout changes once, at the start of
 * an opening or the end of a closing. Repeated calls with the same target are ignored, so it is safe to
 * call on every layout pass.
 */
object SmoothCollapse {
    private const val OPEN_MS = 180L
    private const val CLOSE_MS = 140L
    private const val SLIDE_DP = 10f

    /** The state the section is going to (not its current, possibly still animating, visibility). */
    fun isOpen(view: View): Boolean = (view.getTag(KEY) as? Boolean) ?: (view.visibility == View.VISIBLE)

    /** [slideUp]: the section slides up as it closes (true for trays that hang below a button). */
    fun set(view: View, open: Boolean, slideUp: Boolean = true) {
        if (isOpen(view) == open && view.getTag(KEY) != null) return
        view.setTag(KEY, open)
        val slide = SLIDE_DP * view.resources.displayMetrics.density * if (slideUp) -1f else 1f
        view.animate().cancel()
        if (open) {
            if (view.visibility != View.VISIBLE) {
                view.alpha = 0f
                view.translationY = slide
                view.visibility = View.VISIBLE
            }
            view.animate().alpha(1f).translationY(0f).setDuration(OPEN_MS).withLayer().start()
        } else {
            if (view.visibility != View.VISIBLE) return
            view.animate().alpha(0f).translationY(slide).setDuration(CLOSE_MS).withLayer().withEndAction {
                if (view.getTag(KEY) == false) {
                    view.visibility = View.GONE
                    view.alpha = 1f
                    view.translationY = 0f
                }
            }.start()
        }
    }

    private val KEY = com.example.apphear.R.id.smoothCollapseTarget
}
