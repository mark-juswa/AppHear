package com.example.apphear.ui.settings

import java.io.File
import javax.xml.parsers.DocumentBuilderFactory
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.w3c.dom.Element

/** settingsV2: the grouped panel keeps every view SettingsContent wires and drops the dead rows. */
class SettingsV2LayoutTest {
    private val res = File("src/main/res")
    private val layout = File(res, "layout/profile_settings_v2.xml")

    private fun ids(): List<String> = Regex("""android:id="@\+id/(\w+)"""").findAll(layout.readText())
        .map { it.groupValues[1] }.toList()

    @Test
    fun everyWiredViewIsPresentOnce() {
        val ids = ids()
        val wired = listOf(
            "settings_panel", "aslSignerRow", "aslSignerValue", "recognitionModeRow", "recognitionModeValue",
            "remoteSettingsGroup", "remoteConnectRow", "remoteConnectValue", "remoteOfflineRow", "remoteOfflineValue",
            "remoteNameRow", "remoteNameValue", "tvVoiceValue", "tvVoiceBody", "tvSpeechInputValue",
            "tvSpeechInputBody", "tvAboutValue", "tvAboutBody", "recognitionEngineRow", "recognitionEngineValue",
            "guidedDemoSettingsGroup", "guidedDemoRow", "guidedDemoValue",
        )
        for (id in wired) assertEquals("view $id", 1, ids.count { it == id })
        assertEquals("no duplicate IDs", ids.size, ids.toSet().size)
    }

    @Test
    fun deadAndDuplicateRowsAreGone() {
        val ids = ids().toSet()
        // Character choice does nothing (AslSingleAvatarPolicy); account sync repeats the profile card;
        // privacy is folded into About. SettingsContent must tolerate their absence.
        for (id in listOf("aslCharacterRow", "aslCharacterValue", "tvAccountType", "tvAccountBody",
                "tvPrivacyValue", "tvPrivacyBody")) {
            assertFalse("$id should not be in settings v2", id in ids)
        }
    }

    @Test
    fun groupsAreDirectChildrenOfThePanelWithACaptionFirst() {
        val document = DocumentBuilderFactory.newInstance().apply { isNamespaceAware = false }
            .newDocumentBuilder().parse(layout)
        val panel = document.getElementsByTagName("LinearLayout").let { list ->
            (0 until list.length).map { list.item(it) as Element }.single { it.getAttribute("android:id") == "@+id/settings_panel" }
        }
        val groups = (0 until panel.childNodes.length).map { panel.childNodes.item(it) }.filterIsInstance<Element>()
        assertEquals(6, groups.size)
        for (group in groups) {
            assertEquals("settings_group", group.getAttribute("android:tag"))
            val children = (0 until group.childNodes.length).map { group.childNodes.item(it) }.filterIsInstance<Element>()
            assertEquals("TextView", children.first().tagName)
            assertTrue("group has rows", children.size > 1)
        }
    }

    @Test
    fun everyReferencedStringExists() {
        val defined = res.resolve("values").listFiles()!!.filter { it.extension == "xml" }
            .flatMap { file -> Regex("""<string name="(\w+)"""").findAll(file.readText()).map { it.groupValues[1] } }
            .toSet()
        val used = Regex("""@string/(\w+)""").findAll(layout.readText()).map { it.groupValues[1] }.toSet()
        assertTrue(used.isNotEmpty())
        for (name in used) assertTrue("string $name", name in defined)
    }
}
