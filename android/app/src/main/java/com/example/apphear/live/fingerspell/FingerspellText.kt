package com.example.apphear.live.fingerspell

// Copied from AppHear Live (I:/AppHearLive/repo @ 3283210); only the package changed.

import java.util.Locale

/**
 * The spelled text: applies engine events, supports Backspace/Clear (keeping the engine in sync), and
 * offers word suggestions for the word being spelled. Not thread-safe: use it on the UI thread.
 */
class FingerspellText(private val engine: FingerspellEngine, words: List<String> = emptyList()) {
    private val sb = StringBuilder()
    private val words = words.map { it.trim().uppercase(Locale.ROOT) }.filter { it.isNotEmpty() && !it.startsWith("#") }.distinct()

    val text: String get() = sb.toString()

    /** Applies the events of one frame; returns true when the text changed. */
    fun apply(events: List<FingerspellEvent>): Boolean {
        for (e in events) when (e) {
            is FingerspellEvent.Letter -> sb.append(e.label)
            is FingerspellEvent.ReplaceLast -> if (sb.isNotEmpty() && sb.last() != ' ') sb.setCharAt(sb.length - 1, e.label[0]) else sb.append(e.label)
            FingerspellEvent.Space -> sb.append(' ')
            is FingerspellEvent.Undo -> sb.setLength(maxOf(0, sb.length - e.count))
        }
        return events.isNotEmpty()
    }

    fun backspace() {
        if (sb.isNotEmpty()) sb.setLength(sb.length - 1)
        sync()
    }

    fun clear() {
        sb.setLength(0)
        sync()
    }

    /** Replaces the word being spelled with [word] and adds a space. */
    fun accept(word: String) {
        val start = sb.lastIndexOf(" ") + 1
        sb.setLength(start)
        sb.append(word.uppercase(Locale.ROOT)).append(' ')
        sync()
    }

    /** The word being spelled first, then completions from the list (most common first). */
    fun suggestions(max: Int = 3): List<String> {
        val prefix = sb.substring(sb.lastIndexOf(" ") + 1)
        if (prefix.isEmpty() || max <= 0) return emptyList()
        return (listOf(prefix) + words.filter { it.startsWith(prefix) && it != prefix }).take(max)
    }

    private fun sync() = engine.onTextEdited(sb.isEmpty() || sb.last() == ' ')
}
