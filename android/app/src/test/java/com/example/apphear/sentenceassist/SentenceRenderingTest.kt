package com.example.apphear.sentenceassist

import com.example.apphear.contextassist.RecognitionEvidence
import com.example.apphear.contextassist.SignScore
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SentenceRenderingTest {
    @Test fun conversationContextIsLabelledAndBoundedOnlyWhenThePromptAsksForIt() {
        val base = SentenceAssistAssets.template()
        val labelled = SentencePrompt(base.copy(conversationLines = 2), SentenceAssistAssets.lexicon(),
            SentenceAssistAssets.policy(), SentenceAssistAssets.substitutionPolicy())
        val conversation = listOf(ConversationLine(false, "Hi!"), ConversationLine(true, "Hello."),
            ConversationLine(false, " Where are you going? "))
        val input = labelled.input(RenderRequest(SignedTurn(listOf("HOME")), "Where are you going?", conversation))
        assertTrue(input.contains("You: Hello.\nThem: Where are you going?"))
        assertTrue(!input.contains("Them: Hi!"))
        // No exchanges yet: the latest hearing message, labelled.
        assertTrue(labelled.input(RenderRequest(SignedTurn(listOf("HOME")), "Hi")).contains("Them: Hi"))
        // Older prompts are unchanged.
        val plain = SentencePrompt(base.copy(conversationLines = 0), SentenceAssistAssets.lexicon(),
            SentenceAssistAssets.policy(), SentenceAssistAssets.substitutionPolicy())
            .input(RenderRequest(SignedTurn(listOf("HOME")), "Hi", conversation))
        assertTrue(!plain.contains("Them:"))
    }

    /** Literal mode (no swaps): no alternatives are offered and any swap the AI reports is rejected. */
    @Test fun noSwapPolicyOffersNoAlternativesAndRejectsSwaps() {
        val noSwaps = SentenceAssistAssets.substitutionPolicy().copy(maximumChangedEvents = 0)
        val close = RecognitionEvidence(1, 1_000L, "HOME", listOf(SignScore("HOME", 0.40f), SignScore("SCHOOL", 0.38f)))
        assertTrue(SubstitutionBounds.eligibleAlternatives(close, SentenceAssistAssets.substitutionPolicy()).isNotEmpty())
        assertTrue(SubstitutionBounds.eligibleAlternatives(close, noSwaps).isEmpty())
        val input = SentencePrompt(SentenceAssistAssets.template(), SentenceAssistAssets.lexicon(), SentenceAssistAssets.policy(), noSwaps)
            .input(RenderRequest(SignedTurn(listOf("GO", "HOME"), listOf(
                RecognitionEvidence(0, 0L, "GO", listOf(SignScore("GO", 0.9f))), close))))
        assertTrue(input.contains(SentenceAssistAssets.template().substitutionRuleWithoutAlternatives))
        assertFalse(input.contains("alternatives:"))
        val strict = GroundingValidator(SentenceAssistAssets.lexicon(), SentenceAssistAssets.policy(), noSwaps)
        val swapped = strict.validate(SignedTurn(listOf("GO", "HOME"), listOf(
            RecognitionEvidence(0, 0L, "GO", listOf(SignScore("GO", 0.9f))), close)),
            Rendering("Go to school.", listOf(Substitution(1, "SCHOOL"))))
        assertTrue(swapped is GroundingResult.Rejected)
    }

    private val template = SentenceAssistAssets.template()
    private val prompt = SentenceAssistAssets.prompt()
    private val lexicon = SentenceAssistAssets.lexicon()
    private val validator = SentenceAssistAssets.validator()
    private val plain = PlainGlossRenderer(lexicon)

    private fun event(id: Int, vararg scores: Pair<String, Float>) =
        RecognitionEvidence(id, id * 1_000L, scores.first().first, scores.map { SignScore(it.first, it.second) })

    @Test
    fun promptAssetDeclaresTheResponseContract() {
        val json = SentenceAssistAssets.promptJson()
        assertEquals(PromptTemplate.SCHEMA_VERSION, json["schemaVersion"].asInt)
        val required = json["responseSchema"].asJsonObject["required"].asJsonArray.map { it.asString }
        assertEquals(listOf("sentence", "substitutions"), required)
        assertTrue(template.model.isNotBlank())
    }

    @Test
    fun promptWithoutEvidenceListsSignsAndForbidsSubstitution() {
        val input = prompt.input(RenderRequest(SignedTurn(listOf("HELLO", "HOW1"))))
        assertTrue(input.contains("1. HELLO = \"hello\"\n2. HOW1 = \"how\""))
        assertTrue(input.contains(template.noHearingContext))
        assertTrue(input.contains(template.substitutionRuleWithoutAlternatives))
        assertFalse(input.contains("{{"))
    }

    @Test
    fun promptCarriesHearingContextVerbatim() {
        val input = prompt.input(RenderRequest(SignedTurn(listOf("GOOD")), "  How are you?  "))
        assertTrue(input.contains(if (template.conversationLines > 0) "\nThem: How are you?\n" else "\nHow are you?\n"))
    }

    @Test
    fun promptOffersOnlyAlternativesTheValidatorWouldAccept() {
        val turn = SignedTurn(listOf("HOT", "HELLO"), listOf(
            event(1, "HOT" to 0.50f, "GOOD" to 0.45f, "SICK" to 0.02f),
            event(2, "HELLO" to 0.95f, "BYE" to 0.90f)))
        val input = prompt.input(RenderRequest(turn))
        assertTrue(input.contains("1. HOT = \"hot\" (alternatives: GOOD = \"good\")"))
        assertTrue("Confident sign offers no alternatives", input.contains("2. HELLO = \"hello\"\n"))
        assertFalse(input.contains("SICK"))
        assertTrue(input.contains(template.substitutionRuleWithAlternatives.replace("{{MAX_CHANGES}}", "1")))
    }

    @Test
    fun allConfidentEvidenceUsesTheNoSubstitutionRule() {
        val turn = SignedTurn(listOf("HELLO"), listOf(event(1, "HELLO" to 0.95f, "BYE" to 0.02f)))
        assertTrue(prompt.input(RenderRequest(turn)).contains(template.substitutionRuleWithoutAlternatives))
    }

    @Test
    fun plainFallbackIsGroundedForEveryGloss() {
        for (gloss in lexicon.glosses) {
            val turn = SignedTurn(listOf(gloss))
            val result = validator.validate(turn, plain.plain(turn))
            assertTrue("$gloss -> ${plain.plain(turn).sentence}: $result", result is GroundingResult.Accepted)
        }
    }

    @Test
    fun plainFallbackKeepsSigningOrderAndMarksQuestions() {
        val turn = SignedTurn(listOf("HELLO", "GOOD", "MORNING", "YOU", "HOW1"))
        assertEquals("Hello good morning you how?", plain.plain(turn).sentence)
        assertTrue(validator.validate(turn, plain.plain(turn)) is GroundingResult.Accepted)
        assertEquals("Do not know.", plain.plain(SignedTurn(listOf("DONTKNOW"))).sentence)
        assertEquals("", plain.plain(SignedTurn(emptyList())).sentence)
    }

    @Test
    fun mapperConvertsOneBasedSignNumbersAndRejectsMalformedReplies() {
        val raw = RenderingMapper.RawSubstitution(1, "GOOD")
        assertEquals(Rendering("I'm good.", listOf(Substitution(0, "GOOD"))),
            RenderingMapper.map(" I'm good. ", listOf(raw)))
        assertEquals(Rendering("Hi.", emptyList()), RenderingMapper.map("Hi.", emptyList()))
        assertNull(RenderingMapper.map(null, emptyList()))
        assertNull(RenderingMapper.map("  ", emptyList()))
        assertNull(RenderingMapper.map("Hi.", null))
        assertNull(RenderingMapper.map("Hi.", listOf(RenderingMapper.RawSubstitution(0, "GOOD"))))
        assertNull(RenderingMapper.map("Hi.", listOf(RenderingMapper.RawSubstitution(null, "GOOD"))))
        assertNull(RenderingMapper.map("Hi.", listOf(RenderingMapper.RawSubstitution(1, " "))))
    }
}
