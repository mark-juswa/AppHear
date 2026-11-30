package com.example.apphear

import android.graphics.Bitmap
import android.view.View
import android.view.ViewGroup
import android.widget.ScrollView
import android.widget.TextView
import androidx.core.view.isVisible
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.example.apphear.data.profile.AccountServices
import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * settingsV2 / profileAccounts on a phone: opens the Profile tab in the real app, checks the grouped settings and the
 * guest / signed-in card, and saves screenshots to the app's external files folder (`settings_v2_*.png`).
 * Reads only: no setting is changed, nothing is typed or submitted.
 */
@RunWith(AndroidJUnit4::class)
class SettingsV2DeviceInstrumentedTest {
    private val instrumentation get() = InstrumentationRegistry.getInstrumentation()
    private val context get() = instrumentation.targetContext

    private fun shot(name: String) {
        instrumentation.waitForIdleSync()
        Thread.sleep(700)
        val bitmap = instrumentation.uiAutomation.takeScreenshot() ?: return
        val folder = context.getExternalFilesDir(null) ?: return
        File(folder, "settings_v2_$name.png").outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }

    /**
     * Text-to-ASL smoke in the same build: the catalog loads, both signers verify. Reads only. (Vocabulary v4 is not
     * asserted: on the 2026-11-29 baseline it is rejected on device, alias 'stand' - see docs/settings-auth-2026-11-29.md.)
     */
    @Test fun signersAndCatalogStillLoad() {
        val catalog = com.example.apphear.ui.texttoasl.AndroidAssetAslCatalogLoader(context, false).load()
        assertTrue("catalog size ${catalog.getAssets().size}", catalog.getAssets().size > 200)
        for (word in listOf("hello", "thank you", "what")) {
            assertNotNull("sign for '$word'", catalog.findByAlias(word))
        }
        for (letter in 'a'..'z') assertNotNull("letter $letter", catalog.findLetter(letter))
        val signers = com.example.apphear.data.settings.AslSignerSettings(context).available
        assertTrue(com.example.apphear.domain.texttoasl.AslSigner.ROCKETBOX_M in signers)
        for (signer in signers.filter { it != com.example.apphear.domain.texttoasl.AslSigner.ORIGINAL }) {
            val manifest = org.json.JSONObject(context.assets.open(signer.manifestPath).bufferedReader().readText())
            assertEquals(manifest.getString("sha256"),
                com.example.apphear.ui.texttoasl.AslAssetDigests.of(context, signer.glbPath).sha256)
        }
    }

    @Test fun profileTabShowsGroupedSettingsAndAccountCard() {
        assumeTrue(BuildConfig.SETTINGS_V2_ENABLED)
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            scenario.onActivity { it.findViewById<View>(R.id.navProfile).performClick() }
            instrumentation.waitForIdleSync()
            Thread.sleep(1500) // session restore / first render
            var signedIn = false
            scenario.onActivity { activity ->
                val panel = activity.findViewById<ViewGroup>(R.id.settings_panel)
                assertNotNull("settings panel", panel)
                // Removed rows are not in the page at all.
                assertNull(activity.findViewById(R.id.aslCharacterRow))
                assertNull(activity.findViewById(R.id.tvAccountType))
                assertNull(activity.findViewById(R.id.tvPrivacyValue))
                // Groups: shown only with a visible row; Voice + About always.
                val groups = (0 until panel.childCount).map { panel.getChildAt(it) }.filter { it.tag == "settings_group" }
                assertEquals(6, groups.size)
                assertTrue(activity.findViewById<View>(R.id.settingsGroupVoice).isVisible)
                assertTrue(activity.findViewById<View>(R.id.settingsGroupAbout).isVisible)
                for (group in groups.map { it as ViewGroup }) {
                    val anyRow = (1 until group.childCount).any { group.getChildAt(it).isVisible }
                    assertEquals("group ${group.id}", anyRow, group.isVisible)
                }
                // Baseline build: two signers, fingerspelling, two-device, debug engine are all in.
                assertTrue(activity.findViewById<View>(R.id.aslSignerRow).isVisible)
                assertTrue(activity.findViewById<View>(R.id.recognitionModeRow).isVisible)
                assertTrue(activity.findViewById<View>(R.id.remoteSettingsGroup).isVisible)
                assertTrue(activity.findViewById<View>(R.id.recognitionEngineRow).isVisible)
                assertTrue(activity.findViewById<TextView>(R.id.tvAboutValue).text.isNotBlank())

                signedIn = AccountServices.enabled && AccountServices.repository(activity).profile.value != null
                val fields = listOf(R.id.input_full_name, R.id.input_profile_username, R.id.input_profile_email)
                    .map { activity.findViewById<View>(it) }
                assertTrue("profile fields only when signed in", fields.all { it.isVisible == signedIn })
                assertEquals(signedIn, activity.findViewById<View>(R.id.profile_logout_button).isVisible)
            }
            shot(if (signedIn) "1_signed_in_top" else "1_guest_top")
            for (step in 1..4) {
                scenario.onActivity { activity ->
                    activity.findViewById<ScrollView>(R.id.profile_scroll).let { it.scrollTo(0, it.height * step * 3 / 4) }
                }
                shot("2_scroll_$step")
            }
            if (!signedIn && AccountServices.enabled) {
                // Guest: the card button opens the Login / Register panel (nothing typed).
                scenario.onActivity { activity ->
                    activity.findViewById<ScrollView>(R.id.profile_scroll).scrollTo(0, 0)
                    activity.findViewById<View>(R.id.profile_edit_button).performClick()
                }
                instrumentation.waitForIdleSync()
                scenario.onActivity { assertTrue(it.findViewById<View>(R.id.profile_auth).isVisible) }
                shot("3_login")
                scenario.onActivity { it.findViewById<View>(R.id.tabRegister).performClick() }
                shot("4_register")
                scenario.onActivity { it.findViewById<View>(R.id.profile_auth_guest).performClick() }
                instrumentation.waitForIdleSync()
                scenario.onActivity { assertFalse(it.findViewById<View>(R.id.profile_auth).isVisible) }
            }
        }
    }
}
