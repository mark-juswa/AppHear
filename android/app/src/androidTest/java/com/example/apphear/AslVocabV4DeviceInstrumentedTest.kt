package com.example.apphear

import android.content.Intent
import android.graphics.Bitmap
import android.os.SystemClock
import android.view.View
import android.webkit.WebView
import android.widget.EditText
import android.widget.TextView
import androidx.navigation.fragment.NavHostFragment
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.example.apphear.data.settings.AslSignerSettings
import com.example.apphear.domain.texttoasl.AslSigner
import com.example.apphear.ui.texttoasl.AndroidAssetAslCatalogLoader
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Vocabulary v4 on the phone (bug 2026-11-29: the catalog rejected all of v4 over the pose alias "stand"). For each
 * signer: the catalog keeps the v4 signs, and Text-to-ASL plays MEETING, STAND and a yes/no-question copy. Records the
 * animation names the WebView was asked to play (`vocab_v4_device.json`) and screenshots (`vocab_v4_*.png`) in the
 * app's external files folder. The chosen signer is restored afterwards; nothing else is changed.
 */
@RunWith(AndroidJUnit4::class)
class AslVocabV4DeviceInstrumentedTest {
    private val i get() = InstrumentationRegistry.getInstrumentation()
    private val context get() = i.targetContext
    private val cases = linkedMapOf(
        "MEETING" to listOf("SIGN_MEETING_V4"),
        "STAND" to listOf("SIGN_STAND_V4"),
        "stand up" to listOf("SIGN_STAND_V4"),
        "Are you hungry?" to listOf("SIGN_HUNGRY_Q_V4"),   // yes/no question: the last sign is the _q copy
    )

    private fun shot(name: String) {
        i.waitForIdleSync()
        val bitmap = i.uiAutomation.takeScreenshot() ?: return
        val folder = context.getExternalFilesDir(null) ?: return
        File(folder, "vocab_v4_$name.png").outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 90, it) }
    }

    @Test fun catalogKeepsV4AndBothSignersPlayV4Signs() {
        assumeTrue(BuildConfig.AVATAR_VOCAB_V4_ENABLED && BuildConfig.AVATAR_SIGNERS_ENABLED)
        val settings = AslSignerSettings(context)
        val before = settings.current()
        val evidence = JSONArray()
        try {
            for (signer in listOf(AslSigner.ORIGINAL, AslSigner.ROCKETBOX_M)) {
                settings.select(signer)
                assertEquals(signer, settings.current())
                val catalog = AndroidAssetAslCatalogLoader(context, false).load()
                for ((form, id) in listOf("stand" to "stand", "standing" to "stand", "meeting" to "meeting", "idle" to "idle")) {
                    assertEquals("$signer '$form'", id, catalog.findByAlias(form)?.id)
                }
                assertNotNull(catalog.getAssets().singleOrNull { it.id == "hungry_q" })
                play(signer, evidence)
            }
        } finally {
            settings.select(before)
            File(context.getExternalFilesDir(null), "vocab_v4_device.json").writeText(evidence.toString(2))
        }
    }

    private fun play(signer: AslSigner, evidence: JSONArray) {
        val monitor = i.addMonitor(MainActivity::class.java.name, null, false)
        i.runOnMainSync {
            context.startActivity(Intent(context, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK))
        }
        val activity = i.waitForMonitorWithTimeout(monitor, 20_000) as? MainActivity
            ?: throw AssertionError("MainActivity did not open")
        i.removeMonitor(monitor)
        try {
            i.runOnMainSync {
                (activity.supportFragmentManager.findFragmentById(R.id.app_shell_nav_host) as NavHostFragment)
                    .navController.navigate(R.id.textToAslFragment)
            }
            fun status(): String {
                var value = ""
                i.runOnMainSync { value = activity.findViewById<TextView>(R.id.current_progress_text).text.toString() }
                return value
            }
            fun await(label: String, predicate: (String) -> Boolean) {
                val deadline = SystemClock.uptimeMillis() + 120_000
                while (SystemClock.uptimeMillis() < deadline) {
                    if (predicate(status())) return
                    SystemClock.sleep(50)
                }
                throw AssertionError("$signer $label: ${status()}")
            }
            await("viewer ready") { it == "Ready" }
            var viewer: WebView? = null
            i.runOnMainSync { viewer = activity.findViewById(R.id.avatarWebView) }
            fun js(script: String): String {
                val latch = CountDownLatch(1)
                var out = ""
                i.runOnMainSync { viewer!!.evaluateJavascript(script) { out = it; latch.countDown() } }
                assertTrue(latch.await(20, TimeUnit.SECONDS))
                return out
            }
            // Record every playSign request (its animation name) without changing what plays.
            val deadline = SystemClock.uptimeMillis() + 180_000
            while (js("typeof window.playSign === 'function'") != "true") {
                assertTrue("$signer playSign never defined", SystemClock.uptimeMillis() < deadline)
                SystemClock.sleep(200)
            }
            js("(()=>{if(!window.__v4wrapped){const f=window.playSign;window.__played=[];" +
                "window.playSign=function(u,o){window.__played.push(o&&o.animationName?o.animationName:u);return f.apply(this,arguments)};" +
                "window.__v4wrapped=true}return true})()")
            for ((text, expected) in cases) {
                js("window.__played=[];true")
                i.runOnMainSync {
                    val textMode = activity.findViewById<View>(R.id.mode_text_button)
                    val shortcut = activity.findViewById<View>(R.id.mode_text_shortcut)
                    if (textMode.isShown) textMode.performClick() else if (shortcut.isShown) shortcut.performClick()
                    val input = activity.findViewById<EditText>(R.id.input_text)
                    assertTrue("text input visible", input.isShown)
                    input.setText(text)
                    assertTrue(activity.findViewById<View>(R.id.sign_it_button).performClick())
                }
                SystemClock.sleep(900)
                shot("${signer.preferenceValue}_${text.filter(Char::isLetter).lowercase()}")
                await("$text completes") { it.contains("Complete") }
                val played = JSONArray(js("JSON.stringify(window.__played)").let { JSONArray("[$it]").getString(0) })
                val names = (0 until played.length()).map(played::getString)
                evidence.put(JSONObject().put("signer", signer.preferenceValue).put("input", text)
                    .put("status", status()).put("played", JSONArray(names)))
                assertFalse("$signer '$text' fingerspelled: ${status()}", status().contains("fingerspelling", ignoreCase = true))
                assertTrue("$signer '$text' played $names, expected $expected", names.containsAll(expected))
            }
        } finally {
            i.runOnMainSync { activity.finish() }
            i.waitForIdleSync()
        }
    }
}
