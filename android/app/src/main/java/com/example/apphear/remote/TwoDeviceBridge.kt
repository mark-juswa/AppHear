package com.example.apphear.remote

import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.launch

/**
 * Two-device conversation (twoDeviceConversation flag) on the hearing user's phone.
 * - Replies the Deaf user types on the other phone (web receiver) are said aloud here, one at a time, as soon
 *   as the conversation can take a message ([trySay] returns false while it cannot; [drain] retries).
 * - Everything said aloud here goes to the other phone as a signed message, except those typed replies,
 *   which the other phone already shows. Hearing replies are sent by the conversation controller.
 * Main-thread API.
 */
class TwoDeviceBridge(
    owner: LifecycleOwner,
    private val trySay: (String) -> Boolean,
) {
    private val waiting = ArrayDeque<String>()
    private var waitingFor: RemoteLink? = null
    private var echo: String? = null
    private var draining = false

    init {
        observe(owner)
    }

    @OptIn(ExperimentalCoroutinesApi::class)
    private fun observe(owner: LifecycleOwner) {
        owner.lifecycleScope.launch {
            owner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                RemoteConversations.active.flatMapLatest { it?.state ?: flowOf(null) }.collect { pickUp() }
            }
        }
    }

    private fun pickUp() {
        val link = RemoteConversations.active.value
        if (link !== waitingFor) {
            waiting.clear()
            waitingFor = link
        }
        if (link == null || link.state.value.role != RemoteRole.HOST) return
        val fresh = link.state.value.typedFromPeer(link.playedSeq)
        if (fresh.isEmpty()) return
        link.playedSeq = fresh.maxOf { it.seq ?: 0L }
        fresh.forEach { waiting.addLast(it.text) }
        drain()
    }

    /** The conversation changed or the screen came back: say the next waiting reply if it can be said now. */
    fun drain() {
        if (draining) return
        val next = waiting.firstOrNull() ?: return
        draining = true
        try {
            echo = next.trim()
            if (trySay(next)) waiting.removeFirst() else echo = null
        } finally {
            draining = false
        }
    }

    /** [text] is being said aloud on this phone. */
    fun spoke(text: String) {
        if (echo != null && text.trim() == echo) {
            echo = null
            return
        }
        RemoteConversations.sendFromHost(text, RemoteKind.SIGNED)
    }

    companion object {
        val enabled: Boolean get() = com.example.apphear.BuildConfig.TWO_DEVICE_CONVERSATION_ENABLED
    }
}
