package com.example.apphear.demo

import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class DemoAnswersTest {
    private val defaults = mapOf("room" to "204", "day" to "Monday", "time" to "8:00 AM", "program" to "BSIT")

    @Test
    fun prepareTurnsTheSpelledPlaceholderIntoTheReadingAndFillsTheRest() {
        val step = DemoStep(DemoSpeaker.SIGNER, "Good afternoon, {professor}. Room {room}?", "GOOD AFTERNOON {professor} ROOM {room}")
        val ready = DemoPlaceholders.prepare(step, defaults)
        assertEquals("Good afternoon, {spelled}. Room 204?", ready.text)
        assertEquals("GOOD AFTERNOON FS ROOM 204", ready.gloss)
        assertTrue(ready.spell)
        assertEquals("professor", ready.slot)
        // The default never fills the spelled part, even when one exists.
        val program = DemoPlaceholders.prepare(DemoStep(DemoSpeaker.SIGNER, "{program}.", "{program}"), defaults)
        assertEquals("{spelled}.", program.text)
        assertEquals("program", program.slot)
    }

    @Test
    fun prepareLeavesPlainLinesAndOnlyKnownPlaceholdersAlone() {
        val plain = DemoStep(DemoSpeaker.SIGNER, "Thank you.", "THANK-YOU")
        assertEquals(plain, DemoPlaceholders.prepare(plain, defaults))
        assertEquals("It is on Monday at {unknown}.", DemoPlaceholders.fill("It is on {day} at {unknown}.", defaults))
        val schedule = DemoStep(DemoSpeaker.SIGNER, "It is on {day} at {time}.", "{day} TIME {time}")
        assertEquals(listOf("day", "time"), DemoPlaceholders.chosen(schedule))
        val ready = DemoPlaceholders.prepare(schedule, defaults)
        assertEquals("It is on Monday at 8:00 AM.", ready.text)
        assertEquals("MONDAY TIME 8:00 AM", ready.gloss)
        assertFalse(ready.spell)
    }

    @Test
    fun writtenAnswerMustSplitExactlyIntoSignUnits() {
        val units = listOf(WrittenUnit("I", "ME"), WrittenUnit("like", "LIKE"), WrittenUnit("adobo", "fs:adobo"))
        val answer = DemoAnswerValidator.answer("I like adobo.", units)
        assertNotNull(answer)
        assertEquals("I like adobo.", answer!!.text)
        assertEquals("ME LIKE FS:ADOBO", answer.gloss)
        // A unit's words that differ from the sentence, a missing word, or a placeholder: rejected.
        assertNull(DemoAnswerValidator.answer("I like adobo.", units.dropLast(1)))
        assertNull(DemoAnswerValidator.answer("I love adobo.", units))
        assertNull(DemoAnswerValidator.answer("I like {food}.", units))
        assertNull(DemoAnswerValidator.answer("I like adobo.", listOf(WrittenUnit("I like adobo", " "))))
        assertNull(DemoAnswerValidator.answer("", emptyList()))
        val long = (1..9).map { WrittenUnit("w$it", "S$it") }
        assertNull(DemoAnswerValidator.answer(long.joinToString(" ") { it.words }, long))
        // A two-word sign becomes one gloss token.
        assertEquals("THANK-YOU", DemoAnswerValidator.answer("Thank you", listOf(WrittenUnit("Thank you", "thank you")))!!.gloss)
    }

    @Test
    fun placeholderValuesAreCheckedByKind() {
        assertTrue(DemoAnswerValidator.value(PlaceholderKind.NUMBER, "204"))
        assertTrue(DemoAnswerValidator.value(PlaceholderKind.NUMBER, "8:00 AM"))
        assertTrue(DemoAnswerValidator.value(PlaceholderKind.NUMBER, "2022-01234"))
        assertTrue(DemoAnswerValidator.value(PlaceholderKind.NUMBER, "3rd year"))
        assertFalse(DemoAnswerValidator.value(PlaceholderKind.NUMBER, "two hundred"))
        assertTrue(DemoAnswerValidator.value(PlaceholderKind.WORD, "Programming 2"))
        assertFalse(DemoAnswerValidator.value(PlaceholderKind.WORD, "the library near the big gym"))
        assertFalse(DemoAnswerValidator.value(PlaceholderKind.WORD, "{day}"))
        // A spelled value must keep the letters read, in order, first letter first.
        assertTrue(DemoAnswerValidator.value(PlaceholderKind.SPELLED, "BSIT", "BST"))
        assertTrue(DemoAnswerValidator.value(PlaceholderKind.SPELLED, "Maria Santos", "MRIA"))
        assertFalse(DemoAnswerValidator.value(PlaceholderKind.SPELLED, "Maria", "MS"))
        assertFalse(DemoAnswerValidator.value(PlaceholderKind.SPELLED, "Ana", ""))
    }

    /** The shipped v2 files: every placeholder is known, and every chosen one has a default in its topic. */
    @Test
    fun shippedV2FilesAreValid() {
        val topics = JsonParser.parseString(File("src/main/assets/guided_demo/topics_v2.json").readText()).asJsonObject
        assertEquals(2, topics["schemaVersion"].asInt)
        val details = topics["topics"].asJsonArray.associate { t ->
            val topic = t.asJsonObject
            assertTrue(topic["persona"].asString.isNotBlank())
            topic["id"].asString to topic["details"].asJsonObject.keySet()
        }
        fun checkSigner(where: String, text: String, gloss: String, topic: String) {
            assertFalse("$where uses {spelled}; v2 names its placeholder", "{spelled}" in text)
            for (part in listOf(text, gloss)) {
                val slots = Regex("""\{([a-z_]+)}""").findAll(part).map { it.groupValues[1] }.toList()
                assertTrue("$where: unknown placeholder in \"$part\"", slots.all { it in DemoPlaceholders.KINDS })
            }
            assertEquals("$where: text and gloss hold different placeholders",
                DemoPlaceholders.names(text).toSet(), DemoPlaceholders.names(gloss).toSet())
            val step = DemoStep(DemoSpeaker.SIGNER, text, gloss)
            for (name in DemoPlaceholders.chosen(step)) assertTrue("$where: no default for {$name}", name in details.getValue(topic))
        }
        for (t in topics["topics"].asJsonArray) {
            val topic = t.asJsonObject
            for (q in topic["questions"].asJsonArray.map { it.asJsonObject }) {
                val answers = listOf(q) + (q["alternatives"]?.asJsonArray?.map { it.asJsonObject } ?: emptyList())
                for (a in answers) checkSigner("topic ${q["id"].asString}", a["answer"].asString, a["gloss"].asString, topic["id"].asString)
                assertTrue(q["phrasings"].asJsonArray.none { "{" in it.asString })
            }
        }
        val root = JsonParser.parseString(File("src/main/assets/guided_demo/scenarios_v2.json").readText()).asJsonObject
        assertEquals(2, root["schemaVersion"].asInt)
        val scenarios = root["scenarios"].asJsonArray.map { it.asJsonObject }
        assertEquals(scenarios.size, scenarios.map { it["id"].asString }.toSet().size)
        assertTrue(scenarios.count { it["category"].asString == "University" } == 6)
        for (scenario in scenarios) {
            val id = scenario["id"].asString
            val topic = scenario["topic"]?.asString
            for (step in scenario["steps"].asJsonArray.map { it.asJsonObject }) {
                val text = step["text"].asString
                if (step["who"].asString == "signer") {
                    val gloss = step["gloss"].asString
                    if (topic == null) {
                        // v1 scenarios keep their {spelled} answers and fill nothing else.
                        assertTrue("$id: placeholder without a topic", DemoPlaceholders.names("$text $gloss").isEmpty())
                    } else checkSigner(id, text, gloss, topic)
                } else {
                    // A hearing line with a value only the speaker knows shows what was actually said.
                    val heard = step["heard"]?.asBoolean == true
                    assertEquals("$id: \"$text\"", DemoPlaceholders.names(text).isNotEmpty(), heard)
                }
            }
            topic?.let { assertTrue("$id: unknown topic $it", it in details) }
        }
    }
}
