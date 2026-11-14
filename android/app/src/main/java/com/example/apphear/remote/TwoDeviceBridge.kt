package com.example.apphear.remote

import androidx.activity.ComponentActivity
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.launch

/**
 * Two-device conversation (twoDeviceConversation flag) on the hearing user's phone.
 * - Sends both sides to the other phone (web receiver), in order: what is said aloud here as SIGNED, the
 *   hearing person's replies as HEARING with the avatar's sign plan, so the receiver signs them.
 * - Replies the Deaf user types on the other phone are only shown in this phone's history ([showTyped]):
 *   they never become the signed message, are never said aloud and never start a turn here.
 * Main-thread API.
 */
class TwoDeviceBridge(
    activity: ComponentActivity,
    private val showTyped: (String) -> Unit,
) {
    private val planner = TwoDeviceSignPlanner(activity)
    private val outbox = Channel<Pair<String, RemoteKind>>(Channel.UNLIMITED)

    init {
        observe(activity)
        activity.lifecycleScope.launch {
            // One at a time, so a slow plan never lets a later message overtake an earlier one.
            for ((text, kind) in outbox) {
                if (!connected()) continue
                val plan = if (kind == RemoteKind.HEARING) planner.plan(text) else null
                RemoteConversations.sendFromHost(text, kind, plan)
            }
        }
    }

    /** [text] is being said aloud on this phone (the Deaf user's message). */
    fun spoke(text: String) {
        if (connected()) outbox.trySend(text to RemoteKind.SIGNED)
    }

    /** The hearing person replied (spoken or typed on this phone). */
    fun heard(text: String) {
        if (connected()) outbox.trySend(text to RemoteKind.HEARING)
    }

    private fun connected(): Boolean =
        RemoteConversations.active.value?.state?.value?.let { it.role == RemoteRole.HOST && it.phase == RemotePhase.Connected } == true

    @OptIn(ExperimentalCoroutinesApi::class)
    private fun observe(activity: ComponentActivity) {
        activity.lifecycleScope.launch {
            activity.repeatOnLifecycle(Lifecycle.State.STARTED) {
                RemoteConversations.active.flatMapLatest { it?.state ?: flowOf(null) }.collect { pickUp() }
            }
        }
    }

    private fun pickUp() {
        val link = RemoteConversations.active.value ?: return
        if (link.state.value.role != RemoteRole.HOST) return
        val fresh = link.state.value.typedFromPeer(link.playedSeq)
        if (fresh.isEmpty()) return
        link.playedSeq = fresh.maxOf { it.seq ?: 0L }
        fresh.forEach { showTyped(it.text) }
    }

    companion object {
        val enabled: Boolean get() = com.example.apphear.BuildConfig.TWO_DEVICE_CONVERSATION_ENABLED
    }
}
