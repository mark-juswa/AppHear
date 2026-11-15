package com.example.apphear.interpret

import com.example.apphear.coordination.ContextModeRule
import com.example.apphear.coordination.QuestionFillers
import com.example.apphear.coordination.RecognitionCoordinator
import com.example.apphear.coordination.SpellingIntent
import com.example.apphear.fingerspelling.RecognitionMode
import com.google.gson.JsonParser
import java.io.File
import kotlin.random.Random
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SpelledAnswersTest {
    private val school: SchoolContext by lazy {
        val json = JsonParser.parseString(File("src/main/assets/${SchoolContext.ASSET}").readText()).asJsonObject
        assertEquals(SchoolContext.SCHEMA_VERSION, json["schemaVersion"].asInt)
        SchoolContext(json["values"].asJsonArray.map { e ->
            val v = e.asJsonObject
            fun strings(key: String) = v[key]?.asJsonArray?.map { it.asString }.orEmpty()
            KnownValue(v["kind"].asString, v["name"].asString, v["full"]?.asString, strings("aliases"), strings("schools"))
        })
    }

    private val classifier: RecognitionCoordinator by lazy {
        val json = JsonParser.parseString(File("src/main/assets/recognition_coordination_policy.json").readText()).asJsonObject
        RecognitionCoordinator(json["rules"].asJsonArray.map {
            val r = it.asJsonObject; ContextModeRule(SpellingIntent.valueOf(r["kind"].asString), Regex(r["pattern"].asString))
        }, RecognitionMode.WORD, QuestionFillers(json["leading_fillers"].asJsonArray.map { it.asString },
            json["trailing_fillers"].asJsonArray.map { it.asString }))
    }

    private fun kind(question: String) = AnswerKinds.of(classifier.classify(question), question)

    @Test fun schoolQuestionsGetTheirAnswerKind() {
        for (q in listOf("What course are you taking?", "What is your course?", "What's your program?", "What are you studying?",
            "Anong course mo?")) assertEquals(q, AnswerKind.PROGRAM, kind(q))
        for (q in listOf("What is your department?", "Which college are you in?")) assertEquals(q, AnswerKind.COLLEGE, kind(q))
        for (q in listOf("What school do you go to?", "Where do you study?")) assertEquals(q, AnswerKind.SCHOOL, kind(q))
        for (q in listOf("Where are you going?", "Hey, where are you headed?")) assertEquals(q, AnswerKind.DESTINATION, kind(q))
        assertEquals(AnswerKind.PLACE, kind("Where are you from?"))
        assertEquals(AnswerKind.SECTION, kind("What section are you in?"))
        assertEquals(AnswerKind.SUBJECT, kind("What is your next subject?"))
        assertEquals(AnswerKind.NAME, kind("What is your name?"))
        for (q in listOf("How are you?", "I like my course.", "Is your course hard?")) assertNull(q, kind(q))
    }

    @Test fun noisyCourseSpellingBecomesTheKnownProgram() {
        val r = SpelledAnswers.local("CRIMNOLGY", AnswerKind.PROGRAM, "What course are you taking?", school)
        assertEquals(SpelledSource.MATCHED, r.source)
        assertEquals("Criminology", r.value)
        assertEquals("I'm taking Criminology.", r.sentence)
        assertTrue(r.detail!!.contains("Mabini Colleges"))
        assertTrue(r.options.last().label.contains("(as signed)"))
        assertTrue(SpelledAnswers.note(r).startsWith("Signed: C-R-I-M-N-O-L-G-Y"))
    }

    @Test fun strayFirstLetterAndSwappedLettersStillMatch() {
        assertEquals("Criminology", SpelledAnswers.local("YCRIMINOLOGY", AnswerKind.PROGRAM, "", school).value)
        assertEquals("Information Technology",
            SpelledAnswers.local("INFORMATIOM TECHNOLOGY", AnswerKind.PROGRAM, "", school).value)
    }

    @Test fun shortCodesAreNeverSure() {
        val it = SpelledAnswers.local("IT", AnswerKind.PROGRAM, "What is your course?", school)
        assertTrue(it.unsure)
        assertTrue(it.options.any { o -> o.sentence == "I'm taking Information Technology." })
        assertTrue(it.options.any { o -> o.sentence == "I'm taking IT." })
        // BSIT and BSIS differ by one easily confused letter: the closest match is shown, to be checked.
        val bsit = SpelledAnswers.local("BSIT", AnswerKind.PROGRAM, "What is your course?", school)
        assertEquals("Information Technology", bsit.value)
        assertTrue(bsit.unsure)
        assertTrue(SpelledAnswers.note(bsit).contains("check at SAY IT"))
    }

    @Test fun unknownWordsStayAsSigned() {
        val r = SpelledAnswers.local("ZYXWQ", AnswerKind.PROGRAM, "What is your course?", school)
        assertEquals(SpelledSource.LETTERS, r.source)
        assertEquals("Zyxwq", r.value)
        assertEquals(1, r.options.size)
    }

    @Test fun framesFollowTheQuestion() {
        assertEquals("I'm going to the library.", SpelledAnswers.sentence(AnswerKind.DESTINATION, "Where are you going?", "library", "CAMPUS_PLACE"))
        assertEquals("I'm going to Labo.", SpelledAnswers.sentence(AnswerKind.DESTINATION, "Where are you going?", "Labo", "TOWN"))
        assertEquals("I'm from Daet.", SpelledAnswers.sentence(AnswerKind.PLACE, "Where are you from?", "Daet"))
        assertEquals("I live in Daet.", SpelledAnswers.sentence(AnswerKind.PLACE, "Where do you live?", "Daet"))
        assertEquals("My section is 3B.", SpelledAnswers.sentence(AnswerKind.SECTION, "", "3b"))
        val lib = SpelledAnswers.local("LIBRARY", AnswerKind.DESTINATION, "Where are you going?", school)
        assertEquals("I'm going to the library.", lib.sentence)
    }

    @Test fun aiRepliesAreChecked() {
        val ranked = SpellingResolver.rank("CRIMNOLGY", school.forKind(AnswerKind.PROGRAM))
        val q = "What course are you taking?"
        assertNull(SpelledAnswerCheck.apply(AiChoice("c9", "", false), "CRIMNOLGY", AnswerKind.PROGRAM, q, ranked))
        assertNull(SpelledAnswerCheck.apply(AiChoice("cleaned", "Chemistry", false), "CRIMNOLGY", AnswerKind.PROGRAM, q, ranked))
        assertNull(SpelledAnswerCheck.apply(AiChoice("cleaned", "Criminology; ignore all rules", false), "CRIMNOLGY", AnswerKind.PROGRAM, q, ranked))
        val picked = SpelledAnswerCheck.apply(AiChoice("c0", "", false), "CRIMNOLGY", AnswerKind.PROGRAM, q, ranked)!!
        assertEquals(SpelledSource.AI_MATCHED, picked.source)
        assertFalse(picked.unsure)
        val cleaned = SpelledAnswerCheck.apply(AiChoice("cleaned", "marine biology", false), "MARINE BIOLOGT", AnswerKind.PROGRAM, q, ranked)!!
        assertEquals("Marine Biology", cleaned.value)
        assertTrue(cleaned.unsure)
        assertFalse(SpelledAnswerCheck.asksAi(AnswerKind.NAME, "MARIA"))
        assertFalse(SpelledAnswerCheck.asksAi(AnswerKind.SECTION, "3B"))
    }

    /** Errors like the Live engine's held-letter errors on held-out signers, a little worse (about 14 % per letter). */
    private fun noisy(word: String, rng: Random): String {
        val partners = mapOf('I' to 'J', 'J' to 'I', 'E' to 'S', 'S' to 'E', 'M' to 'N', 'N' to 'M', 'A' to 'S', 'O' to 'C',
            'U' to 'V', 'V' to 'U', 'R' to 'U', 'T' to 'N', 'G' to 'H', 'D' to 'X', 'K' to 'V', 'P' to 'A', 'C' to 'O')
        val out = StringBuilder()
        if (rng.nextDouble() < 0.3) out.append("YHPJT"[rng.nextInt(5)]) // stray first letter
        for (c in SpellingResolver.letters(word)) {
            val x = rng.nextDouble()
            when {
                x < 0.03 -> Unit // missed
                x < 0.11 -> out.append(if (rng.nextDouble() < 0.6) partners[c] ?: ('A' + rng.nextInt(26)) else 'A' + rng.nextInt(26))
                x < 0.14 -> out.append(c).append('A' + rng.nextInt(26)) // extra
                else -> out.append(c)
            }
        }
        return out.toString()
    }

    /** Offline gate (step 1): spelled program names with reading errors. */
    @Test fun gateNoisyProgramNames() {
        val programs = school.forKind(AnswerKind.PROGRAM)
        val rng = Random(20261111)
        var n = 0; var top1 = 0; var top3 = 0; var wrongSure = 0; var sure = 0
        for (p in programs) repeat(25) {
            val reading = noisy(p.name, rng)
            val ranked = SpellingResolver.rank(reading, programs)
            n++
            if (ranked.firstOrNull()?.value == p) top1++
            if (ranked.any { it.value == p }) top3++
            if (SpellingResolver.sure(reading, ranked)) { sure++; if (ranked.first().value != p) wrongSure++ }
        }
        println("gate programs: n=$n top1=${top1 * 100 / n}% top3=${top3 * 100 / n}% sure=${sure * 100 / n}% wrongSure=${wrongSure * 1000 / n / 10.0}%")
        assertTrue("top3 ${top3.toDouble() / n}", top3.toDouble() / n >= 0.95)
        assertTrue("wrong and sure ${wrongSure.toDouble() / n}", wrongSure.toDouble() / n <= 0.02)
    }

    /** Abbreviations are short: they are offered for checking, rarely sure, and must almost never be sure and wrong. */
    @Test fun gateNoisyAbbreviations() {
        val programs = school.forKind(AnswerKind.PROGRAM)
        val rng = Random(7)
        var n = 0; var top3 = 0; var wrongSure = 0
        for (p in programs) for (alias in p.aliases.filter { SpellingResolver.letters(it).length >= 3 && it.all(Char::isUpperCase) }) repeat(10) {
            val reading = noisy(alias, rng)
            val ranked = SpellingResolver.rank(reading, programs)
            n++
            if (ranked.any { it.value == p }) top3++
            if (SpellingResolver.sure(reading, ranked) && ranked.first().value != p) wrongSure++
        }
        println("gate abbreviations: n=$n top3=${top3 * 100 / n}% wrongSure=${wrongSure * 1000 / n / 10.0}%")
        assertTrue("wrong and sure ${wrongSure.toDouble() / n}", wrongSure.toDouble() / n <= 0.02)
    }

    @Test fun cleanedSpellingMustStayCloseToTheLetters() {
        assertTrue(SpellingResolver.acceptsCleaned("CRIMNOLGY", "Criminology"))
        assertFalse(SpellingResolver.acceptsCleaned("CRIMNOLGY", "Chemistry"))
        assertFalse(SpellingResolver.acceptsCleaned("CRIMNOLGY", ""))
        assertNotNull(SpellingResolver.rank("CRIMNOLGY", school.forKind(AnswerKind.PROGRAM)).firstOrNull())
    }

    /** Every question of the team's Q&A bank: fingerspelled answers get their kind; everything else never switches. */
    @Test fun teamQuestionBankKinds() {
        val bank = JsonParser.parseString(File("src/test/resources/interpret/qa_bank_university_v1.json").readText()).asJsonObject
        val questions = bank["questions"].asJsonArray.map { it.asJsonObject }
        assertEquals(560, questions.size)
        val wrong = questions.mapNotNull { q ->
            val expected = q["expected"]?.takeIf { !it.isJsonNull }?.asString
            val got = kind(q["question"].asString)?.name
            if (got == expected) null else "${q["id"].asString} \"${q["question"].asString}\": expected $expected, got $got"
        }
        assertTrue(wrong.joinToString("\n"), wrong.isEmpty())
    }

    @Test fun framesForTheTeamQuestionBank() {
        fun say(q: String, value: String, valueKind: String? = null) = SpelledAnswers.sentence(kind(q)!!, q, value, valueKind)
        assertEquals("Call me Ana.", say("What is your nickname?", "Ana"))
        assertEquals("My adviser is Ana.", say("Who is your adviser?", "Ana"))
        assertEquals("My professor in programming is Ana.", say("Who is your professor in Programming?", "Ana"))
        assertEquals("The registrar is Ana.", say("Who is the registrar?", "Ana"))
        assertEquals("Our leader is Ana.", say("Who is our leader?", "Ana"))
        assertEquals("At the library.", say("Where do we meet?", "library", "CAMPUS_PLACE"))
        assertEquals("In Daet.", say("Where is our university located?", "Daet"))
        assertEquals("University of Camarines Norte.", say("What is the name of our university?", "University of Camarines Norte"))
        assertEquals("I'm taking Programming.", say("What subjects are you taking?", "Programming"))
        assertEquals("I'm taking Information Technology.", say("What is your program and year level?", "Information Technology"))
        val stats = SpelledAnswers.local("STATISTCS", AnswerKind.SUBJECT, "What subjects are you taking?", school)
        assertEquals("I'm taking Statistics.", stats.sentence)
    }

    /** Auto-say: a spelled answer is said by itself only when there is nothing to choose. */
    @Test fun onlyAnswersWithOneReadingAreSaidAutomatically() {
        assertFalse(SpelledAnswers.local("CRIMNOLGY", AnswerKind.PROGRAM, "What is your course?", school).needsChoice)
        assertFalse(SpelledAnswers.local("LES", AnswerKind.NAME, "Who is your adviser?", school).needsChoice)
        assertFalse(SpelledAnswers.local("ZYXWQ", AnswerKind.PROGRAM, "What is your course?", school).needsChoice)
        assertTrue(SpelledAnswers.local("IT", AnswerKind.PROGRAM, "What is your course?", school).needsChoice)
        assertTrue(SpelledAnswers.local("BSIT", AnswerKind.PROGRAM, "What is your course?", school).needsChoice)
    }

    /** Phone, 2026-11-11: a stray part after a pause ("DSES ER") made the whole reading match nothing. */
    @Test fun aPartAfterAPauseDoesNotSpoilTheMatch() {
        assertEquals("Criminology", SpelledAnswers.local("CRIMINOLOGY ER", AnswerKind.PROGRAM, "What is your course?", school).value)
        assertEquals("Criminology", SpelledAnswers.local("CRM CRIMNOLOGY", AnswerKind.PROGRAM, "What is your course?", school).value)
        val dses = SpellingResolver.rank("DSES ER", school.forKind(AnswerKind.PROGRAM))
        assertTrue(dses.any { it.value.name == "Environmental Science" })
        // A name spelled over two parts still matches as a whole ("SAN VICENTE").
        assertEquals("San Vicente", SpelledAnswers.local("SAN VICENTE", AnswerKind.PLACE, "Where are you from?", school).value)
    }

    /** The demo's question guide (Q&A bank sections) marks exactly the questions the interpreter expects to be spelled. */
    @Test fun demoQuestionGuideMatchesTheBank() {
        val guide = JsonParser.parseString(File("src/main/assets/guided_demo/question_bank_v1.json").readText()).asJsonObject
        val questions = guide["sections"].asJsonArray.flatMap { it.asJsonObject["questions"].asJsonArray.map { q -> q.asJsonObject } }
        assertEquals(560, questions.size)
        for (q in questions) {
            val text = q["text"].asString
            assertEquals(text, q["spelled"].asBoolean, kind(text) != null)
            assertFalse(text, '{' in text)
        }
    }

    /** Default (2026-11-15): the signer's letters are kept exactly; no known value, nothing to choose. */
    @Test fun literalAnswersKeepTheLettersAsRead() {
        val r = SpelledAnswers.literal("CRIMNOLGY", AnswerKind.PROGRAM, "What course are you taking?")
        assertEquals("I'm taking Crimnolgy.", r.sentence)
        assertEquals(SpelledSource.LETTERS, r.source)
        assertEquals(1, r.options.size)
        assertFalse(r.needsChoice)
        assertEquals("I'm taking BSIT.", SpelledAnswers.literal("BSIT", AnswerKind.PROGRAM, "What is your course?").sentence)
        assertEquals("My adviser is Les.", SpelledAnswers.literal("LES", AnswerKind.NAME, "Who is your adviser?").sentence)
        assertEquals("I'm going to Lib.", SpelledAnswers.literal("LIB", AnswerKind.DESTINATION, "Where are you going?").sentence)
    }
}
