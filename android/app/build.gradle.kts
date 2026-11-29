plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
}

android {
    val recognitionV3ParallelHands = providers.gradleProperty("recognitionV3ParallelHands")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    val recognitionV3Profile = providers.gradleProperty("recognitionV3Profile")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    val aslOriginalWords = providers.gradleProperty("aslOriginalWords")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    val profileAccounts = providers.gradleProperty("profileAccounts")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    // Settings page tidy-up (grouped rows, shorter names, dead rows removed). Default off = the page as before.
    val settingsV2 = providers.gradleProperty("settingsV2")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    val aslAssetPilot = providers.gradleProperty("aslAssetPilot")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val aslSharedCharacter = providers.gradleProperty("aslSharedCharacter")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    require(!aslSharedCharacter || aslAssetPilot) { "aslSharedCharacter requires aslAssetPilot=true" }
    val aslMoreWords = providers.gradleProperty("aslMoreWords")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    require(!aslMoreWords || aslSharedCharacter) { "aslMoreWords requires aslSharedCharacter=true" }
    val aslCharacterSelection = providers.gradleProperty("aslCharacterSelection")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    require(!aslCharacterSelection || aslMoreWords) { "aslCharacterSelection requires aslMoreWords=true" }
    val aslNewIdle = providers.gradleProperty("aslNewIdle")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    require(!aslNewIdle || aslMoreWords) { "aslNewIdle requires aslMoreWords=true" }
    val aslAlphabetFallback = providers.gradleProperty("aslAlphabetFallback")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    require(!aslAlphabetFallback || (aslNewIdle && aslCharacterSelection)) {
        "aslAlphabetFallback requires aslNewIdle=true and aslCharacterSelection=true"
    }
    // Avatar signs v2: re-authored A-Z + WHAT/WHERE/WHEN/WHO/WHY/HOW (docs/avatar-signs-v2.md). The GLB is built
    // locally (git-ignored) by tools/avatar_signs_v2/build.py into src/avatarSignsV2/assets. Off = the v1 clips.
    val avatarSignsV2 = providers.gradleProperty("avatarSignsV2")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    require(!avatarSignsV2 || (aslOriginalWords && aslAlphabetFallback)) {
        "avatarSignsV2 requires aslOriginalWords=true and aslAlphabetFallback=true"
    }
    require(!avatarSignsV2 || file("src/avatarSignsV2/assets/asl_animations/original_words_v1/fingerspelling-avatar-v2.glb").exists()) {
        "avatarSignsV2: build the GLB first: python -I tools/avatar_signs_v2/build.py android/app/src/avatarSignsV2/assets/asl_animations/original_words_v1"
    }
    // Avatar words v3: the audited word clips cleaned / re-authored + fixed v2 letters and questions
    // (docs/avatar-words-v3.md). Lives in the v2 GLB (built with build.py --words). Off = the v2 catalog.
    val avatarWordsV3 = providers.gradleProperty("avatarWordsV3")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    require(!avatarWordsV3 || avatarSignsV2) { "avatarWordsV3 requires avatarSignsV2=true" }
    // Avatar vocabulary v4: text rules (ASL drops a / the / is / to ...), synonyms onto existing signs, and later the
    // new authored signs and phrases (docs/avatar-vocab-v4.md). Data in src/avatarVocabV4/assets. Off = the v3 catalog.
    val avatarVocabV4 = providers.gradleProperty("avatarVocabV4")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    require(!avatarVocabV4 || avatarWordsV3) { "avatarVocabV4 requires avatarWordsV3=true" }
    // Additional Text-to-ASL signers (docs/avatar-second-signer-pilot.md): extra choices in Settings, the Original stays
    // the default and unchanged. GLB + manifest per signer, built locally (git-ignored) by
    // tools/avatar_second_signer/library.py into src/avatarSigners/assets/asl_animations/signers/<id>. Off = today's app.
    val avatarSigners = providers.gradleProperty("avatarSigners")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    require(!avatarSigners || avatarVocabV4) { "avatarSigners requires avatarVocabV4=true" }
    require(!avatarSigners || file("src/avatarSigners/assets/asl_animations/signers").isDirectory) {
        "avatarSigners: build a signer first: python -I tools/avatar_second_signer/library.py glb " +
            "android/app/src/avatarSigners/assets/asl_animations/signers/rb_m"
    }
    if (aslSharedCharacter) {
        val sharedAssets = tasks.register<Sync>("prepareAslSharedAssets") {
            from("src/aslPilot/assets") { exclude("asl_animations/vnext/**") }
            from(when {
                aslAlphabetFallback -> "src/aslAlphabet/assets"
                aslNewIdle -> "src/aslIdle/assets"
                aslMoreWords -> "src/aslWords/assets"
                else -> "src/aslShared/assets"
            })
            into(layout.buildDirectory.dir("generated/aslSharedAssets"))
        }
        sourceSets.getByName("debug").assets.srcDir(layout.buildDirectory.dir("generated/aslSharedAssets"))
        tasks.configureEach { if (name == "mergeDebugAssets") dependsOn(sharedAssets) }
    } else if (aslAssetPilot) {
        sourceSets.getByName("debug").assets.srcDir("src/aslPilot/assets")
    }
    val elevenLabsApiKey = providers.gradleProperty("APPHEAR_ELEVENLABS_API_KEY")
        .orElse(providers.environmentVariable("APPHEAR_ELEVENLABS_API_KEY"))
        .orNull
        .orEmpty()
    val elevenLabsVoiceId = providers.gradleProperty("APPHEAR_ELEVENLABS_VOICE_ID")
        .orElse(providers.environmentVariable("APPHEAR_ELEVENLABS_VOICE_ID"))
        .orNull
        .orEmpty()
    val elevenLabsModelId = providers.gradleProperty("APPHEAR_ELEVENLABS_MODEL_ID")
        .orElse(providers.environmentVariable("APPHEAR_ELEVENLABS_MODEL_ID"))
        .orNull
        .orEmpty()
    val supabaseUrl = providers.gradleProperty("APPHEAR_SUPABASE_URL")
        .orElse(providers.gradleProperty("SUPABASE_URL"))
        .orElse(providers.environmentVariable("APPHEAR_SUPABASE_URL"))
        .orElse(providers.environmentVariable("SUPABASE_URL"))
        .orNull
        .orEmpty()
    val supabaseAnonKey = providers.gradleProperty("APPHEAR_SUPABASE_ANON_KEY")
        .orElse(providers.gradleProperty("SUPABASE_ANON_KEY"))
        .orElse(providers.environmentVariable("APPHEAR_SUPABASE_ANON_KEY"))
        .orElse(providers.environmentVariable("SUPABASE_ANON_KEY"))
        .orNull
        .orEmpty()
    val phase1ShadowDebug = providers.gradleProperty("phase1Shadow")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val ruD1Debug = providers.gradleProperty("ruD1")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val ruD10ObservationContinuity = providers.gradleProperty("ruD10A")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val ruD10S5OneShortGap = providers.gradleProperty("ruD10B")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val a1IndependentClock = providers.gradleProperty("a1IndependentClock")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val perceptionVNextDebug = providers.gradleProperty("perceptionVNext")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val phoneCausalRecognitionDebug = providers.gradleProperty("phoneCausalRecognition")
        .map { it.equals("true", ignoreCase = true) }
        .getOrElse(false)
    val recognitionRearCamera = providers.gradleProperty("recognitionRearCamera").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Debug-only conversation-flow timing log (Phase 0); never changes behavior.
    val conversationTimeline = providers.gradleProperty("conversationTimeline").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Phase 1 conversation flow: reuse the Text-to-ASL and Recognition screens instead of stacking copies.
    val conversationFlowV1 = providers.gradleProperty("conversationFlowV1").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Phase 1 D2/D3 (each needs conversationFlowV1): a cancelable countdown that opens Reply after the
    // avatar finishes, and opening speech input after Hear finishes speaking.
    val conversationAutoReply = conversationFlowV1 && providers.gradleProperty("conversationAutoReply").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    val conversationAutoListen = conversationFlowV1 && providers.gradleProperty("conversationAutoListen").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Recognition screen toggle that shows WORD / FINGERSPELL buttons (needs fingerspelling enabled).
    val recognitionModeToolbar = providers.gradleProperty("recognitionModeToolbar").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Recognition screen placement guide; placementGate also pauses WORD while a raised hand is outside it.
    val placementGuide = providers.gradleProperty("placementGuide").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    val placementGate = placementGuide && providers.gradleProperty("placementGate").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // One-screen conversation (conversationFlowV2): reply listening, captions and the avatar stay on the
    // recognition screen. conversationLab installs that build as a separate app beside AppHear.
    val conversationFlowV2 = providers.gradleProperty("conversationFlowV2").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    val conversationLab = conversationFlowV2 && providers.gradleProperty("conversationLab").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // liveLab (needs conversationLab): the AppHear Live recognizer integration build installs under its own
    // app id, beside the Conversation Lab app used for the demo, so it can never replace it.
    val liveLab = conversationLab && providers.gradleProperty("liveLab").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // conversationAutoSay (needs conversationFlowV2): say the signer's words after they stop signing, with a countdown.
    // Debug only: the recognition engine used until one is picked in Settings (a PhoneRecognitionConfiguration
    // name; unknown names fall back to STABLE). The conversation Lab sets EXPERIMENTAL_WORD_V4_HYBRID.
    val defaultRecognitionEngine = providers.gradleProperty("defaultRecognitionEngine").getOrElse("STABLE")
    require(defaultRecognitionEngine.matches(Regex("[A-Z0-9_]+"))) { "defaultRecognitionEngine must be an engine name" }
    val conversationAutoSay = conversationFlowV2 && providers.gradleProperty("conversationAutoSay").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Remote conversation: pair a second phone with a QR code; it shows the host's messages as text and signing.
    // Through the server (supabase/migrations/20261102_remote_conversation.sql + anonymous sign-ins) or,
    // without internet, phone to phone with Nearby Connections (Bluetooth / Wi-Fi Direct permissions).
    val remoteConversation = providers.gradleProperty("remoteConversation").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Two-device conversation (needs remoteConversation + conversationFlowV2): the Recognition screen's QR opens the
    // web receiver (web/receiver) on the other phone, which shows both sides and sends typed replies that this
    // phone says aloud. Server only (supabase/migrations/20261114_two_device_conversation.sql), no phone-to-phone.
    // twoDeviceReceiverUrl: where the receiver page is served, e.g. https://<user>.github.io/apphear-receiver/
    val twoDeviceConversation = remoteConversation && conversationFlowV2 &&
        providers.gradleProperty("twoDeviceConversation").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    val twoDeviceReceiverUrl = providers.gradleProperty("twoDeviceReceiverUrl").getOrElse("").trim()
    require(twoDeviceReceiverUrl.isEmpty() || twoDeviceReceiverUrl.matches(Regex("""https?://[^\s"'\\#]+"""))) {
        "twoDeviceReceiverUrl must be an http(s) URL without a fragment"
    }
    require(!twoDeviceConversation || twoDeviceReceiverUrl.isNotEmpty()) { "twoDeviceConversation needs -PtwoDeviceReceiverUrl" }
    // Guided conversation demo (needs conversationFlowV2): scripted scenarios on the Recognition screen, switched
    // on in Settings. The script decides every message; recognizer predictions are not used while it runs.
    val guidedDemo = conversationFlowV2 && providers.gradleProperty("guidedDemo").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Guided demo v2 content (needs guidedDemo): university scenarios and topic files v2 with placeholders, and
    // Gemini-written answers / placeholder values (validated on the phone; offline the files' defaults are used).
    val guidedDemoLlm = guidedDemo && providers.gradleProperty("guidedDemoLlm").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // Recognition orchestrator step 1 (needs conversationFlowV2): a spelled answer is matched to known school values
    // (assets/interpret) and, when unclear, Gemini picks among the matches; SAY IT confirms what is said.
    val turnInterpreter = conversationFlowV2 && providers.gradleProperty("turnInterpreter").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // School word lists (needs conversationFlowV2; AppHear Live word engine only): while the signer answers, only the
    // word signs of the matched Q&A-bank section may be committed (assets/interpret/school_word_lists_v1.json).
    val schoolWordLists = conversationFlowV2 && providers.gradleProperty("schoolWordLists").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // AppHear Live word model asset folder (debug assets, git-ignored): live_word_mpn_01 = shipped mpn_mean2 (236 words
    // + _none); live_word_mpns_01 = school vocabulary step 3 (+ 14 school/conversation glosses after _none).
    val liveWordAsset = providers.gradleProperty("liveWordAsset").getOrElse("live_word_mpn_01")
    require(liveWordAsset.matches(Regex("live_word_[a-z0-9_]+"))) { "liveWordAsset must be a live_word_* folder" }
    // AppHear Live segmenter: keep one lead frame when the 150 ms pad holds none (low fps; docs/recognition-review-2026-11-15.md).
    val liveSegLeadFrame = providers.gradleProperty("liveSegLeadFrame").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // AppHear Live body pose cadence (every n-th frame; 3 = shipped; 5 = no offline loss, DEV natural 76.7 vs 76.6 %).
    val livePoseEvery = providers.gradleProperty("livePoseEvery").map { it.toInt() }.getOrElse(3)
    require(livePoseEvery in 1..8) { "livePoseEvery must be 1..8" }
    // Off by default (user, 2026-11-15): a spelled answer stays exactly as the letters were read. On: the letters are
    // matched to known school values and the AI may pick or correct the spelling (step 1 behaviour).
    val spelledAutocomplete = turnInterpreter && providers.gradleProperty("spelledAutocomplete").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    // turnInterpreter builds: sentence assist never swaps a signed word for another (user, 2026-11-15); other builds as before.
    val sentenceSwaps = !turnInterpreter || providers.gradleProperty("sentenceSwaps").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    if (conversationFlowV2 || remoteConversation) {
        // In-app listening needs the microphone, and Android 11+ hides the speech service unless the app
        // declares it; phone-to-phone conversations need Bluetooth / Wi-Fi Direct. Added to the debug
        // manifest only; the release manifest never gains any of them.
        val flowPermissions = if (!conversationFlowV2) "" else
            "    <uses-permission android:name=\"android.permission.RECORD_AUDIO\" />\n" +
            "    <queries><intent><action android:name=\"android.speech.RecognitionService\" /></intent></queries>\n"
        val remotePermissions = if (!remoteConversation) "" else listOf(
            "ACCESS_NETWORK_STATE\"", "ACCESS_WIFI_STATE\"", "CHANGE_WIFI_STATE\"",
            "BLUETOOTH\" android:maxSdkVersion=\"30\"", "BLUETOOTH_ADMIN\" android:maxSdkVersion=\"30\"",
            "ACCESS_COARSE_LOCATION\" android:maxSdkVersion=\"32\"", "ACCESS_FINE_LOCATION\" android:maxSdkVersion=\"32\"",
            "BLUETOOTH_SCAN\" android:usesPermissionFlags=\"neverForLocation\"",
            "BLUETOOTH_ADVERTISE\"", "BLUETOOTH_CONNECT\"",
            "NEARBY_WIFI_DEVICES\" android:usesPermissionFlags=\"neverForLocation\"",
        ).joinToString("") { "    <uses-permission android:name=\"android.permission.$it />\n" }
        val flowManifestDir = layout.buildDirectory.dir("generated/conversationFlowV2Manifest")
        val flowManifest = tasks.register<Copy>("prepareConversationFlowV2Manifest") {
            from("src/debug/AndroidManifest.xml")
            into(flowManifestDir)
            inputs.property("permissions", flowPermissions + remotePermissions)
            filter { line: String -> line.replace("</manifest>", flowPermissions + remotePermissions + "</manifest>") }
            doLast {
                val text = flowManifestDir.get().file("AndroidManifest.xml").asFile.readText()
                check(!conversationFlowV2 || "RECORD_AUDIO" in text) { "conversationFlowV2 debug manifest was not generated" }
                check(!remoteConversation || "BLUETOOTH_CONNECT" in text) { "remoteConversation debug manifest was not generated" }
            }
        }
        sourceSets.getByName("debug").manifest.srcFile(flowManifestDir.map { it.file("AndroidManifest.xml") })
        tasks.configureEach { if (name == "preDebugBuild") dependsOn(flowManifest) }
    }
    // Backup LLM for the sentence builder and Context Assist when Gemini is slow or failing. Any
    // OpenAI-compatible service; Groq's free tier by default. The key lives only in the gitignored
    // android/gradle.properties (or the environment) and never reaches release builds.
    val llmFallback = providers.gradleProperty("llmFallback").map { it.equals("true", ignoreCase=true) }.getOrElse(false)
    val llmFallbackApiKey = if (llmFallback) providers.gradleProperty("APPHEAR_FALLBACK_LLM_API_KEY")
        .orElse(providers.environmentVariable("APPHEAR_FALLBACK_LLM_API_KEY")).orNull.orEmpty() else ""
    val llmFallbackBaseUrl = providers.gradleProperty("llmFallbackBaseUrl").getOrElse("https://api.groq.com/openai/v1")
    val llmFallbackModel = providers.gradleProperty("llmFallbackModel").getOrElse("openai/gpt-oss-120b")
    val llmFallbackReasoningEffort = providers.gradleProperty("llmFallbackReasoningEffort").getOrElse("low")
    require(llmFallbackBaseUrl.startsWith("https://")) { "llmFallbackBaseUrl must be https" }
    // Phase 2 evidence-grounded sentence assist: OFF, SHADOW (log only) or VISIBLE (shown; Hear speaks it).
    val sentenceAssistMode = providers.gradleProperty("sentenceAssist").map { it.uppercase() }.getOrElse("OFF")
    require(sentenceAssistMode in setOf("OFF", "SHADOW", "VISIBLE")) { "sentenceAssist must be off, shadow or visible" }
    val recognitionCoordination = providers.gradleProperty("recognitionCoordination").map { it.equals("true",ignoreCase=true) }.getOrElse(false)
    val fingerspellContinuous = providers.gradleProperty("fingerspellContinuous").map { it.equals("true",ignoreCase=true) }.getOrElse(false)
    // Streaming CTC letter commits for the continuous fingerspell flow (needs fingerspell + fingerspellContinuous).
    val fingerspellStreaming = providers.gradleProperty("fingerspellStreaming").map { it.equals("true",ignoreCase=true) }.getOrElse(false)
    // AppHear Live A-Z fingerspelling (needs fingerspell + fingerspellContinuous): replaces V3's fingerspelling
    // only while the AppHear Live word engine runs and its models load; otherwise V3's is used as before.
    val fingerspellLive = providers.gradleProperty("fingerspellLive").map { it.equals("true",ignoreCase=true) }.getOrElse(false)
    // Live fingerspelling letter decoder v2 (needs fingerspellLive): streaming Viterbi for natural + held spelling
    // instead of hold-vote commits. Off = hold-vote, as before.
    val fingerspellDecoderV2 = providers.gradleProperty("fingerspellDecoderV2").map { it.equals("true",ignoreCase=true) }.getOrElse(false)
    // Live fingerspelling precision-first hold rules (needs fingerspellLive): still, confident, one letter per hold.
    val fingerspellPrecise = providers.gradleProperty("fingerspellPrecise").map { it.equals("true",ignoreCase=true) }.getOrElse(false)
    // Fixes on top of fingerspellPrecise: hold lock v2 (T, R, no repeats) and J / Z anchored on the held letter.
    val fingerspellFixes = providers.gradleProperty("fingerspellFixes").map { it.equals("true",ignoreCase=true) }.getOrElse(false)
    val fingerspellDebug = providers.gradleProperty("fingerspell")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    val phoneS2DebugPackage = providers.gradleProperty("apphearPhoneS2Package")
        .orNull
        ?.uppercase()
        ?: "S2_R2_CANDIDATE"
    val contextPhraseAssistDebug = providers.gradleProperty("contextPhraseAssist")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    val contextPhraseAssistProvider = providers.gradleProperty("contextPhraseAssistProvider")
        .orNull?.lowercase() ?: "fake"
    val contextPhraseCaptureDebug = providers.gradleProperty("contextPhraseCapture")
        .map { it.equals("true", ignoreCase = true) }.getOrElse(false)
    require(contextPhraseAssistProvider in setOf("fake", "remote", "gemini"))
    val contextPhraseAssistApiKey = providers.gradleProperty("APPHEAR_CONTEXT_ASSIST_API_KEY")
        .orElse(providers.environmentVariable("APPHEAR_CONTEXT_ASSIST_API_KEY"))
        .orNull.orEmpty()
    val contextPhraseAssistGeminiApiKey = if (contextPhraseAssistDebug &&
        contextPhraseAssistProvider == "gemini") {
        providers.gradleProperty("APPHEAR_GEMINI_API_KEY")
            .orElse(providers.environmentVariable("APPHEAR_GEMINI_API_KEY"))
            .orNull.orEmpty()
    } else ""
    require(phoneS2DebugPackage in setOf("S2_R2_CANDIDATE", "PHASE7_CONTROL")) {
        "apphearPhoneS2Package must be S2_R2_CANDIDATE or PHASE7_CONTROL"
    }

    namespace = "com.example.apphear"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.example.apphear"
        manifestPlaceholders["appLabel"] = "@string/app_name"
        manifestPlaceholders["remoteConversationEnabled"] = "false"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        buildConfigField("String", "ELEVENLABS_API_KEY", "\"$elevenLabsApiKey\"")
        buildConfigField("String", "ELEVENLABS_VOICE_ID", "\"$elevenLabsVoiceId\"")
        buildConfigField("String", "ELEVENLABS_MODEL_ID", "\"$elevenLabsModelId\"")
        buildConfigField("String", "SUPABASE_URL", "\"$supabaseUrl\"")
        buildConfigField("String", "SUPABASE_ANON_KEY", "\"$supabaseAnonKey\"")
    }

    buildTypes {
        debug {
            buildConfigField("boolean", "RECOGNITION_V3_PARALLEL_HANDS_ENABLED", recognitionV3ParallelHands.toString())
            buildConfigField("boolean", "RECOGNITION_V3_PROFILE_ENABLED", recognitionV3Profile.toString())
            buildConfigField("boolean", "ASL_ORIGINAL_WORDS_ENABLED", aslOriginalWords.toString())
            buildConfigField("boolean", "RECOGNITION_REAR_CAMERA_ENABLED", recognitionRearCamera.toString())
            buildConfigField("boolean", "CONVERSATION_TIMELINE_ENABLED", conversationTimeline.toString())
            buildConfigField("boolean", "CONVERSATION_FLOW_V1_ENABLED", conversationFlowV1.toString())
            buildConfigField("boolean", "CONVERSATION_AUTO_REPLY_ENABLED", conversationAutoReply.toString())
            buildConfigField("boolean", "CONVERSATION_AUTO_LISTEN_ENABLED", conversationAutoListen.toString())
            buildConfigField("boolean", "LLM_FALLBACK_ENABLED", llmFallback.toString())
            buildConfigField("boolean", "RECOGNITION_MODE_TOOLBAR_ENABLED", recognitionModeToolbar.toString())
            buildConfigField("boolean", "PLACEMENT_GUIDE_ENABLED", placementGuide.toString())
            buildConfigField("boolean", "PLACEMENT_GATE_ENABLED", placementGate.toString())
            buildConfigField("boolean", "CONVERSATION_FLOW_V2_ENABLED", conversationFlowV2.toString())
            buildConfigField("boolean", "CONVERSATION_AUTO_SAY_ENABLED", conversationAutoSay.toString())
            buildConfigField("boolean", "REMOTE_CONVERSATION_ENABLED", remoteConversation.toString())
            buildConfigField("boolean", "TWO_DEVICE_CONVERSATION_ENABLED", twoDeviceConversation.toString())
            buildConfigField("String", "TWO_DEVICE_RECEIVER_URL", "\"$twoDeviceReceiverUrl\"")
            buildConfigField("boolean", "GUIDED_DEMO_ENABLED", guidedDemo.toString())
            buildConfigField("boolean", "GUIDED_DEMO_LLM_ENABLED", guidedDemoLlm.toString())
            buildConfigField("boolean", "TURN_INTERPRETER_ENABLED", turnInterpreter.toString())
            buildConfigField("boolean", "SCHOOL_WORD_LISTS_ENABLED", schoolWordLists.toString())
            buildConfigField("String", "LIVE_WORD_ASSET_DIR", "\"$liveWordAsset\"")
            buildConfigField("boolean", "LIVE_SEG_LEAD_FRAME", liveSegLeadFrame.toString())
            buildConfigField("int", "LIVE_POSE_EVERY", livePoseEvery.toString())
            buildConfigField("boolean", "SPELLED_AUTOCOMPLETE_ENABLED", spelledAutocomplete.toString())
            buildConfigField("boolean", "SENTENCE_SWAPS_ENABLED", sentenceSwaps.toString())
            manifestPlaceholders["remoteConversationEnabled"] = remoteConversation.toString()
            buildConfigField("String", "DEFAULT_RECOGNITION_ENGINE", "\"$defaultRecognitionEngine\"")
            if (conversationLab) {
                // Live Lab (.livelab) wins; a two-device build without it installs beside the demo app (.twodevicelab).
                applicationIdSuffix = if (liveLab) ".livelab" else if (twoDeviceConversation) ".twodevicelab" else ".conversationlab"
                versionNameSuffix = if (liveLab) "-live-lab" else if (twoDeviceConversation) "-two-device-lab" else "-conversation-lab"
                manifestPlaceholders["appLabel"] = if (liveLab) "@string/live_lab_app_name"
                    else if (twoDeviceConversation) "@string/two_device_lab_app_name" else "@string/conversation_lab_app_name"
            }
            buildConfigField("String", "LLM_FALLBACK_API_KEY", "\"$llmFallbackApiKey\"")
            buildConfigField("String", "LLM_FALLBACK_BASE_URL", "\"$llmFallbackBaseUrl\"")
            buildConfigField("String", "LLM_FALLBACK_MODEL", "\"$llmFallbackModel\"")
            buildConfigField("String", "LLM_FALLBACK_REASONING_EFFORT", "\"$llmFallbackReasoningEffort\"")
            buildConfigField("String", "SENTENCE_ASSIST_MODE", "\"$sentenceAssistMode\"")
            buildConfigField("boolean", "RECOGNITION_COORDINATION_ENABLED", (recognitionCoordination && fingerspellDebug && fingerspellContinuous && contextPhraseAssistDebug).toString())
            buildConfigField("boolean", "FINGERSPELL_CONTINUOUS_ENABLED", (fingerspellDebug && fingerspellContinuous).toString())
            buildConfigField("boolean", "FINGERSPELL_STREAMING_ENABLED", (fingerspellDebug && fingerspellContinuous && fingerspellStreaming).toString())
            buildConfigField("boolean", "FINGERSPELL_LIVE_ENABLED", (fingerspellDebug && fingerspellContinuous && fingerspellLive).toString())
            buildConfigField("boolean", "FINGERSPELL_DECODER_V2", (fingerspellDebug && fingerspellContinuous && fingerspellLive && fingerspellDecoderV2).toString())
            buildConfigField("boolean", "FINGERSPELL_PRECISE", (fingerspellDebug && fingerspellContinuous && fingerspellLive && fingerspellPrecise).toString())
            buildConfigField("boolean", "FINGERSPELL_FIXES", (fingerspellDebug && fingerspellContinuous && fingerspellLive && fingerspellPrecise && fingerspellFixes).toString())
            buildConfigField("boolean", "FINGERSPELL_EXPERIMENT_ENABLED", fingerspellDebug.toString())
            buildConfigField("boolean", "PROFILE_ACCOUNTS_ENABLED", profileAccounts.toString())
            buildConfigField("boolean", "SETTINGS_V2_ENABLED", settingsV2.toString())
            buildConfigField("boolean", "ASL_ASSET_PILOT_ENABLED", aslAssetPilot.toString())
            buildConfigField("boolean", "ASL_SHARED_CHARACTER_ENABLED", aslSharedCharacter.toString())
            buildConfigField("boolean", "ASL_MORE_WORDS_ENABLED", aslMoreWords.toString())
            buildConfigField("boolean", "ASL_CHARACTER_SELECTION_ENABLED", aslCharacterSelection.toString())
            buildConfigField("boolean", "ASL_NEW_IDLE_ENABLED", aslNewIdle.toString())
            buildConfigField("boolean", "ASL_ALPHABET_FALLBACK_ENABLED", aslAlphabetFallback.toString())
            buildConfigField("boolean", "AVATAR_SIGNS_V2_ENABLED", avatarSignsV2.toString())
            buildConfigField("boolean", "AVATAR_WORDS_V3_ENABLED", avatarWordsV3.toString())
            buildConfigField("boolean", "AVATAR_VOCAB_V4_ENABLED", avatarVocabV4.toString())
            buildConfigField("boolean", "AVATAR_SIGNERS_ENABLED", avatarSigners.toString())
            buildConfigField("String", "APP_PHONE_S2_PACKAGE", "\"$phoneS2DebugPackage\"")
            buildConfigField("boolean", "CONTEXT_PHRASE_ASSIST_ENABLED", contextPhraseAssistDebug.toString())
            buildConfigField("boolean", "CONTEXT_PHRASE_CAPTURE_ENABLED", contextPhraseCaptureDebug.toString())
            buildConfigField("String", "CONTEXT_PHRASE_ASSIST_PROVIDER", "\"$contextPhraseAssistProvider\"")
            buildConfigField("String", "CONTEXT_PHRASE_ASSIST_API_KEY", "\"$contextPhraseAssistApiKey\"")
            buildConfigField("String", "CONTEXT_PHRASE_ASSIST_GEMINI_API_KEY",
                "\"$contextPhraseAssistGeminiApiKey\"")
            buildConfigField("boolean", "PHASE1_SHADOW_ENABLED", phase1ShadowDebug.toString())
            buildConfigField("boolean", "RU_D1_ENABLED", ruD1Debug.toString())
            buildConfigField(
                "boolean",
                "RU_D10_OBSERVATION_CONTINUITY_ENABLED",
                ruD10ObservationContinuity.toString(),
            )
            buildConfigField("boolean", "RU_D10_S5_ONE_SHORT_GAP_ENABLED", ruD10S5OneShortGap.toString())
            buildConfigField("boolean", "A1_INDEPENDENT_CLOCK_ENABLED", a1IndependentClock.toString())
            buildConfigField("boolean", "PERCEPTION_VNEXT_ENABLED", perceptionVNextDebug.toString())
            buildConfigField(
                "boolean",
                "PHONE_CAUSAL_RECOGNITION_ENABLED",
                phoneCausalRecognitionDebug.toString(),
            )
        }
        release {
            buildConfigField("boolean", "RECOGNITION_V3_PARALLEL_HANDS_ENABLED", "false")
            buildConfigField("boolean", "RECOGNITION_V3_PROFILE_ENABLED", "false")
            buildConfigField("boolean", "ASL_ORIGINAL_WORDS_ENABLED", "false")
            buildConfigField("boolean", "RECOGNITION_REAR_CAMERA_ENABLED", "false")
            buildConfigField("boolean", "CONVERSATION_TIMELINE_ENABLED", "false")
            buildConfigField("boolean", "CONVERSATION_FLOW_V1_ENABLED", "false")
            buildConfigField("boolean", "CONVERSATION_AUTO_REPLY_ENABLED", "false")
            buildConfigField("boolean", "CONVERSATION_AUTO_LISTEN_ENABLED", "false")
            buildConfigField("boolean", "LLM_FALLBACK_ENABLED", "false")
            buildConfigField("boolean", "RECOGNITION_MODE_TOOLBAR_ENABLED", "false")
            buildConfigField("boolean", "PLACEMENT_GUIDE_ENABLED", "false")
            buildConfigField("boolean", "PLACEMENT_GATE_ENABLED", "false")
            buildConfigField("boolean", "CONVERSATION_FLOW_V2_ENABLED", "false")
            buildConfigField("boolean", "CONVERSATION_AUTO_SAY_ENABLED", "false")
            buildConfigField("boolean", "REMOTE_CONVERSATION_ENABLED", "false")
            buildConfigField("boolean", "TWO_DEVICE_CONVERSATION_ENABLED", "false")
            buildConfigField("String", "TWO_DEVICE_RECEIVER_URL", "\"\"")
            buildConfigField("boolean", "GUIDED_DEMO_ENABLED", "false")
            buildConfigField("boolean", "GUIDED_DEMO_LLM_ENABLED", "false")
            buildConfigField("boolean", "TURN_INTERPRETER_ENABLED", "false")
            buildConfigField("boolean", "SCHOOL_WORD_LISTS_ENABLED", "false")
            buildConfigField("String", "LIVE_WORD_ASSET_DIR", "\"live_word_mpn_01\"")
            buildConfigField("boolean", "LIVE_SEG_LEAD_FRAME", "false")
            buildConfigField("int", "LIVE_POSE_EVERY", "3")
            buildConfigField("boolean", "SPELLED_AUTOCOMPLETE_ENABLED", "false")
            buildConfigField("boolean", "SENTENCE_SWAPS_ENABLED", "true")
            buildConfigField("String", "DEFAULT_RECOGNITION_ENGINE", "\"STABLE\"")
            buildConfigField("String", "LLM_FALLBACK_API_KEY", "\"\"")
            buildConfigField("String", "LLM_FALLBACK_BASE_URL", "\"\"")
            buildConfigField("String", "LLM_FALLBACK_MODEL", "\"\"")
            buildConfigField("String", "LLM_FALLBACK_REASONING_EFFORT", "\"\"")
            buildConfigField("String", "SENTENCE_ASSIST_MODE", "\"OFF\"")
            buildConfigField("boolean", "RECOGNITION_COORDINATION_ENABLED", "false")
            buildConfigField("boolean", "FINGERSPELL_CONTINUOUS_ENABLED", "false")
            buildConfigField("boolean", "FINGERSPELL_STREAMING_ENABLED", "false")
            buildConfigField("boolean", "FINGERSPELL_LIVE_ENABLED", "false")
            buildConfigField("boolean", "FINGERSPELL_DECODER_V2", "false")
            buildConfigField("boolean", "FINGERSPELL_PRECISE", "false")
            buildConfigField("boolean", "FINGERSPELL_FIXES", "false")
            buildConfigField("boolean", "FINGERSPELL_EXPERIMENT_ENABLED", "false")
            buildConfigField("boolean", "PROFILE_ACCOUNTS_ENABLED", "false")
            buildConfigField("boolean", "SETTINGS_V2_ENABLED", "false")
            buildConfigField("boolean", "ASL_ASSET_PILOT_ENABLED", "false")
            buildConfigField("boolean", "ASL_SHARED_CHARACTER_ENABLED", "false")
            buildConfigField("boolean", "ASL_MORE_WORDS_ENABLED", "false")
            buildConfigField("boolean", "ASL_CHARACTER_SELECTION_ENABLED", "false")
            buildConfigField("boolean", "ASL_NEW_IDLE_ENABLED", "false")
            buildConfigField("boolean", "ASL_ALPHABET_FALLBACK_ENABLED", "false")
            buildConfigField("boolean", "AVATAR_SIGNS_V2_ENABLED", "false")
            buildConfigField("boolean", "AVATAR_WORDS_V3_ENABLED", "false")
            buildConfigField("boolean", "AVATAR_VOCAB_V4_ENABLED", "false")
            buildConfigField("boolean", "AVATAR_SIGNERS_ENABLED", "false")
            buildConfigField("String", "APP_PHONE_S2_PACKAGE", "\"S2_R2_CANDIDATE\"")
            buildConfigField("boolean", "CONTEXT_PHRASE_ASSIST_ENABLED", "false")
            buildConfigField("boolean", "CONTEXT_PHRASE_CAPTURE_ENABLED", "false")
            buildConfigField("String", "CONTEXT_PHRASE_ASSIST_PROVIDER", "\"disabled\"")
            buildConfigField("String", "CONTEXT_PHRASE_ASSIST_API_KEY", "\"\"")
            buildConfigField("String", "CONTEXT_PHRASE_ASSIST_GEMINI_API_KEY", "\"\"")
            isMinifyEnabled = false
            buildConfigField("boolean", "PHASE1_SHADOW_ENABLED", "false")
            buildConfigField("boolean", "RU_D1_ENABLED", "false")
            buildConfigField("boolean", "RU_D10_OBSERVATION_CONTINUITY_ENABLED", "false")
            buildConfigField("boolean", "RU_D10_S5_ONE_SHORT_GAP_ENABLED", "false")
            buildConfigField("boolean", "A1_INDEPENDENT_CLOCK_ENABLED", "false")
            buildConfigField("boolean", "PERCEPTION_VNEXT_ENABLED", "false")
            buildConfigField("boolean", "PHONE_CAUSAL_RECOGNITION_ENABLED", "false")
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    kotlinOptions {
        jvmTarget = "11"
    }
    // MediaPipe .task models + the TFLite model must stay uncompressed so they can be memory-mapped.
    androidResources {
        noCompress += "task"
        noCompress += "tflite"
        noCompress += "onnx"
    }
    buildFeatures {
        buildConfig = true
        viewBinding = true
    }
    if (aslOriginalWords) {
        sourceSets.getByName("debug").assets.srcDir("src/aslOriginalWords/assets")
        if (avatarSignsV2) sourceSets.getByName("debug").assets.srcDir("src/avatarSignsV2/assets")
        if (avatarVocabV4) sourceSets.getByName("debug").assets.srcDir("src/avatarVocabV4/assets")
        if (avatarSigners) sourceSets.getByName("debug").assets.srcDir("src/avatarSigners/assets")
    }
    providers.gradleProperty("recognitionV3FixtureDir").orNull?.let {
        sourceSets.getByName("androidTest").assets.srcDir(it)
    }
    if (fingerspellDebug) {
        val fingerspellArtifacts = providers.gradleProperty("fingerspellArtifactDir")
            .getOrElse("../../artifacts/fingerspelling_android_01")
        sourceSets.getByName("debug").assets.srcDir("$fingerspellArtifacts/android_assets")
        sourceSets.getByName("androidTest").assets.srcDir("$fingerspellArtifacts/parity_assets")
    }
}

dependencies {

    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.appcompat)
    implementation(libs.material)
    implementation(libs.androidx.activity)
    implementation(libs.androidx.constraintlayout)

    // S0 capture (CameraX) + S1/S2 landmarkers (MediaPipe Tasks Vision) + async (coroutines).
    implementation(libs.androidx.camera.core)
    implementation(libs.androidx.camera.camera2)
    implementation(libs.androidx.camera.lifecycle)
    implementation(libs.androidx.camera.view)
    implementation(libs.mediapipe.tasks.vision)
    implementation(libs.kotlinx.coroutines.android)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.navigation.fragment.ktx)
    implementation(libs.androidx.navigation.ui.ktx)
    implementation(libs.androidx.viewpager2)
    implementation(libs.androidx.webkit)

    // Remote conversation: live channel (WebSocket) and QR codes.
    implementation(libs.okhttp)
    implementation(libs.zxing.core)
    implementation(libs.play.services.nearby)

    // S6 recognition: the INT8 streaming model (custom .tflite, separate from MediaPipe's landmarkers).
    implementation(libs.tensorflow.lite)

    // Candidate01 uses the already-parity-checked DWPose-t ONNX runner in the real app.
    implementation(libs.onnxruntime.android)

    testImplementation(libs.junit)
    testImplementation(libs.gson)
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
}
