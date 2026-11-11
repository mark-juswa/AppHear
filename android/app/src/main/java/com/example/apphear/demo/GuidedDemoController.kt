package com.example.apphear.demo

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.view.KeyEvent
import android.view.LayoutInflater
import android.view.View
import android.widget.FrameLayout
import android.widget.TextView
import androidx.core.view.isVisible
import com.example.apphear.BuildConfig
import com.example.apphear.R
import com.example.apphear.conversation.ConversationTimeline
import com.example.apphear.conversation.flow2.FlowPhase
import com.example.apphear.conversation.flow2.FlowState
import com.example.apphear.databinding.ActivityRecognitionBinding
import kotlinx.coroutines.Job
import kotlinx.coroutines.MainScope
import kotlinx.coroutines.async
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch

/**
 * Plays a scripted conversation through the Recognition screen's existing conversation flow
 * (guidedDemo flag + Settings switch). The script supplies every signed message and every reply;
 * the recognizer's words are ignored and its inference is paused while a scenario runs, so a
 * prediction can never choose or change what is shown. The camera's "hands up" signal only paces
 * the signer's turns, and NEXT (primary pill, volume-down, clicker) always works.
 */
class GuidedDemoController(
    private val context: Context,
    private val binding: ActivityRecognitionBinding,
    private val flow: Flow,
) {
    /** What the demo asks of the conversation flow. */
    interface Flow {
        val state: FlowState
        /** The reply editor (keyboard) is open. */
        val typing: Boolean
        /** Shows [sentence] as the message for [words], as if sentence assist had built it. */
        fun showMessage(words: String, sentence: String)
        /** Says the message on screen now. */
        fun sayNow()
        fun listen()
        /** Delivers [text] as the hearing person's reply (ends listening if needed). */
        fun deliverReply(text: String)
        /** Stops speaking/listening/avatar and starts a fresh, empty conversation. */
        fun reset()
        /** Stops speaking/listening/avatar; the conversation so far stays. */
        fun stop()
        /** Removes the message on screen (not yet said). */
        fun clearMessage()
        /** Redraws the sheet (cue, labels). */
        fun redraw()
        /** Switches recognition to fingerspelling (true) or back to words. */
        fun setSpelling(on: Boolean)
        /** The signer began their answer: the reply moves to history and CURRENT SIGN shows. */
        fun signerStarted()
    }

    private val settings = GuidedDemoSettings(context)
    private val handler = Handler(Looper.getMainLooper())
    private var run: DemoRun? = null
    private var cardOpen = false
    /** Signer turn: the recognizer currently shows a sign in progress. */
    private var recognizerSigning = false
    /** Signer turn: camera frames in a row with the signer's hands down (at rest or out of view). */
    private var restFrames = 0
    /** When the current rest began (ms), 0 while not resting. */
    private var restSinceMs = 0L
    /** Signer turn: frames with a hand or forearm raised (after the start-of-turn grace). */
    private var activeFrames = 0
    /** Signer turn: time with a hand or forearm raised (after the grace), and the last frame's time. */
    private var activeMs = 0L
    private var lastFrameMs = 0L
    /** Signer turn: the signs the recognizer caught, in order (its own labels). */
    private val caught = mutableListOf<String>()
    /** Spelled answer: the listed name or place the letters picked (shown exactly as listed). */
    private var knownPick: String? = null
    /** The answer sentence on screen (after the signer finished), before the spelled part is filled. */
    private var shownSentence: String? = null
    /** The signs of the answer on screen (after the signer finished). */
    private var shownGloss: String? = null
    /** An answer is being chosen by the AI helper. */
    private var choosing = false
    /** Practice recording: a rest / phone-handling capture is running ("rest", "handling"). */
    private var capture: String? = null
    /** The question last asked (for the AI helper's answer choice). */
    private var lastQuestion = ""
    /** Signer turn diagnostics: analysed frames, and how many had a raised hand / any hand / a raised forearm. */
    private val frameCounts = IntArray(4)
    /** Signer turn: how many scripted signs are on screen, and the recognizer's word count they follow. */
    private var revealed = 0
    /** Sign movements (StrokeDetector) during the signer's current answer. */
    private var strokes = 0
    /** MESSAGE sentence words on CURRENT SIGN during the signer's answer: one more per sign movement. */
    private var wordsShown = 0
    /** When the last word appeared (ms), 0 before the first. */
    private var lastWordMs = 0L
    /** The signer stopped with words left: they appear one by one, then MESSAGE. */
    private var finishing = false
    /** When a hand was last in view (ms). The body pose alone sees "raised forearms" with no hands shown. */
    private var lastHandMs = 0L
    /** When the current step began; the first moments are ignored (hands still on the phone). */
    private var turnStartMs = 0L
    private var baselineWords = -1
    /** Scripted reply text -> the avatar wording for it (SIGN IT). */
    private val avatarFor = mutableMapOf<String, String>()
    private val card = binding.demoCard
    private val scope = MainScope()

    /** Question-based demo: the topic whose questions may be asked in any order (null for a sequential scenario). */
    private var topic: DemoTopic? = null
    /**
     * turnInterpreter: a topic shown as a question guide only. Nothing is scripted: the real conversation runs
     * ([active] stays false), so answers come from what the signer signs or fingerspells.
     */
    private var liveTopic: DemoTopic? = null
    private var answered = 0
    /** Shown in the sheet while it matters: "not in this conversation", "matching...". */
    var notice: String? = null
        private set
    private var matching: Job? = null
    /** Signer turn of a spelled answer: the fingerspelling model's latest reading. */
    private var spelled = ""
    /** v2: the conversation so far ("H"/"D", line), sent to the AI helper so its answers stay consistent. */
    private val history = mutableListOf<Pair<String, String>>()
    /** v2: the AI helper is choosing values for the next signer line's placeholders. */
    private var filling: Job? = null

    /** A scenario is running (or just finished): real recognition output is ignored. */
    val active: Boolean get() = run != null

    init {
        binding.btnGuidedDemo.setOnClickListener {
            cardOpen = !cardOpen
            renderCard()
        }
    }

    // ---- what the conversation flow asks ----

    /** It is the signer's turn and their message is not on screen yet. (No cue is shown: it would give the answer away.) */
    private val signerWaiting: Boolean
        get() {
            val current = run ?: return false
            return current.step?.speaker == DemoSpeaker.SIGNER && !current.shown &&
                flow.state.phase in setOf(FlowPhase.READY, FlowPhase.REPLY)
        }

    /** STOP while listening means "they finished their scripted line" (sequential scripts only). */
    val stopEndsHearingTurn: Boolean
        get() = run?.step?.let { it.speaker == DemoSpeaker.HEARING && !it.open && !it.heard } == true

    /**
     * The word model is paused during a signed answer (guided demo v2): its words are never shown, and
     * without it the phone analyses about twice as many frames, so the stroke detector sees each sign.
     * A spelled answer keeps fingerspelling running.
     */
    val holdsWordModel: Boolean
        get() = run?.let { r ->
            r.step?.let { it.speaker == DemoSpeaker.SIGNER && !it.spell && !r.shown }
        } == true

    /** Practice recording: the signs to make for this answer, shown to the signer (labels the recording). */
    val recordingCue: String?
        get() {
            if (!DemoTraceRecorder.recording || !signerWaiting) return null
            val step = run?.step ?: return null
            return context.getString(R.string.guided_demo_record_cue, DemoGloss.signs(step.gloss ?: step.text).joinToString(" "))
        }

    /** The primary pill says the scripted message (one tap shows and says it) during the signer's turn. */
    val primaryShowsSayIt: Boolean get() = signerWaiting && flow.state.phase == FlowPhase.READY

    /** The scripted line for the current hearing step, replacing whatever speech recognition heard. */
    fun scriptedReply(): String? {
        val step = run?.step?.takeIf { it.speaker == DemoSpeaker.HEARING && !it.open && !it.heard } ?: return null
        val text = step.text
        step.avatar?.let { avatarFor[text] = it }
        return text
    }

    /** SIGN IT for a scripted reply uses its avatar wording when the script gives one. */
    fun avatarText(reply: String?): String? = reply?.let { avatarFor[it] ?: it }

    /**
     * The hearing person's turn ended with [heard] on screen. Sequential scenario: the scripted line is
     * done. Question-based topic: [heard] decides which answer the signer gives.
     */
    fun replyDelivered(heard: String = "") {
        val current = run ?: return
        val step = current.step ?: return
        if (step.speaker != DemoSpeaker.HEARING) return
        if (heard.isNotBlank()) history += "H" to heard
        if (step.open) answer(heard) else moveOn(current.advance())
    }

    /** Question-based: finds the asked question (on the phone first, the AI helper only when unsure). */
    private fun answer(heard: String) {
        val bank = topic ?: return
        lastQuestion = heard
        matching?.cancel()
        when (val match = DemoQuestionMatcher.match(heard, bank)) {
            is QuestionMatch.Confident -> useAnswer(match.question, "phone")
            is QuestionMatch.Unsure -> if (GeminiQuestionPicker.available && heard.isNotBlank()) {
                notice = context.getString(R.string.guided_demo_matching)
                renderAll()
                val asked = run
                val said = history.toList()
                matching = scope.launch {
                    // v2: an unlisted question gets a written answer; it starts now, while the signer reads
                    // the question, so it is usually ready when the match says "none".
                    val started = System.currentTimeMillis()
                    val written = if (GeminiQuestionPicker.writes) async { GeminiQuestionPicker.writeAnswer(heard, bank, said) } else null
                    val id = GeminiQuestionPicker.pick(heard, bank)
                    if (run !== asked) return@launch
                    val question = bank.questions.firstOrNull { it.id == id }
                    if (question != null) {
                        written?.cancel()
                        return@launch useAnswer(question, "ai")
                    }
                    if (written != null && (id == "none" || match.best == null)) {
                        val answer = written.await()
                        if (run !== asked) return@launch
                        ConversationTimeline.mark("demo_llm", "call" to "answer", "ms" to (System.currentTimeMillis() - started),
                            "result" to when (answer) { is WrittenAnswer.Answer -> "answer"; WrittenAnswer.Decline -> "decline"; null -> "none" })
                        when (answer) {
                            is WrittenAnswer.Answer -> return@launch useWritten(answer.answer)
                            WrittenAnswer.Decline -> return@launch notInConversation(R.string.guided_demo_declined)
                            null -> Unit
                        }
                    }
                    when {
                        id == "none" -> notInConversation()
                        match.best != null -> useAnswer(match.best, "phone_fallback") // helper unavailable
                        else -> notInConversation()
                    }
                }
            } else match.best?.let { useAnswer(it, "phone_unsure") } ?: notInConversation()
        }
    }

    private fun useAnswer(question: DemoQuestion, by: String) {
        val current = run ?: return
        notice = null
        answered++
        ConversationTimeline.mark("demo_question", "id" to question.id, "by" to by)
        val step = DemoStep(DemoSpeaker.SIGNER, question.answer, question.gloss, spell = question.spell,
            answers = if (question.spell) emptyList() else question.answers, question = lastQuestion, known = question.known)
        signerNext(current, step)
    }

    /** v2: an unlisted question, answered by the AI helper (already checked by [DemoAnswerValidator]). */
    private fun useWritten(answer: DemoAnswer) {
        val current = run ?: return
        notice = null
        answered++
        ConversationTimeline.mark("demo_question", "id" to "written", "by" to "ai")
        signerNext(current, DemoStep(DemoSpeaker.SIGNER, answer.text, answer.gloss, question = lastQuestion))
    }

    private fun signerNext(current: DemoRun, step: DemoStep) {
        run = current.copy(scenario = current.scenario.copy(steps = current.scenario.steps + step)).advance()
        resetPacing()
        enterSignerStep()
        renderAll()
    }

    private fun notInConversation(message: Int = R.string.guided_demo_not_in_conversation) {
        val current = run ?: return
        notice = context.getString(message)
        ConversationTimeline.mark("demo_question", "id" to "none")
        renderAll()
        handler.postDelayed({
            if (run === current && flow.state.phase in setOf(FlowPhase.REPLY, FlowPhase.NOT_HEARD) && !flow.typing) {
                notice = null
                flow.listen()
            }
        }, NOT_IN_CONVERSATION_MS)
    }

    /** Question-based: after an answer, the next question may be any of them again. */
    private fun withNextQuestion(current: DemoRun): DemoRun =
        current.copy(scenario = current.scenario.copy(steps = current.scenario.steps + OPEN_QUESTION))

    /** Primary pill pressed while [primaryShowsSayIt]: show the scripted message and say it at once. */
    fun sayScripted() {
        showSignerMessage("say_it")
        flow.sayNow()
    }

    fun onFlowChanged(old: FlowState, new: FlowState) {
        val current = run ?: return
        // Nothing heard during a hearing turn: listen again, so the demo never needs a tap.
        if (new.phase == FlowPhase.NOT_HEARD && old.phase != FlowPhase.NOT_HEARD &&
            current.step?.speaker == DemoSpeaker.HEARING) {
            handler.postDelayed({
                if (run === current && flow.state.phase == FlowPhase.NOT_HEARD && !flow.typing) flow.listen()
            }, 600)
        }
        // The signer's scripted message was said: their step is done.
        if (old.phase == FlowPhase.SAYING && new.phase == FlowPhase.LISTENING &&
            current.step?.speaker == DemoSpeaker.SIGNER && current.shown) {
            val next = (if (topic != null) withNextQuestion(current) else current).advance()
            run = next
            resetPacing()
            enterSignerStep()
            // Listening only belongs to a hearing step; otherwise stop it again.
            if (next.step?.speaker != DemoSpeaker.HEARING) handler.post { flow.stop(); renderAll() }
            if (next.finished) cardOpen = true
            renderAll()
        }
    }

    /**
     * The recognizer's sentence changed. Its words are never shown: each newly recognized sign only
     * reveals the next scripted sign (timing), so the screen follows the signer sign by sign.
     * Returns true when the demo drew the live area.
     */
    fun recognizerUpdate(words: String, signing: Boolean): Boolean {
        val current = run ?: return false
        val step = current.step
        val count = if (words.isBlank()) 0 else words.trim().split(Regex("\\s+")).size
        val signerTurn = step?.speaker == DemoSpeaker.SIGNER &&
            flow.state.phase in setOf(FlowPhase.READY, FlowPhase.REPLY)
        if (!signerTurn) {
            baselineWords = count
            // While the answer is being said, CURRENT SIGN keeps its words.
            val said = shownWords()
            if (said != null) binding.glossText.text = said
            else binding.glossText.setText(R.string.gloss_placeholder)
            binding.altText.visibility = View.GONE
            return true
        }
        val tokens = if (words.isBlank()) emptyList() else words.trim().split(Regex("\\s+"))
        // Words finished during the first moments of the turn belong to whatever came before it.
        if (baselineWords < 0 || count < baselineWords || inGrace()) baselineWords = count
        if (count > baselineWords) {
            caught += tokens.drop(baselineWords)
            revealed = caught.size
            baselineWords = count
            ConversationTimeline.mark("demo_sign_seen", "revealed" to revealed)
            while (wordsShown < revealed && nextWord("recognizer")) Unit
        }
        // "...signing..." means the signer has not finished; it never ends the turn on its own.
        recognizerSigning = signing && !inGrace()
        if (recognizerSigning || revealed > 0) startSignerTurn()
        checkFinished()
        renderCurrentSign(signing)
        return true
    }

    /**
     * CURRENT SIGN during the signer's answer: the MESSAGE sentence word for word (never the recognizer's
     * labels), one word per sign movement the camera sees (StrokeDetector), so the words keep pace with the
     * hands. Words the word model's vocabulary lacks are part of the sentence, so they appear the same way.
     */
    private fun renderCurrentSign(signing: Boolean = false) {
        val current = run ?: return
        val step = current.step?.takeIf { it.speaker == DemoSpeaker.SIGNER } ?: return
        if (flow.state.phase !in setOf(FlowPhase.READY, FlowPhase.REPLY)) return
        binding.altText.visibility = View.GONE
        if (step.spell && !current.shown) return // the spelling line shows the letters being read
        val sentence = sentenceWords(shownSentence ?: step.text)
        val visible = if (current.shown) sentence.size else wordsShown.coerceAtMost(sentence.size)
        binding.glossText.text = when {
            visible > 0 -> sentence.take(visible).joinToString(" ")
            signing || recognizerSigning || activeFrames > 0 -> context.getString(R.string.signing)
            else -> context.getString(R.string.gloss_placeholder)
        }
    }

    /** The next MESSAGE word on CURRENT SIGN; false when the whole sentence is already there. */
    private fun nextWord(by: String): Boolean {
        val current = run ?: return false
        val step = current.step?.takeIf { it.speaker == DemoSpeaker.SIGNER } ?: return false
        if (current.shown || step.spell) return false
        if (wordsShown >= sentenceWords(shownSentence ?: step.text).size) return false
        wordsShown++
        lastWordMs = System.currentTimeMillis()
        ConversationTimeline.mark("demo_word", "words" to wordsShown, "by" to by)
        renderCurrentSign()
        return true
    }

    /**
     * The signer stopped: the words still missing appear one by one (never all at once), then MESSAGE.
     * MESSAGE never comes before CURRENT SIGN holds the whole sentence.
     */
    private fun finishSigned() {
        if (finishing) return
        val step = run?.step ?: return
        if (!nextWord("finish")) return showSignerMessage("signed")
        finishing = true
        handler.postDelayed(object : Runnable {
            override fun run() {
                if (run?.step !== step || run?.shown == true) { finishing = false; return }
                if (nextWord("finish")) handler.postDelayed(this, TRAIL_WORD_MS)
                else showSignerMessage("signed")
            }
        }, TRAIL_WORD_MS)
    }

    private fun scriptedSigns(step: DemoStep): List<String> = DemoGloss.signs(step.gloss ?: step.text)

    /** The answer's signs; a spelled part ("FS") shows the letters the fingerspelling model read. */
    private fun answerSigns(gloss: String): List<String> = DemoGloss.signs(gloss).map { sign ->
        if (sign == "FS" && (knownPick ?: spelled).isNotBlank()) (knownPick ?: spelled).filter { it.isLetterOrDigit() }.uppercase().toCharArray().joinToString("-")
        else sign
    }

    /** The sentence as CURRENT SIGN words: "I am taking IT." -> I AM TAKING IT; a spelled part is the name read. */
    private fun sentenceWords(text: String): List<String> {
        val reading = knownPick ?: DemoQuestionMatcher.spelledWords(spelled)
        return text.replace(DemoGloss.SPELLED, reading).split(Regex("\\s+"))
            .map { word -> word.trim { !it.isLetterOrDigit() }.uppercase() }.filter { it.isNotEmpty() }
    }

    /** After the signer finished: the whole MESSAGE sentence as CURRENT SIGN words, else null. */
    fun shownWords(): String? {
        val current = run ?: return null
        if (current.step?.speaker != DemoSpeaker.SIGNER || !current.shown) return null
        return shownSentence?.let { sentenceWords(it).joinToString(" ") }
    }

    /**
     * Fingerspelling reading changed. Used only during a spelled answer; its letters become the name or
     * place in the answer when the signer finishes.
     */
    fun spellingUpdate(reading: String) {
        val current = run ?: return
        val step = current.step ?: return
        if (step.speaker != DemoSpeaker.SIGNER || !step.spell || current.shown || inGrace()) return
        if (flow.state.phase !in setOf(FlowPhase.READY, FlowPhase.REPLY)) return
        val clean = reading.trim()
        if (clean.isEmpty() || clean == spelled) return
        spelled = clean
        ConversationTimeline.mark("demo_letters", "count" to clean.length)
        startSignerTurn()
        checkFinished()
    }

    /**
     * Each analysed camera frame: whether the signer's hands are up ([up]) and whether any hand is in view
     * ([seen]). The turn ends from what the camera sees, not a stopwatch: once real signing was noticed, the
     * sentence completes when the recognizer no longer shows a sign in progress and the hands have been at
     * rest for a few frames in a row. Signs: hands below the raised-hand line. Fingerspelling happens low
     * (chest height), so a spelled answer rests only when no hand is in view.
     */
    fun handsObserved(up: Boolean, seen: Boolean, armRaised: Boolean = false, stroke: Boolean = false) {
        val current = run ?: return
        if (current.shown || current.step?.speaker != DemoSpeaker.SIGNER) return
        val now = System.currentTimeMillis()
        if ((up || seen) && !inGrace()) lastHandMs = now
        // Signing needs hands the camera sees: body-pose movement alone never reveals a word.
        val handsShown = lastHandMs > 0 && now - lastHandMs <= HAND_RECENT_MS
        if (stroke && handsShown && !inGrace() && flow.state.phase in setOf(FlowPhase.READY, FlowPhase.REPLY)) {
            strokes++
            ConversationTimeline.mark("demo_stroke", "strokes" to strokes)
            startSignerTurn()
            if (!finishing) nextWord("stroke")
        }
        // Hands up: it is the signer's turn now, so CURRENT SIGN ("...signing...", letters) is on screen.
        if ((up || armRaised) && handsShown && !inGrace()) startSignerTurn()
        // Still signing while any hand is detected or a forearm is raised (body pose: wrist above elbow).
        // Hand detection drops out during fast signs; the body pose does not, so a dropout is not a rest.
        // A raised forearm counts only while a hand was seen recently: once the hands have left the view,
        // a bent arm (chin on hand, crossed arms) no longer holds back MESSAGE.
        val resting = !up && !seen && !(armRaised && handsShown)
        // The first moments of the turn (putting the phone down) never count as rest.
        restFrames = if (resting && !inGrace()) restFrames + 1 else 0
        restSinceMs = when {
            restFrames == 0 -> 0L
            restSinceMs == 0L -> System.currentTimeMillis()
            else -> restSinceMs
        }
        frameCounts[0]++
        if (up) frameCounts[1]++
        if (seen) frameCounts[2]++
        if (armRaised) frameCounts[3]++
        val wasActive = activeFrames > 0
        if ((up || armRaised) && handsShown && !inGrace()) {
            activeFrames++
            if (lastFrameMs > 0) activeMs += (now - lastFrameMs).coerceIn(0L, MAX_FRAME_GAP_MS)
            // Continuous signing: the camera misses some movements at the phone's frame rate, so while the
            // hands keep signing, a word that is overdue appears anyway (the words never stall behind the hands).
            val overdue = if (wordsShown == 0) activeMs >= FIRST_WORD_ACTIVE_MS else now - lastWordMs >= WORD_GAP_MS
            if (overdue && !finishing) nextWord("signing")
        }
        lastFrameMs = now
        if (!wasActive && activeFrames > 0) renderCurrentSign() // "...signing..."
        checkFinished()
    }

    /**
     * Of the speech recognizer's alternatives (most likely first), the one that best matches a question
     * in the running topic; the first when none matches better or no topic runs.
     */
    fun bestHeard(alternatives: List<String>): String {
        val bank = topic ?: return alternatives.first()
        fun score(text: String): Double {
            val asked = DemoQuestionMatcher.words(text)
            return bank.questions.maxOf { q -> q.phrasings.maxOf { DemoQuestionMatcher.score(asked, it) } }
        }
        val first = alternatives.first()
        val best = alternatives.maxByOrNull(::score) ?: first
        return if (score(best) > score(first)) best else first
    }

    private fun checkFinished() {
        val current = run ?: return
        val step = current.step ?: return
        if (settings.presenterOnly || current.shown || step.speaker != DemoSpeaker.SIGNER) return
        if (flow.state.phase !in setOf(FlowPhase.READY, FlowPhase.REPLY)) return
        if (recognizerSigning || finishing) return
        // A spelled answer: letters were read, then the hand left the view.
        val rested = restFrames >= MIN_REST_FRAMES && System.currentTimeMillis() - restSinceMs >= REST_MS
        if (spelled.isNotEmpty() && rested) return showSignerMessage("spelled")
        // A signed answer ends when the signer stops (no hand in view, arms down), however many signs the
        // recognizer caught: fast signing at the phone's frame rate catches only some.
        // Real signing must have happened first: putting the phone down raises an arm briefly (one movement).
        val signed = revealed > 0 || (strokes >= MIN_STROKES && activeMs >= MIN_ACTIVE_MS) || activeMs >= SUSTAINED_ACTIVE_MS
        if (signed && rested) finishSigned()
    }

    /** The first real sign of the answer: show the signer's turn (CURRENT SIGN) instead of the question. */
    private fun startSignerTurn() {
        if (flow.state.phase != FlowPhase.REPLY) return
        ConversationTimeline.mark("demo_signer_turn", "spell" to (run?.step?.spell == true))
        flow.signerStarted()
    }

    /** NEXT: whatever completes the current step. */
    fun next() {
        val current = run ?: return
        val step = current.step ?: return
        when (step.speaker) {
            DemoSpeaker.SIGNER -> when {
                !current.shown -> showSignerMessage("next")
                flow.state.phase == FlowPhase.READY -> flow.sayNow()
            }
            DemoSpeaker.HEARING -> if (!step.open && flow.state.phase != FlowPhase.SAYING) {
                scriptedReply()?.let(flow::deliverReply)
            }
        }
    }

    /** AGAIN: repeat the current step. */
    fun again() {
        val current = run ?: return
        if (current.finished) return
        flow.stop()
        if (current.step?.speaker == DemoSpeaker.SIGNER && current.shown) flow.clearMessage()
        run = current.again()
        resetPacing()
        notice = null
        if (current.step?.speaker == DemoSpeaker.HEARING) flow.listen()
        renderAll()
    }

    /** Volume-down / Page Down / right = NEXT; volume-up / Page Up / left = AGAIN. Only while a scenario runs. */
    fun onKey(event: KeyEvent): Boolean {
        val current = run ?: return false
        if (current.finished || flow.typing) return false // never take keys from the keyboard
        val action: (() -> Unit)? = when (event.keyCode) {
            KeyEvent.KEYCODE_VOLUME_DOWN, KeyEvent.KEYCODE_PAGE_DOWN, KeyEvent.KEYCODE_DPAD_RIGHT -> ::next
            KeyEvent.KEYCODE_VOLUME_UP, KeyEvent.KEYCODE_PAGE_UP, KeyEvent.KEYCODE_DPAD_LEFT -> ::again
            else -> null
        }
        if (action == null) return false
        if (event.action == KeyEvent.ACTION_UP) action()
        return true // consume the down event too, so the volume does not change
    }

    /** Screen became visible: the Settings switch may have changed. */
    fun onStart() {
        binding.btnGuidedDemo.isVisible = settings.enabled || active
        renderAll()
    }

    /** Practice recording: label the frames with the current turn (rest/handling captures override it). */
    private fun traceTurn() {
        if (!DemoTraceRecorder.recording || capture != null) return
        val current = run
        val step = current?.step
        val turn = when {
            current == null -> "idle"
            flow.state.phase == FlowPhase.SAYING -> "speak"
            step?.speaker == DemoSpeaker.SIGNER && !current.shown -> "sign"
            else -> "ask"
        }
        if (turn == "sign" && step != null) {
            val gloss = step.gloss ?: step.text
            DemoTraceRecorder.setTurn(turn, "question" to step.question, "answer" to step.text, "gloss" to gloss,
                "signs" to DemoGloss.signs(gloss).size, "spell" to step.spell, "pace" to DemoTraceRecorder.pace)
        } else DemoTraceRecorder.setTurn(turn)
    }

    /** Practice recording: label the next [CAPTURE_SECONDS] seconds as resting or handling the phone. */
    private fun captureLabel(label: String) {
        if (!DemoTraceRecorder.recording || capture != null) return
        capture = label
        DemoTraceRecorder.setTurn(label)
        var left = CAPTURE_SECONDS
        val tick = object : Runnable {
            override fun run() {
                if (capture != label) return
                if (left <= 0 || !DemoTraceRecorder.recording) {
                    capture = null
                    notice = null
                    renderAll()
                    return
                }
                notice = context.getString(if (label == "rest") R.string.guided_demo_record_rest_running
                    else R.string.guided_demo_record_handling_running, left)
                cardOpen = true
                renderCard()
                flow.redraw()
                left--
                handler.postDelayed(this, 1_000)
            }
        }
        tick.run()
    }

    private fun startRecording() {
        val input = android.widget.EditText(context).apply {
            setSingleLine()
            hint = context.getString(R.string.guided_demo_record_signer_hint)
        }
        val pad = (20 * context.resources.displayMetrics.density).toInt()
        androidx.appcompat.app.AlertDialog.Builder(context)
            .setTitle(R.string.guided_demo_record_title)
            .setMessage(R.string.guided_demo_record_body)
            .setView(android.widget.FrameLayout(context).apply { setPadding(pad, 0, pad, 0); addView(input) })
            .setPositiveButton(R.string.guided_demo_record_start) { _, _ ->
                DemoTraceRecorder.start(java.io.File(context.filesDir, DemoTraceRecorder.DIRECTORY),
                    input.text.toString(), android.os.Build.MODEL)
                renderAll()
            }
            .setNegativeButton(android.R.string.cancel, null).show()
    }

    private fun deleteRecordings() {
        val dir = java.io.File(context.filesDir, DemoTraceRecorder.DIRECTORY)
        androidx.appcompat.app.AlertDialog.Builder(context)
            .setTitle(R.string.guided_demo_record_delete_title)
            .setMessage(context.getString(R.string.guided_demo_record_delete_body, DemoTraceRecorder.files(dir).size))
            .setPositiveButton(R.string.guided_demo_record_delete_confirm) { _, _ ->
                DemoTraceRecorder.deleteAll(dir)
                renderCard()
            }
            .setNegativeButton(android.R.string.cancel, null).show()
    }

    /** Practice recording controls on the demo card. */
    private fun addRecordingPills(list: android.widget.LinearLayout) {
        if (DemoTraceRecorder.recording) {
            list.addView(pill(context.getString(R.string.guided_demo_record_stop, DemoTraceRecorder.signer,
                DemoTraceRecorder.answers)) { DemoTraceRecorder.stop(); capture = null; notice = null; renderAll() })
            list.addView(pill(context.getString(if (DemoTraceRecorder.pace == "fast") R.string.guided_demo_record_pace_fast
                else R.string.guided_demo_record_pace_normal)) {
                DemoTraceRecorder.pace = if (DemoTraceRecorder.pace == "fast") "normal" else "fast"
                renderCard()
            })
            list.addView(pill(context.getString(R.string.guided_demo_record_rest, CAPTURE_SECONDS)) { captureLabel("rest") })
            list.addView(pill(context.getString(R.string.guided_demo_record_handling, CAPTURE_SECONDS)) { captureLabel("handling") })
        } else {
            list.addView(pill(context.getString(R.string.guided_demo_record_open)) { startRecording() })
            val saved = DemoTraceRecorder.files(java.io.File(context.filesDir, DemoTraceRecorder.DIRECTORY)).size
            if (saved > 0) list.addView(pill(context.getString(R.string.guided_demo_record_delete, saved)) { deleteRecordings() })
        }
    }

    fun onDestroy() {
        DemoTraceRecorder.stop()
        handler.removeCallbacksAndMessages(null)
        scope.cancel()
    }

    // ---- running a scenario ----

    private fun start(scenario: DemoScenario) {
        clearRun()
        liveTopic = null
        history.clear()
        avatarFor.clear()
        flow.reset()
        run = DemoRun(scenario)
        cardOpen = false
        resetPacing()
        enterSignerStep()
        if (scenario.steps.firstOrNull()?.speaker == DemoSpeaker.HEARING) flow.listen()
        renderAll()
    }

    /** Question-based topic: open-ended; each answer is followed by another open question. */
    private fun start(bank: DemoTopic) {
        if (BuildConfig.TURN_INTERPRETER_ENABLED) return startLive(bank)
        start(DemoScenario(bank.id, bank.title, "topic", listOf(OPEN_QUESTION)))
        topic = bank
    }

    /**
     * turnInterpreter: the questions shown for a live topic. Every question of the team's Q&A bank, grouped by
     * its sections, may be asked in any order (the topic's own questions are in the bank too); "(spell)" marks
     * answers the bank says are fingerspelled. A guide only: the conversation is live.
     */
    private fun liveGuide(topic: DemoTopic): String {
        val sections = runCatching { settings.questionBank() }.getOrNull()
        if (sections.isNullOrEmpty()) return topic.questions.joinToString("\n") { "\u2022 " + it.phrasings.first() }
        return sections.joinToString("\n\n") { section ->
            section.title.uppercase() + "\n" + section.questions.joinToString("\n") { q ->
                "\u2022 " + q.phrasings.first() + if (q.spell) context.getString(R.string.guided_demo_live_spelled) else ""
            }
        }
    }

    /** turnInterpreter: a fresh conversation with the topic's questions on the card; recognition answers. */
    private fun startLive(bank: DemoTopic) {
        clearRun()
        run = null
        history.clear()
        avatarFor.clear()
        flow.reset()
        liveTopic = bank
        cardOpen = true
        ConversationTimeline.mark("demo_live_topic", "id" to bank.id)
        renderAll()
    }

    /** Forgets the current run's matching, spelling mode and notices. */
    private fun clearRun() {
        matching?.cancel()
        filling?.cancel()
        if (run?.step?.spell == true) flow.setSpelling(false)
        topic = null
        answered = 0
        notice = null
    }

    private fun chooseAnother() {
        clearRun()
        liveTopic = null
        run = null
        flow.reset()
        renderAll()
    }

    private fun stopDemo() {
        clearRun()
        liveTopic = null
        run = null
        cardOpen = false
        flow.reset()
        binding.btnGuidedDemo.isVisible = settings.enabled
        renderAll()
    }

    private fun showSignerMessage(reason: String) {
        val current = run ?: return
        val step = current.step?.takeIf { it.speaker == DemoSpeaker.SIGNER && !current.shown } ?: return
        if (choosing) return
        if (step.answers.size > 1) return chooseAnswer(current, step, reason)
        if (step.spell && step.known.isNotEmpty()) return chooseSpelled(current, step, reason)
        if (step.spell && step.slot != null && spelled.isNotBlank() && GeminiQuestionPicker.writes) {
            return completeSpelled(current, step, step.slot, reason)
        }
        display(current, step, reason, step.text, step.gloss ?: step.text, "only")
    }

    /**
     * v2: a spelled placeholder ({name}, {program}...) with no listed values: the AI helper gives the word
     * the letters read most likely spell (it must keep every letter read, in order); else the letters.
     */
    private fun completeSpelled(current: DemoRun, step: DemoStep, slot: String, reason: String) {
        val bank = topicFor(current) ?: return display(current, step, reason, step.text, step.gloss ?: step.text, "letters")
        choosing = true
        notice = context.getString(R.string.guided_demo_completing)
        renderAll()
        val reading = spelled
        val started = System.currentTimeMillis()
        scope.launch {
            val values = GeminiQuestionPicker.fillValues(step.text.replace(DemoGloss.SPELLED, "{$slot}"), listOf(slot), bank,
                history.toList(), reading)
            choosing = false
            notice = null
            ConversationTimeline.mark("demo_llm", "call" to "spelled", "ms" to (System.currentTimeMillis() - started),
                "result" to if (values?.get(slot) != null) "valid" else if (values == null) "none" else "invalid")
            if (run !== current) return@launch
            knownPick = values?.get(slot)
            display(current, step, reason, step.text, step.gloss ?: step.text, if (knownPick != null) "ai" else "letters")
        }
    }

    /**
     * Which listed answer the signer gave: the one the caught signs single out (phone), else the AI helper
     * (online) from the question and the caught signs, else the default answer. Never a new answer.
     */
    private fun chooseAnswer(current: DemoRun, step: DemoStep, reason: String) {
        val local = DemoAnswerChooser.choose(step.answers, caught)
        if (local != null || caught.isEmpty() || !GeminiQuestionPicker.available) {
            val answer = step.answers[local ?: 0]
            return display(current, step, reason, answer.text, answer.gloss, if (local != null) "phone" else "default")
        }
        choosing = true
        notice = context.getString(R.string.guided_demo_completing)
        renderAll()
        val signs = caught.toList()
        scope.launch {
            val picked = GeminiQuestionPicker.pickAnswer(step.question, signs, step.answers)
            choosing = false
            notice = null
            if (run !== current) return@launch
            val answer = step.answers[picked ?: 0]
            display(current, step, reason, answer.text, answer.gloss, if (picked != null) "ai" else "default")
        }
    }

    /**
     * A spelled answer with expected names or places: the letters read pick the listed one (phone); several
     * fits go to the AI helper (it may only pick a listed one); no fit shows the letters themselves.
     */
    private fun chooseSpelled(current: DemoRun, step: DemoStep, reason: String) {
        val fits = DemoSpelledChooser.matches(step.known, spelled)
        val gloss = step.gloss ?: step.text
        fun show(index: Int?, by: String) {
            knownPick = index?.let { step.known[it] }
            display(current, step, reason, step.text, gloss, by)
        }
        if (fits.size == 1) return show(fits[0], "phone")
        if (fits.isEmpty() || !GeminiQuestionPicker.available) return show(fits.firstOrNull(), if (fits.isEmpty()) "letters" else "first")
        choosing = true
        notice = context.getString(R.string.guided_demo_completing)
        renderAll()
        val options = fits.map { DemoAnswer(step.known[it], "FS:" + step.known[it]) }
        val read = "fingerspelled letters read: " + spelled.uppercase().filter { it.isLetterOrDigit() }.toCharArray().joinToString("-")
        scope.launch {
            val picked = GeminiQuestionPicker.pickAnswer(step.question, listOf(read), options)
            choosing = false
            notice = null
            if (run !== current) return@launch
            show(fits[picked ?: 0], if (picked != null) "ai" else "first")
        }
    }

    private fun display(current: DemoRun, step: DemoStep, reason: String, text: String, gloss: String, by: String) {
        shownGloss = gloss
        shownSentence = text
        binding.glossText.text = sentenceWords(text).joinToString(" ")
        ConversationTimeline.mark("demo_answer", "by" to by, "caught" to caught.size, "options" to step.answers.size)
        DemoTraceRecorder.answerFinished("reason" to reason, "active_frames" to activeFrames, "rest_frames" to restFrames)
        ConversationTimeline.mark("demo_message", "reason" to reason, "signs_seen" to revealed, "strokes" to strokes,
            "signs_expected" to scriptedSigns(step).size, "spelled" to spelled.length, "rest" to restFrames,
            "frames" to frameCounts[0], "up" to frameCounts[1], "seen" to frameCounts[2], "arm" to frameCounts[3],
            "active_ms" to activeMs, "turn_ms" to (System.currentTimeMillis() - turnStartMs))
        run = current.showing()
        // A spelled answer's name or place is exactly what the fingerspelling model read.
        val reading = knownPick ?: DemoQuestionMatcher.spelledWords(spelled).ifEmpty { "\u2026" }
        val sentence = text.replace(DemoGloss.SPELLED, reading)
        history += "D" to sentence
        // The "words" key ties the sentence to the message; it is never shown in demo mode.
        flow.showMessage(gloss, sentence)
        renderAll()
    }

    private fun moveOn(next: DemoRun) {
        run = next
        resetPacing()
        enterSignerStep()
        if (next.finished) cardOpen = true
        // Two hearing lines in a row: keep listening for the second.
        if (next.step?.speaker == DemoSpeaker.HEARING) handler.postDelayed({ if (run === next) flow.listen() }, 400)
        renderAll()
    }

    /**
     * A signer step begins: fingerspelling for a name or place answer, words for every other answer
     * (so a mode left over from earlier never decides how the signer is read).
     */
    private fun enterSignerStep() {
        filling?.cancel()
        val current = run ?: return
        val raw = current.step?.takeIf { it.speaker == DemoSpeaker.SIGNER } ?: return
        // v2: placeholders take the topic's defaults at once (nothing waits on the network); a spelled one
        // becomes the fingerspelling reading.
        val bank = topicFor(current)
        val step = if (bank == null) raw else prepared(raw, bank.details)
        if (step != raw) run = current.withStep(step)
        flow.setSpelling(step.spell)
        if (bank != null) chooseValues(raw, bank)
    }

    /** The topic whose signer description and defaults fill placeholders: the topic run, or the scenario's. */
    private fun topicFor(current: DemoRun): DemoTopic? =
        topic ?: current.scenario.topic?.let { id -> settings.topics().firstOrNull { it.id == id } }

    private fun prepared(raw: DemoStep, values: Map<String, String>): DemoStep =
        DemoPlaceholders.prepare(raw, values).let { step ->
            step.copy(answers = step.answers.map { DemoAnswer(DemoPlaceholders.fill(it.text, values), DemoPlaceholders.fill(it.gloss, values)) })
        }

    /**
     * v2: the AI helper chooses the line's numbers and word signs to fit the conversation (a room or time
     * already mentioned). Started as the step begins, so it is usually back before the signer's first
     * sign; a late result is dropped, so a sentence never changes once its first word is on screen.
     */
    private fun chooseValues(raw: DemoStep, bank: DemoTopic) {
        val names = DemoPlaceholders.chosen(raw)
        if (names.isEmpty() || !GeminiQuestionPicker.writes) return
        val asked = run ?: return
        val started = System.currentTimeMillis()
        val text = DemoPlaceholders.prepare(raw.copy(gloss = null), emptyMap()).text
        filling = scope.launch {
            val values = GeminiQuestionPicker.fillValues(text, names, bank, history.toList())
            val now = run
            val usable = now != null && now.index == asked.index && now.scenario.id == asked.scenario.id &&
                !now.shown && wordsShown == 0 && !values.isNullOrEmpty()
            ConversationTimeline.mark("demo_llm", "call" to "values", "ms" to (System.currentTimeMillis() - started),
                "asked" to names.size, "valid" to (values?.size ?: 0), "used" to usable)
            if (!usable) return@launch
            run = now!!.withStep(prepared(raw, bank.details + values!!))
            renderAll()
        }
    }

    private fun inGrace() = System.currentTimeMillis() - turnStartMs < TURN_GRACE_MS

    private fun resetPacing() {
        turnStartMs = System.currentTimeMillis()
        recognizerSigning = false
        restFrames = 0
        restSinceMs = 0L
        activeFrames = 0
        activeMs = 0L
        lastFrameMs = 0L
        caught.clear()
        shownGloss = null
        shownSentence = null
        knownPick = null
        frameCounts.fill(0)
        revealed = 0
        strokes = 0
        wordsShown = 0
        lastHandMs = 0L
        lastWordMs = 0L
        finishing = false
        baselineWords = -1
        spelled = ""
    }

    // ---- drawing ----

    private fun renderAll() {
        traceTurn()
        renderChips()
        renderCard()
        flow.redraw()
    }

    /** The suggestion row stays hidden: showing the scripted answer early would give it away. */
    private fun renderChips() {
        if (active) binding.possibleRepliesGroup.visibility = View.GONE
    }

    private fun renderCard() {
        card.root.isVisible = cardOpen
        if (!cardOpen) return
        val current = run
        val bank = topic
        val list = card.demoScenarioList
        list.removeAllViews()
        val live = liveTopic
        when {
            current == null && live != null -> {
                card.demoOverline.setText(R.string.guided_demo_live_overline)
                card.demoTitle.text = live.title
                card.demoBody.setText(R.string.guided_demo_live_body)
                list.addView(pill(context.getString(R.string.guided_demo_live_listen)) { cardOpen = false; renderCard(); flow.listen() })
                list.addView(pill(context.getString(R.string.guided_demo_another)) { chooseAnother() })
                list.addView(pill(context.getString(R.string.guided_demo_stop)) { stopDemo() })
                list.addView(pill(context.getString(R.string.guided_demo_close)) { cardOpen = false; renderCard() })
                // The question guide goes under the buttons: it is long (every question of the team's bank).
                list.addView(TextView(context).apply {
                    text = liveGuide(live)
                    setTextColor(card.demoBody.currentTextColor)
                    setTextSize(android.util.TypedValue.COMPLEX_UNIT_PX, card.demoBody.textSize)
                    typeface = card.demoBody.typeface
                    setPadding(0, (12 * context.resources.displayMetrics.density).toInt(), 0, 0)
                })
            }
            current == null -> {
                card.demoOverline.setText(R.string.guided_demo_pick_overline)
                card.demoTitle.setText(R.string.guided_demo_pick_title)
                card.demoBody.setText(R.string.guided_demo_pick_body)
                settings.topics().forEach { t -> list.addView(pill(t.title) { start(t) }) }
                settings.scenarios().forEach { scenario -> list.addView(pill(scenario.title) { start(scenario) }) }
                addRecordingPills(list)
                list.addView(pill(context.getString(R.string.guided_demo_close)) { cardOpen = false; renderCard() })
            }
            bank != null -> {
                card.demoOverline.text = context.getString(R.string.guided_demo_topic_overline, answered)
                card.demoTitle.text = bank.title
                card.demoBody.text = context.getString(R.string.guided_demo_topic_body,
                    bank.questions.joinToString("\n") { "\u2022 " + it.phrasings.first() })
                list.addView(pill(context.getString(R.string.guided_demo_restart)) { start(bank) })
                list.addView(pill(context.getString(R.string.guided_demo_another)) { chooseAnother() })
                list.addView(pill(context.getString(R.string.guided_demo_stop)) { stopDemo() })
                addRecordingPills(list)
                list.addView(pill(context.getString(R.string.guided_demo_close)) { cardOpen = false; renderCard() })
            }
            current.finished -> {
                card.demoOverline.setText(R.string.guided_demo_done_overline)
                card.demoTitle.text = current.scenario.title
                card.demoBody.setText(R.string.guided_demo_done_body)
                list.addView(pill(context.getString(R.string.guided_demo_restart)) { start(current.scenario) })
                list.addView(pill(context.getString(R.string.guided_demo_another)) { chooseAnother() })
                list.addView(pill(context.getString(R.string.guided_demo_stop)) { stopDemo() })
            }
            else -> {
                val (at, of) = current.progress
                card.demoOverline.text = context.getString(R.string.guided_demo_running_overline, at, of)
                card.demoTitle.text = current.scenario.title
                card.demoBody.setText(R.string.guided_demo_running_body)
                list.addView(pill(context.getString(R.string.guided_demo_next)) { next() })
                list.addView(pill(context.getString(R.string.guided_demo_again)) { again() })
                list.addView(pill(context.getString(R.string.guided_demo_restart)) { start(current.scenario) })
                list.addView(pill(context.getString(R.string.guided_demo_another)) { chooseAnother() })
                list.addView(pill(context.getString(R.string.guided_demo_stop)) { stopDemo() })
                list.addView(pill(context.getString(R.string.guided_demo_close)) { cardOpen = false; renderCard() })
            }
        }
        // Practice recording: a running rest / handling capture shows its countdown as the card heading.
        if (capture != null) notice?.let { card.demoOverline.text = it }
    }

    private fun pill(label: String, onTap: () -> Unit): View {
        val view = LayoutInflater.from(context).inflate(R.layout.item_guided_demo_pill, card.demoScenarioList, false) as FrameLayout
        view.findViewById<TextView>(R.id.demoPillLabel).text = label
        view.contentDescription = label
        view.setOnClickListener { onTap() }
        return view
    }


    private companion object {
        /**
         * Arms down and no hand in view for this long (and at least [MIN_REST_FRAMES] analysed frames in a
         * row) ends the signer's answer. Time, not frames: the frame rate doubles while the word model is paused.
         */
        const val REST_MS = 1_000L
        const val MIN_REST_FRAMES = 4
        /** Real signing before a rest can end the answer: this many sign movements with arms raised this long. */
        const val MIN_STROKES = 2
        const val MIN_ACTIVE_MS = 1_200L
        /** Raised arms this long count as signing even when no movement was detected. */
        const val SUSTAINED_ACTIVE_MS = 2_500L
        /** CURRENT SIGN pacing: first word after this much raised-arm time without a detected movement. */
        const val FIRST_WORD_ACTIVE_MS = 500L
        /** While the hands keep signing, the next word appears at the latest this long after the last one. */
        const val WORD_GAP_MS = 800L
        /** After the signer stops, the remaining words appear this far apart, then MESSAGE. */
        const val TRAIL_WORD_MS = 300L
        /** A hand seen within this long makes raised forearms and movements count as signing. */
        const val HAND_RECENT_MS = 800L
        /** A longer gap between analysed frames adds only this much active time. */
        const val MAX_FRAME_GAP_MS = 500L
        /** After a turn starts, hands and words are ignored this long (closing the keyboard, putting the phone down). */
        const val TURN_GRACE_MS = 1_500L
        /** Practice recording: length of a rest or phone-handling capture. */
        const val CAPTURE_SECONDS = 30
        /** How long "not in this conversation" shows before listening again. */
        const val NOT_IN_CONVERSATION_MS = 2_500L
        /** Question-based: the hearing person may ask any of the topic's questions. */
        val OPEN_QUESTION = DemoStep(DemoSpeaker.HEARING, "", open = true)
    }
}
