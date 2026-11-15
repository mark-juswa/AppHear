package com.example.apphear.conversation.flow2

import android.Manifest
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.pm.PackageManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognizerIntent
import android.util.Log
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.appcompat.app.AlertDialog
import androidx.lifecycle.lifecycleScope
import com.example.apphear.sentenceassist.ConversationLine
import com.example.apphear.BuildConfig
import com.example.apphear.R
import com.example.apphear.contextassist.ConversationPhraseAssist
import com.example.apphear.contextassist.ConversationSource
import com.example.apphear.conversation.ConversationTimeline
import com.example.apphear.databinding.ActivityRecognitionBinding
import com.example.apphear.interpret.SpelledAnswerSession
import com.example.apphear.interpret.SpelledAnswers
import com.example.apphear.ui.speech.SpeechInputHelper

/**
 * conversationFlowV2 on the recognition screen: runs [ConversationFlow], owns in-app listening,
 * the microphone permission and the system-dialog fallback, and draws the sheet. Speech output,
 * clearing the signed words and avatar playback stay with the screen's existing owners ([Host]).
 * Create in onCreate (it registers activity-result launchers and saved state).
 */
class ConversationFlowController(
    private val activity: ComponentActivity,
    private val binding: ActivityRecognitionBinding,
    private val host: Host,
) : InAppSpeechListener.Callback {
    interface Host {
        /** Runs the existing Hear path, which ends in [sayText] with the final wording. */
        fun sayIt()
        /** turnInterpreter auto-say: confirms the spelling on screen and says [sentence] (no review dialog). */
        fun saySpelling(sentence: String)
        fun speak(text: String, onDone: () -> Unit)
        fun stopSpeaking()
        fun clearSignedWords()
        /** Remove only from the exact phrase reviewed by the signer. */
        fun removeSignedWord(forWords: String, index: Int)
        /** A hearing turn was just recorded for Context Assist while this screen is open. */
        fun hearingRecorded()
        /**
         * True while the hearing person replies (listening or typing), the phone speaks the message or
         * the avatar signs: recognition skips frames so the signer's resting hands cannot commit a word.
         */
        fun detectionHold(held: Boolean)
        /** Guided demo: switch recognition to fingerspelling (true) or back to words for a spelled answer. */
        fun setSpelling(on: Boolean)
        /** schoolWordLists: word signs allowed for the signer's answer ([glosses] null = every word). */
        fun wordList(name: String?, glosses: List<String>?) {}
    }

    private val main = Handler(Looper.getMainLooper())
    private val binder = ConversationSheetBinder(binding,
        onReplyTapped = { reply -> apply(ConversationFlow.signIt(state, demo?.avatarText(reply) ?: reply)) },
        onSignedWordTapped = ::offerRemoval,
    )
    private val speechBackend = AndroidSpeechBackend(activity)
    private val listener = InAppSpeechListener(speechBackend, hasPermission = { micPermitted() })
    private var state = FlowState()
    private var editorOpen = false
    private var lastWords: String? = null
    /** The current message came from fingerspelling, which keeps its confirm step (never auto-said). */
    private var messageIsSpelling = false
    /** Latest suggestion from sentence assist, kept so it survives arriving before its words do. */
    private data class SentenceState(val words: String, val suggestion: String?, val plain: String?, val building: Boolean,
                                     val note: String? = null)
    private var lastSuggestion: SentenceState? = null
    /** turnInterpreter: reads each fingerspelled answer against the question it answers; null when the flag is off. */
    private val interpreter: SpelledAnswerSession? = if (!BuildConfig.TURN_INTERPRETER_ENABLED) null else
        SpelledAnswerSession.create(activity.lifecycleScope, activity) { words, reading, aiPending ->
            if (demo?.active == true) return@create
            val next = SentenceState(words, reading.sentence, null, aiPending, SpelledAnswers.note(reading))
            lastSuggestion = next
            apply(ConversationFlow.suggestionReady(state, next.words, next.suggestion, null, next.building, next.note))
        }
    private var removalDialog: AlertDialog? = null
    /** schoolWordLists: the question's word list follows the hearing person's latest question; null when off. */
    private val wordLists: com.example.apphear.interpret.SchoolWordLists? = if (!BuildConfig.SCHOOL_WORD_LISTS_ENABLED) null else
        runCatching { com.example.apphear.interpret.SchoolWordLists.load(activity) }
            .onFailure { android.util.Log.w("AppHearFlow", "school word lists unavailable", it) }.getOrNull()
    private var wordListQuestion: String? = null
    private var permissionTicket: Long? = null
    private var systemDialogTicket: Long? = null
    private var stopped = false
    private var avatarNote: String? = null
    private var autoSaySeconds: Int? = null
    /** Auto-say diagnostics: the last logged (can say, ready, has message, held) and raised-hand log time. */
    private var lastAutoSayState: List<Boolean>? = null
    private var lastHandHoldMarkMs = 0L
    private var detectionHeld = false
    /** conversationAutoSay: says the message after the signer stops; null when the flag is off. */
    private val autoSayPolicy: AutoSayPolicy? = if (!BuildConfig.CONVERSATION_AUTO_SAY_ENABLED) null else
        runCatching { AutoSayPolicy.load(activity) }
            .onFailure { Log.w(TAG, "[conversation/flow2] auto-say policy unavailable; SAY IT stays manual", it) }
            .getOrNull()
    private val autoSay: AutoSay? = autoSayPolicy?.let { policy ->
                AutoSay(policy, { delayMs, task -> main.postDelayed(task, delayMs) }, main::removeCallbacks,
                    onCountdown = { seconds ->
                        if (seconds != null && autoSaySeconds == null) ConversationTimeline.mark("auto_say_countdown", "seconds" to seconds)
                        autoSaySeconds = seconds
                        draw()
                    },
                    onFire = ::autoSayNow,
                )
            }
    // Guided conversation demo (guidedDemo flag + Settings): a script drives this flow; real words are ignored.
    private val demoFlow = object : com.example.apphear.demo.GuidedDemoController.Flow {
        override val state: FlowState get() = this@ConversationFlowController.state
        override val typing: Boolean get() = editorOpen
        override fun showMessage(words: String, sentence: String) {
            lastWords = words
            apply(ConversationFlow.signedWordsChanged(state, words))
            apply(ConversationFlow.suggestionReady(state, words, sentence))
        }
        override fun sayNow() { ConversationFlow.displayedMessage(state)?.let(::sayText) }
        override fun listen() = apply(ConversationFlow.listen(state))
        override fun deliverReply(text: String) {
            if (state.phase == FlowPhase.AVATAR) apply(ConversationFlow.stop(state))
            apply(ConversationFlow.typedReply(state, text))
            demo?.replyDelivered(text)
        }
        override fun reset() {
            if (editorOpen) closeEditor()
            apply(ConversationFlow.stop(state))
            this@ConversationFlowController.state = FlowState(ticket = state.ticket + 1)
            lastWords = null
            lastSuggestion = null
            host.clearSignedWords()
            render()
        }
        override fun stop() = apply(ConversationFlow.stop(state))
        override fun clearMessage() = apply(ConversationFlow.clear(state))
        override fun redraw() = render()
        override fun setSpelling(on: Boolean) = host.setSpelling(on)
        override fun signerStarted() = apply(ConversationFlow.signerStarted(state))
    }
    private val demo: com.example.apphear.demo.GuidedDemoController? = if (!com.example.apphear.demo.GuidedDemoSettings.available) null else
        com.example.apphear.demo.GuidedDemoController(activity, binding, demoFlow).also { demo ->
            // Of the recognizer's own alternatives, take the one that matches a question in the demo's list.
            speechBackend.pickResult = { alternatives -> demo.bestHeard(alternatives) }
        }

    private val avatar = ReplyAvatarStage(activity, binding.conversationAvatarStage, object : ReplyAvatarStage.Listener {
        override fun note(ticket: Long, text: String) {
            if (ticket != state.ticket || state.phase != FlowPhase.AVATAR) return
            avatarNote = text
            render()
        }

        override fun finished(ticket: Long) = apply(ConversationFlow.avatarFinished(state, ticket))
    })

    private val permissionLauncher = activity.registerForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) {
        val ticket = permissionTicket ?: return@registerForActivityResult
        permissionTicket = null
        // Denied: the listener reports NO_PERMISSION and the flow falls back to the system dialog.
        if (ticket == state.ticket && state.phase == FlowPhase.LISTENING) listener.start(ticket, this)
    }

    // Remote conversation (remoteConversation flag): replies typed or said here also appear on a
    // paired phone as text and signing. This screen only shows a code; joining is on Text-to-ASL.
    private var remotePermissionsDone: ((Boolean) -> Unit)? = null
    private val remotePermissionLauncher = activity.registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions(),
    ) { result ->
        remotePermissionsDone?.invoke(result.values.all { it })
        remotePermissionsDone = null
    }
    private val remoteCard = if (!com.example.apphear.remote.RemoteConnectCard.enabled) null else
        com.example.apphear.remote.RemoteConnectCard(activity, activity, binding.remoteCard, binding.btnRemoteConnect,
            binding.remoteStatusPill, { permissions, done ->
                remotePermissionsDone = done
                remotePermissionLauncher.launch(permissions)
            }, hostOnly = true)

    // Two-device conversation (twoDeviceConversation flag): the other phone (web receiver) shows both sides and
    // signs the hearing replies; what the Deaf user types there joins this history and is said aloud at once.
    private val twoDevice = if (!com.example.apphear.remote.TwoDeviceBridge.enabled) null else
        com.example.apphear.remote.TwoDeviceBridge(activity,
            showTyped = { text -> apply(ConversationFlow.remoteTyped(state, text)) },
            trySay = ::sayRemote)
    private var remoteSpeaking = false

    private val systemDialog = activity.registerForActivityResult(
        ActivityResultContracts.StartActivityForResult(),
    ) { result ->
        val ticket = systemDialogTicket ?: return@registerForActivityResult
        systemDialogTicket = null
        val text = result.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull().orEmpty()
        apply(if (result.resultCode == Activity.RESULT_OK) ConversationFlow.replyHeard(state, ticket, text)
            else ConversationFlow.listenFailed(state, ticket, ListenFailure.NOT_HEARD))
    }

    private val back = object : OnBackPressedCallback(false) {
        override fun handleOnBackPressed() {
            if (editorOpen) closeEditor() else ConversationFlow.back(state)?.let(::apply)
        }
    }

    init {
        activity.onBackPressedDispatcher.addCallback(activity, back)
        activity.savedStateRegistry.consumeRestoredStateForKey(SAVED_KEY)?.let { state = ConversationFlow.restored(restore(it)) }
        activity.savedStateRegistry.registerSavedStateProvider(SAVED_KEY) { save(state) }
        binding.speakButton.setOnClickListener { onPrimary() }
        binding.conversationSecondaryA.setOnClickListener { onSecondary(binder.secondaryA) }
        binding.conversationSecondaryB.setOnClickListener { onSecondary(binder.secondaryB) }
        binding.conversationSuggestion.setOnClickListener {
            val use = state.message?.preferSigned == true
            ConversationTimeline.mark("suggestion_choice", "use" to use)
            apply(ConversationFlow.chooseSuggestion(state, use))
        }
        binding.conversationTypeReplyExpanded.setOnClickListener { onSecondary(ConversationSheetBinder.Secondary.TYPE_REPLY) }
        binding.conversationEditor.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_SEND) { sendTyped(); true } else false
        }
        render()
    }

    /** Raw signed words as displayed (S8 sentence or [spelling]); called every frame, so cheap. */
    fun signedWordsChanged(words: String, spelling: Boolean = false) {
        if (demo?.active == true) {
            // The script, not the recognizer, decides the message; a spelled answer only reads the letters.
            if (spelling) demo.spellingUpdate(words)
            return
        }
        if (spelling != messageIsSpelling) {
            messageIsSpelling = spelling
            render()
        }
        if (words == lastWords) return
        lastWords = words
        apply(ConversationFlow.signedWordsChanged(state, words))
        lastSuggestion?.takeIf { it.words == words.trim() }?.let {
            apply(ConversationFlow.suggestionReady(state, it.words, it.suggestion, it.plain, it.building, it.note))
        }
        if (spelling) interpreter?.spellingChanged(words, lastQuestion(), conversationLines().map {
            (if (it.fromSigner) "Signer: " else "Hearing: ") + it.text
        }) else interpreter?.clear()
    }

    /** turnInterpreter: the sentence suggested for the spelling [words], or null (show the letters). */
    fun spellingShown(words: String): String? = state.message
        ?.takeIf { it.signedWords == words.trim() && it.suggestion != null && it.note != null }
        ?.let { ConversationFlow.displayedMessage(state) }

    /** The hearing person's latest question or reply, which a spelled answer answers. */
    private fun lastQuestion(): String? = state.reply ?: state.history.lastOrNull { it.reply != null }?.reply

    /**
     * turnInterpreter: what SAY IT may say for the spelling [words] (label, sentence), the one on screen first;
     * empty when nothing was interpreted or the signer chose their letters (the letters are said as before).
     */
    fun spellingOptions(words: String): List<Pair<String, String>> {
        val reading = interpreter?.interpretationFor(words) ?: return emptyList()
        // "Use signed" was chosen: say the letters, as without the interpreter.
        if (state.message?.preferSigned == true) return emptyList()
        val options = reading.options.map { it.label to it.sentence }
        val shown = ConversationFlow.displayedMessage(state)
        val first = options.indexOfFirst { it.second == shown }
        return if (first <= 0) options else listOf(options[first]) + options.filterIndexed { i, _ -> i != first }
    }

    /** An accepted sentence-assist rendering for [words], or null; called every frame, so cheap. */
    fun suggestionFor(words: String, suggestion: String?, plain: String? = null, building: Boolean = false) {
        if (demo?.active == true) return
        val next = SentenceState(words.trim(), suggestion, plain, building)
        if (next == lastSuggestion) return
        lastSuggestion = next
        apply(ConversationFlow.suggestionReady(state, next.words, suggestion, plain, building))
    }

    /** Actual prior exchanges only; the prompt applies its configured context bound. */
    fun conversationLines(): List<ConversationLine> = ConversationFlow.contextLines(state)

    private fun offerRemoval(index: Int, word: String) {
        if (messageIsSpelling || stopped || editorOpen || state.phase != FlowPhase.READY || removalDialog != null) return
        val words = state.message?.signedWords ?: return
        val dialog = AlertDialog.Builder(activity)
            .setTitle(activity.getString(R.string.conversation_v2_remove_title, word))
            .setMessage(R.string.conversation_v2_remove_body)
            .setNegativeButton(R.string.conversation_v2_cancel, null)
            .setPositiveButton(R.string.conversation_v2_remove) { _, _ ->
                if (!stopped && state.phase == FlowPhase.READY && state.message?.signedWords == words) {
                    host.removeSignedWord(words, index)
                }
            }.create()
        removalDialog = dialog
        dialog.setOnDismissListener {
            removalDialog = null
            render()
        }
        render()
        dialog.show()
    }

    /** What SAY IT should speak for [words]: the chosen wording, or null if [words] are not the message. */
    fun chosenFor(words: String): String? = if (state.message?.signedWords == words.trim())
        ConversationFlow.displayedMessage(state) else null

    /** Camera-height fraction above which a hand counts as raised for auto-say; null when auto-say is off. */
    val autoSayRaisedHandMaxY: Float? get() = autoSay?.let { autoSayPolicy?.raisedHandMaxY }

    /**
     * The recognizer shows a sign in progress: auto-say waits for the signer to stop again. Not in a
     * guided demo: the script owns the message there, and the word model restarting when MESSAGE appears
     * would keep the countdown from ever starting. Raised hands still hold it ([handsObserved]).
     */
    fun signingActivity() {
        if (demo?.active == true) return
        autoSay?.activity()
    }

    /** Camera thread posts every analysed frame while a demo runs (and raised-hand frames otherwise). */
    fun handsObserved(up: Boolean, seen: Boolean, armRaised: Boolean = false, stroke: Boolean = false) {
        // A raised hand means the signer is still signing or about to: auto-say waits.
        if (up) {
            // Log (at most once a second) when a raised hand holds back a message that could be said.
            val now = System.currentTimeMillis()
            if (state.phase == FlowPhase.READY && state.message != null && now - lastHandHoldMarkMs >= 1_000L) {
                lastHandHoldMarkMs = now
                ConversationTimeline.mark("auto_say_hand_up")
            }
            autoSay?.activity()
        }
        demo?.handsObserved(up, seen, armRaised, stroke)
    }

    /** The speaker button during a demo: say the message on screen (never the spelling review dialog). */
    fun demoHear() {
        if (demo?.active != true) return
        if (demo.primaryShowsSayIt) demo.sayScripted()
        else if (state.phase == FlowPhase.READY) ConversationFlow.displayedMessage(state)?.let(::sayText)
    }

    /** Guided demo, after the signer finished: the MESSAGE sentence as CURRENT SIGN words, else null. */
    fun demoShownWords(): String? = demo?.shownWords()

    /** A guided demo is running: the script, not the recognizer, decides what is shown. */
    val demoActive: Boolean get() = demo?.active == true

    /**
     * The recognizer's latest sentence ([words], labels unused) and whether a sign is in progress.
     * True when a running demo drew the live area instead (each new recognized sign reveals the next
     * scripted sign).
     */
    fun demoRecognition(words: String, signing: Boolean): Boolean = demo?.recognizerUpdate(words, signing) == true

    /** Hardware keys (volume, presentation clicker) move a running demo on. */
    fun onKey(event: android.view.KeyEvent): Boolean = demo?.onKey(event) == true

    /** Final wording from the existing Hear path. */
    fun sayText(text: String) {
        // Said now (by tap, Hear or auto-say): never say these words again automatically.
        autoSay?.hold()
        ConversationTimeline.mark("say_it", "chars" to text.length)
        apply(ConversationFlow.sayText(state, text))
    }

    fun onStop() {
        remoteCard?.stop()
        stopped = true
        removalDialog?.dismiss()
        autoSay?.cancel()
        // The permission prompt and the system speech dialog pause this screen; their results return here.
        if (permissionTicket != null || systemDialogTicket != null) return
        if (editorOpen) closeEditor()
        ConversationFlow.back(state)?.let(::apply)
    }

    fun onStart() {
        remoteCard?.start()
        demo?.onStart()
        stopped = false
        render()
        twoDevice?.drain()
    }

    /**
     * Two-device: says [text], typed on the other phone, with the same voice as SAY IT, then listens for the
     * hearing person's reply. It never enters the SAYING turn, so it never shows as the signed message. While
     * this phone is saying a message or the hearing person is mid-sentence, it waits (false; retried later).
     */
    private fun sayRemote(text: String): Boolean {
        if (stopped || remoteSpeaking) return false
        if (state.phase == FlowPhase.SAYING) return false
        if (state.phase == FlowPhase.LISTENING) {
            if (state.partialReply.isNotBlank()) return false
            apply(ConversationFlow.stop(state)) // the microphone must not hear the phone's own voice
        }
        remoteSpeaking = true
        ConversationTimeline.mark("say_typed_remote", "chars" to text.length)
        host.speak(text) {
            main.post {
                remoteSpeaking = false
                if (!stopped && !editorOpen && state.phase in setOf(FlowPhase.READY, FlowPhase.NOT_HEARD, FlowPhase.REPLY)) {
                    apply(ConversationFlow.listen(state))
                }
                twoDevice?.drain()
            }
        }
        return true
    }

    fun onDestroy() {
        stopped = true
        removalDialog?.dismiss()
        main.removeCallbacksAndMessages(null)
        listener.destroy()
        avatar.destroy()
        remoteCard?.destroy()
        demo?.onDestroy()
    }

    private fun onPrimary() {
        if (editorOpen) { sendTyped(); return }
        val demoRunning = demo?.active == true
        if (demoRunning && demo?.primaryShowsSayIt == true) { demo.sayScripted(); return }
        when (ConversationFlow.primaryAction(state)) {
            PrimaryAction.SAY_IT -> if (demoRunning) ConversationFlow.displayedMessage(state)?.let(::sayText) else host.sayIt()
            PrimaryAction.LISTEN -> apply(ConversationFlow.listen(state))
            // Demo: STOP while the hearing person speaks means they finished their scripted line.
            // Open questions (any order) have no scripted line: STOP just stops listening.
            PrimaryAction.STOP -> if (demoRunning && state.phase == FlowPhase.LISTENING && demo?.stopEndsHearingTurn == true)
                demo.next() else apply(ConversationFlow.stop(state))
            PrimaryAction.SIGN_IT -> apply(ConversationFlow.signIt(state, demo?.avatarText(state.reply)))
            PrimaryAction.REPLAY -> apply(ConversationFlow.replay(state))
        }
    }

    private fun onSecondary(which: ConversationSheetBinder.Secondary?) {
        when (which) {
            ConversationSheetBinder.Secondary.LISTEN -> apply(ConversationFlow.listen(state))
            ConversationSheetBinder.Secondary.TYPE_REPLY, ConversationSheetBinder.Secondary.TYPE_INSTEAD -> openEditor()
            ConversationSheetBinder.Secondary.CANCEL -> closeEditor()
            ConversationSheetBinder.Secondary.CLOSE -> apply(ConversationFlow.stop(state))
            ConversationSheetBinder.Secondary.WAIT -> {
                ConversationTimeline.mark("auto_say_wait")
                autoSay?.hold()
                render()
            }
            null -> Unit
        }
    }

    private fun openEditor() {
        // Typing replaces listening; nothing keeps the microphone open behind the keyboard.
        if (state.phase == FlowPhase.LISTENING) apply(ConversationFlow.stop(state))
        editorOpen = true
        render()
        binding.conversationEditor.requestFocus()
        imm().showSoftInput(binding.conversationEditor, InputMethodManager.SHOW_IMPLICIT)
    }

    private fun closeEditor() {
        editorOpen = false
        imm().hideSoftInputFromWindow(binding.conversationEditor.windowToken, 0)
        binding.conversationEditor.text = null
        render()
    }

    private fun sendTyped() {
        val text = binding.conversationEditor.text?.toString().orEmpty()
        if (text.isBlank()) return
        closeEditor()
        // Demo: typing ends the hearing person's turn like speaking does; the script supplies the line.
        val scripted = demo?.scriptedReply()
        apply(ConversationFlow.typedReply(state, scripted ?: text))
        if (demo?.active == true && state.phase == FlowPhase.REPLY) demo.replyDelivered(scripted ?: text)
    }

    private fun apply(transition: Transition) {
        val before = state
        state = transition.state
        transition.effects.forEach(::run)
        render()
        demo?.onFlowChanged(before, state)
        twoDevice?.drain()
    }

    private fun run(effect: FlowEffect) {
        when (effect) {
            is FlowEffect.Speak -> {
                twoDevice?.spoke(effect.text)
                host.speak(effect.text) {
                    main.post { apply(ConversationFlow.sayingDone(state, effect.ticket)) }
                }
            }
            FlowEffect.StopSpeaking -> host.stopSpeaking()
            is FlowEffect.StartListening -> startListening(effect.ticket)
            FlowEffect.StopListening -> {
                listener.cancel()
                systemDialogTicket = null
            }
            is FlowEffect.OpenSystemListening -> openSystemDialog(effect.ticket)
            is FlowEffect.RecordHearing -> {
                ConversationTimeline.mark("reply_ready", "source" to effect.source.name, "chars" to effect.text.length,
                    "mode" to if (demo?.active == true) "demo" else "live")
                // A scripted reply never reaches Context Assist: its suggestions come from the script.
                if (demo?.active != true) {
                    ConversationPhraseAssist.recordHearingMessage(activity.applicationContext, effect.text,
                        if (effect.source == ReplySource.SPEECH) ConversationSource.SPEECH else ConversationSource.TYPED_TEXT)
                    host.hearingRecorded()
                }
                if (twoDevice != null) twoDevice.heard(effect.text)
                else com.example.apphear.remote.RemoteConversations.sendFromHost(effect.text)
            }
            FlowEffect.ClearSignedWords -> {
                lastWords = null
                host.clearSignedWords()
            }
            is FlowEffect.PlayAvatar -> {
                ConversationTimeline.mark("sign_it", "chars" to effect.text.length)
                avatarNote = null
                avatar.play(effect.text, effect.ticket)
            }
            FlowEffect.StopAvatar -> {
                avatarNote = null
                avatar.stop()
            }
        }
    }

    private fun startListening(ticket: Long) {
        ConversationTimeline.mark("listen_start")
        if (!micPermitted() && permissionTicket == null && !stopped) {
            permissionTicket = ticket
            permissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
            return
        }
        listener.start(ticket, this)
    }

    private fun openSystemDialog(ticket: Long) {
        ConversationTimeline.mark("listen_fallback")
        val launched = SpeechInputHelper.isAvailable(activity) && try {
            systemDialogTicket = ticket
            systemDialog.launch(SpeechInputHelper.createSpeechIntent(activity.getString(R.string.reply_speech_prompt)))
            true
        } catch (failure: ActivityNotFoundException) {
            Log.w(TAG, "[conversation/flow2] system speech dialog unavailable", failure)
            systemDialogTicket = null
            false
        }
        if (!launched) main.post { apply(ConversationFlow.listenFailed(state, ticket, ListenFailure.UNAVAILABLE)) }
    }

    // Listener callbacks arrive on the main thread, possibly inside start(); post to avoid re-entry.
    override fun partial(ticket: Long, text: String) {
        if (demo?.active == true) return // the scripted line is shown when they finish
        main.post { apply(ConversationFlow.partialReply(state, ticket, text)) }
    }

    override fun level(ticket: Long, rmsDb: Float) {
        if (ticket == state.ticket) binder.level(rmsDb)
    }

    override fun heard(ticket: Long, text: String) {
        main.post {
            // Demo: speech only marks the end of the hearing person's turn; the script supplies the words.
            val scripted = demo?.scriptedReply()
            apply(ConversationFlow.replyHeard(state, ticket, scripted ?: text))
            if (demo?.active == true && state.phase == FlowPhase.REPLY) demo.replyDelivered(scripted ?: text)
        }
    }

    override fun failed(ticket: Long, failure: ListenFailure) {
        ConversationTimeline.mark("listen_failed", "reason" to failure.name)
        main.post { apply(ConversationFlow.listenFailed(state, ticket, failure)) }
    }

    private fun updateWordList() {
        val lists = wordLists ?: return
        val question = lastQuestion()
        if (question == wordListQuestion) return
        wordListQuestion = question
        val pick = lists.forQuestion(question)
        ConversationTimeline.mark("word_list", "list" to (pick?.name ?: "off"), "score" to (pick?.score ?: 0.0))
        host.wordList(pick?.name, pick?.glosses)
    }

    private fun render() {
        updateWordList()
        val canSay = ConversationFlow.autoSayAllowed(state, editorOpen, messageIsSpelling && !spellingSayable(),
            demo?.active == true, stopped, removalDialog != null)
        val ready = state.message?.let { !it.building || it.preferSigned } != false
        autoSay?.update(state.message?.signedWords, canSay = canSay, ready = ready)
        val armState = listOf(canSay, ready, state.message != null, autoSay?.holding == true)
        if (autoSay != null && armState != lastAutoSayState) {
            lastAutoSayState = armState
            ConversationTimeline.mark("auto_say_state", "can" to canSay, "ready" to ready, "message" to (state.message != null),
                "held" to (autoSay.holding), "phase" to state.phase.name, "spelling" to messageIsSpelling,
                "editor" to editorOpen, "stopped" to stopped)
        }
        draw()
    }

    private fun draw() {
        val demoRunning = demo?.active == true
        val held = demo?.holdsWordModel == true ||
            editorOpen || state.phase in setOf(FlowPhase.SAYING, FlowPhase.LISTENING, FlowPhase.AVATAR)
        if (held != detectionHeld) {
            detectionHeld = held
            ConversationTimeline.mark("detection_hold", "held" to held)
            host.detectionHold(held)
        }
        binder.render(state, editorOpen, avatarNote, autoSaySeconds, detectionHeld && !demoRunning, messageIsSpelling,
            demo = if (!demoRunning) null else ConversationSheetBinder.Demo(demo?.notice ?: demo?.recordingCue, demo?.primaryShowsSayIt == true))
        back.isEnabled = editorOpen ||
            state.phase in setOf(FlowPhase.SAYING, FlowPhase.LISTENING, FlowPhase.AVATAR)
    }

    /** The auto-say countdown ran out: the same path as tapping SAY IT. */
    private fun autoSayNow() {
        if (state.phase != FlowPhase.READY || state.message == null || editorOpen || stopped) return
        ConversationTimeline.mark("auto_say", "spelling" to messageIsSpelling)
        when {
            demo?.active == true -> ConversationFlow.displayedMessage(state)?.let(::sayText)
            messageIsSpelling -> ConversationFlow.displayedMessage(state)?.let(host::saySpelling)
            else -> host.sayIt()
        }
    }

    /**
     * turnInterpreter: a spelled answer may be said automatically once its sentence is on screen and nothing
     * is left to choose (one reading fits). Otherwise SAY IT opens the choice, as before.
     */
    private fun spellingSayable(): Boolean {
        val message = state.message ?: return false
        if (message.suggestion == null || message.building) return false
        return interpreter?.interpretationFor(message.signedWords)?.needsChoice == false
    }

    private fun micPermitted() = ContextCompat.checkSelfPermission(activity, Manifest.permission.RECORD_AUDIO) ==
        PackageManager.PERMISSION_GRANTED

    private fun imm() = activity.getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager

    private companion object {
        const val TAG = "ConversationFlowV2"
        const val SAVED_KEY = "conversationFlowV2"

        /** Only what a rebuilt screen shows: the latest reply, history and the ticket. */
        fun save(s: FlowState): Bundle = Bundle().apply {
            putString("reply", s.reply)
            putStringArray("signed", s.history.map { it.signed.orEmpty() }.toTypedArray())
            putStringArray("replies", s.history.map { it.reply.orEmpty() }.toTypedArray())
            putLong("ticket", s.ticket)
        }

        fun restore(b: Bundle): FlowState {
            val signed = b.getStringArray("signed").orEmpty()
            val replies = b.getStringArray("replies").orEmpty()
            val history = signed.indices.map { i ->
                Exchange(signed[i].ifEmpty { null }, replies.getOrNull(i)?.ifEmpty { null })
            }
            return FlowState(reply = b.getString("reply"), history = history, ticket = b.getLong("ticket"))
        }
    }
}
