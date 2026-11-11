package com.example.apphear.demo

import android.content.Context
import com.example.apphear.BuildConfig
import org.json.JSONArray
import org.json.JSONObject

/** Guided demo choices from Settings, and the scenario library from assets. */
class GuidedDemoSettings(context: Context) {
    private val app = context.applicationContext
    private val preferences = app.getSharedPreferences("apphear_guided_demo", Context.MODE_PRIVATE)

    /** Shows the demo button on the Recognition screen. Off unless turned on in Settings. */
    var enabled: Boolean
        get() = available && preferences.getBoolean(KEY_ENABLED, false)
        set(value) { preferences.edit().putBoolean(KEY_ENABLED, value).apply() }

    /** Only NEXT / volume keys / clicker move the demo on; the camera does not pace it. */
    var presenterOnly: Boolean
        get() = preferences.getBoolean(KEY_PRESENTER, false)
        set(value) { preferences.edit().putBoolean(KEY_PRESENTER, value).apply() }

    fun scenarios(): List<DemoScenario> = load(app)
    fun topics(): List<DemoTopic> = loadTopics(app)
    /** turnInterpreter: the team's Q&A bank sections as question guides (questions only, never answers). */
    fun questionBank(): List<DemoTopic> = loadBank(app)

    companion object {
        val available: Boolean get() = BuildConfig.GUIDED_DEMO_ENABLED
        private const val KEY_ENABLED = "enabled"
        private const val KEY_PRESENTER = "presenter_only"
        /** guidedDemoLlm: the v2 files (university scenarios, placeholders, signer description). */
        private val v2: Boolean get() = BuildConfig.GUIDED_DEMO_LLM_ENABLED
        private val ASSET get() = if (v2) "guided_demo/scenarios_v2.json" else "guided_demo/scenarios_v1.json"
        @Volatile private var cached: List<DemoScenario>? = null
        @Volatile private var cachedTopics: List<DemoTopic>? = null
        private val TOPICS_ASSET get() = if (v2) "guided_demo/topics_v2.json" else "guided_demo/topics_v1.json"
        private fun schema(root: JSONObject) = root.getInt("schemaVersion").also {
            check(it == if (v2) 2 else 1) { "guided demo: unknown schema $it" }
        }
        private fun strings(list: JSONArray?) = (0 until (list?.length() ?: 0)).map { list!!.getString(it) }
        private fun details(o: JSONObject?) = o?.keys()?.asSequence()?.associateWith { o.getString(it) }.orEmpty()

        private const val BANK_ASSET = "guided_demo/question_bank_v1.json"
        @Volatile private var cachedBank: List<DemoTopic>? = null

        fun loadBank(context: Context): List<DemoTopic> = cachedBank ?: synchronized(this) {
            cachedBank ?: run {
                val root = JSONObject(context.assets.open(BANK_ASSET).bufferedReader().use { it.readText() })
                check(root.getInt("schemaVersion") == 1) { "question bank: unknown schema" }
                val sections = root.getJSONArray("sections")
                (0 until sections.length()).map { i ->
                    val section = sections.getJSONObject(i)
                    val questions = section.getJSONArray("questions")
                    DemoTopic(section.getString("id"), section.getString("title"), (0 until questions.length()).map { j ->
                        val q = questions.getJSONObject(j)
                        // No answer: the signer answers; spell marks an answer the bank says is fingerspelled.
                        DemoQuestion(q.getString("id"), listOf(q.getString("text")), "", "", q.optBoolean("spelled"))
                    })
                }
            }.also { cachedBank = it }
        }

        fun loadTopics(context: Context): List<DemoTopic> = cachedTopics ?: synchronized(this) {
            cachedTopics ?: parseTopics(context.assets.open(TOPICS_ASSET).bufferedReader().use { it.readText() })
                .also { cachedTopics = it }
        }

        private fun parseTopics(text: String): List<DemoTopic> {
            val root = JSONObject(text)
            schema(root)
            val list = root.getJSONArray("topics")
            return (0 until list.length()).map { i ->
                val topic = list.getJSONObject(i)
                val questions = topic.getJSONArray("questions")
                DemoTopic(topic.getString("id"), topic.getString("title"), (0 until questions.length()).map { j ->
                    val q = questions.getJSONObject(j)
                    val phrasings = q.getJSONArray("phrasings")
                    val alternatives = q.optJSONArray("alternatives")
                    DemoQuestion(q.getString("id"), (0 until phrasings.length()).map { phrasings.getString(it) },
                        q.getString("answer"), q.getString("gloss"), q.optBoolean("spell"),
                        (0 until (alternatives?.length() ?: 0)).map { k ->
                            alternatives!!.getJSONObject(k).let { DemoAnswer(it.getString("answer"), it.getString("gloss")) }
                        },
                        strings(q.optJSONArray("known")))
                }, topic.optString("persona"), details(topic.optJSONObject("details")))
            }
        }

        fun load(context: Context): List<DemoScenario> = cached ?: synchronized(this) {
            cached ?: parse(context.assets.open(ASSET).bufferedReader().use { it.readText() }).also { cached = it }
        }

        private fun parse(text: String): List<DemoScenario> {
            val root = JSONObject(text)
            schema(root)
            val list = root.getJSONArray("scenarios")
            return (0 until list.length()).map { i ->
                val scenario = list.getJSONObject(i)
                val steps = scenario.getJSONArray("steps")
                DemoScenario(
                    id = scenario.getString("id"), title = scenario.getString("title"),
                    category = scenario.optString("category"),
                    steps = (0 until steps.length()).map { j ->
                        val step = steps.getJSONObject(j)
                        DemoStep(
                            speaker = if (step.getString("who") == "signer") DemoSpeaker.SIGNER else DemoSpeaker.HEARING,
                            text = step.getString("text"),
                            gloss = step.optString("gloss").takeIf { it.isNotBlank() },
                            avatar = step.optString("avatar").takeIf { it.isNotBlank() },
                            spell = step.optBoolean("spell"),
                            heard = step.optBoolean("heard"),
                        )
                    },
                    topic = scenario.optString("topic").takeIf { it.isNotBlank() },
                )
            }
        }
    }
}
