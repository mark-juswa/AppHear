package com.example.apphear.interpret

import com.google.gson.Gson
import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class SchoolWordListsTest {
    @Suppress("UNCHECKED_CAST")
    private fun json(asset: String) = Gson().fromJson(File("src/main/assets/$asset").readText(), Map::class.java) as Map<String, Any?>

    private val lists by lazy { SchoolWordLists.parse(json(SchoolWordLists.ASSET), json(SchoolWordLists.BANK_ASSET)) }

    @Suppress("UNCHECKED_CAST")
    private val bank by lazy { json(SchoolWordLists.BANK_ASSET)["sections"] as List<Map<String, Any?>> }

    @Test
    fun noQuestionMeansNoList() {
        assertNull(lists.forQuestion(null))
        assertNull(lists.forQuestion("  "))
    }

    @Test
    fun bankQuestionsGetTheirOwnSection() {
        var total = 0
        var own = 0
        for (s in bank) {
            @Suppress("UNCHECKED_CAST")
            for (q in s["questions"] as List<Map<String, Any?>>) {
                total++
                if (lists.forQuestion(q["text"] as String)?.sectionId == s["id"]) own++
            }
        }
        assertTrue("own section $own / $total", own >= total * 0.85)
    }

    @Test
    fun paraphrasesFindTheSection() {
        assertEquals("s10", lists.forQuestion("Can I borrow this book?")?.sectionId)
        assertEquals("s01", lists.forQuestion("Good morning!")?.sectionId)
    }

    @Test
    fun unrelatedQuestionGetsNoList() {
        assertNull(lists.forQuestion("Did the typhoon damage the bridge last year?"))
    }

    @Test
    fun everySectionListHoldsTheCore() {
        @Suppress("UNCHECKED_CAST")
        val asset = json(SchoolWordLists.ASSET)
        @Suppress("UNCHECKED_CAST")
        val core = asset["core"] as List<String>
        @Suppress("UNCHECKED_CAST")
        for (s in asset["sections"] as List<Map<String, Any?>>) {
            assertTrue(s["id"].toString(), (s["glosses"] as List<String>).containsAll(core))
        }
        assertTrue(core.containsAll(listOf("YES", "NO", "PLEASE", "SORRY", "HELLO")))
    }
}
