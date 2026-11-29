package com.example.apphear.domain.texttoasl

class AslPhrasePlanner(
    private val catalog: AslAnimationCatalog,
    private val normalizer: AslTextNormalizer = AslTextNormalizer(),
    private val completeWordFallback: Boolean = false,
    private val dictionarySequenceMode: Boolean = false,
    /** Avatar vocabulary v4 text rules (dictionary sequence mode only); null = every word is signed or spelled. */
    val glossRules: AslGlossRules? = null,
) {
    fun plan(input: String?, forceSpellingFromToken: Int? = null): TextToAslPlan {
        val requestedText = input?.trim().orEmpty()
        if (dictionarySequenceMode) return planDictionarySequence(requestedText, forceSpellingFromToken)
        var remaining = normalizer.normalize(input)
        val queue = mutableListOf<AslAnimationAsset>()
        val unsupported = mutableListOf<String>()

        while (remaining.isNotEmpty()) {
            val match = findLongestMatch(remaining)
            if (match != null) {
                queue += match.asset
                remaining = consume(remaining, match.alias.length)
                continue
            }

            if (completeWordFallback) {
                val token = remaining.substringBefore(' ')
                val letters = token.map { catalog.findLetter(it) }
                if (token.isNotEmpty() && token.all { it in 'a'..'z' } && letters.all { it != null }) {
                    queue += letters.filterNotNull()
                } else if (token.isNotEmpty()) {
                    unsupported += token
                }
                remaining = consume(remaining, token.length)
            } else {
                val first = remaining.first()
                if (first.isLetter()) {
                    val letter = catalog.findByAlias(first.toString())
                    if (letter != null) queue += letter else unsupported += first.toString()
                }
                remaining = consume(remaining, 1)
            }
        }

        return TextToAslPlan(
            requestedText = requestedText,
            normalizedText = normalizer.normalize(input),
            queue = queue,
            unsupportedTokens = unsupported,
        )
    }

    private fun planDictionarySequence(input: String, forceSpellingFromToken: Int?,
                                       rules: AslGlossRules? = glossRules): TextToAslPlan {
        val normalized = normalizer.normalizeSequence(rules?.prepare(input) ?: input, preserveSymbols = completeWordFallback)
        // Match declared text forms, never internal IDs or partial characters of a word.
        val entries = catalog.getAssets().filter { it.type != AslAnimationAsset.Type.POSE }
            .flatMap { asset -> asset.aliases.map { normalizer.normalizeSequence(it) to asset } }
            .filter { it.first.isNotBlank() }
        val byAlias = linkedMapOf<String, AslAnimationAsset>()
        for ((alias, asset) in entries) {
            require(byAlias[alias] == null || byAlias[alias]?.id == asset.id) {
                "Ambiguous normalized sign alias: $alias"
            }
            byAlias[alias] = asset
        }
        byAlias[normalized]?.takeIf { forceSpellingFromToken == null }?.let { asset ->
            return TextToAslPlan(input, normalized, listOf(asset), emptyList(),
                TextToAslPlan.Mode.DICTIONARY_ENTRY)
        }
        var remaining = normalized
        // Phase 5c phrase table: a phrase plays only when the catalog (this signer) has every one of its signs.
        val byId = catalog.getAssets().filter { it.type != AslAnimationAsset.Type.POSE }.associateBy { it.id }
        val phrases = rules?.phrases.orEmpty().filter { p -> p.signIds.all { it in byId } }
            .flatMap { p -> p.english.map { normalizer.normalizeSequence(rules!!.prepare(it)) to p } }
            .filter { it.first.isNotBlank() }.sortedByDescending { it.first.length }
        val queue = mutableListOf<AslAnimationAsset>()
        val unsupported = mutableListOf<String>()
        val spelled = mutableListOf<String>()
        val aliases = byAlias.keys.sortedByDescending { it.length }
        var tokenIndex = 0
        while (remaining.isNotEmpty()) {
            // Text rules stop where a name is forced to be spelled ("my name is Hope").
            val ruled = rules != null && (forceSpellingFromToken == null || tokenIndex < forceSpellingFromToken)
            val head = remaining.substringBefore(' ')
            val phrase = if (!ruled) null else phrases.firstOrNull { (form, _) ->
                (remaining == form || remaining.startsWith("$form ")) &&
                    (forceSpellingFromToken == null || tokenIndex + form.split(' ').size <= forceSpellingFromToken) }
            if (phrase != null) {
                queue += phrase.second.signIds.map(byId::getValue)
                remaining = consume(remaining, phrase.first.length)
                tokenIndex += phrase.first.split(' ').size
                continue
            }
            if (ruled && rules!!.isQuestionAuxiliary(head, remaining.split(' ').getOrNull(1))) {
                remaining = consume(remaining, head.length)
                tokenIndex++
                continue
            }
            val alias = aliases.firstOrNull { (remaining == it || remaining.startsWith("$it ")) &&
                (forceSpellingFromToken == null || tokenIndex + it.split(' ').size <= forceSpellingFromToken) }
            if (ruled && rules!!.isDropped(alias ?: head) && (alias == null || !alias.contains(' '))) {
                remaining = consume(remaining, head.length)
                tokenIndex++
                continue
            }
            val base = if (alias == null && ruled) rules!!.baseForm(head) { it in byAlias } else null
            if (base != null) {
                queue += byAlias.getValue(base)
                remaining = consume(remaining, head.length)
                tokenIndex++
            } else if (alias != null) {
                queue += byAlias.getValue(alias)
                remaining = consume(remaining, alias.length)
                tokenIndex += alias.split(' ').size
            } else {
                val word = remaining.substringBefore(' ')
                val letters = if (completeWordFallback && word.isNotEmpty() && word.all { it in 'a'..'z' })
                    word.map { catalog.findLetter(it) } else emptyList()
                // Whole-word atomic fallback: never omit an unrenderable character or missing letter.
                if (letters.isNotEmpty() && letters.all { it != null } && word.length <= 80) {
                    spelled += word
                    queue += letters.mapIndexed { index, letter -> requireNotNull(letter).copy(
                        displayText = "Fingerspelling ${word.uppercase()}: ${word[index].uppercaseChar()} (${index + 1}/${word.length})") }
                } else unsupported += word
                remaining = consume(remaining, word.length)
                tokenIndex++
            }
        }
        // Input made only of dropped words ("the"): spell it rather than play nothing.
        if (rules != null && queue.isEmpty() && unsupported.isEmpty() && normalized.isNotEmpty())
            return planDictionarySequence(input, forceSpellingFromToken, rules = null)
        // Phase 5b: a yes/no question ends on the copy of its last sign with raised brows, when there is one.
        if (rules != null && queue.isNotEmpty() && queue.last().type == AslAnimationAsset.Type.WORD) {
            val analysis = AslInputAnalysis.analyze(input, normalizer)
            if (analysis.isQuestion && analysis.intent != AslInputAnalysis.Intent.WH_QUESTION &&
                normalized.split(' ').none { it in WH_WORDS }) {
                byId["${queue.last().id}_q"]?.takeIf { AslAvatarVocabV4.YES_NO_QUESTION in it.metadata.embeddedNonManualMarkers }
                    ?.let { queue[queue.size - 1] = it }
            }
        }
        if (queue.size > 256) return TextToAslPlan(input, normalized, emptyList(), unsupported,
            TextToAslPlan.Mode.BLOCKED_MEANING, translationNotice = "Input too long; use shorter word groups")
        return TextToAslPlan(input, normalized, queue, unsupported,
            if (spelled.isEmpty()) TextToAslPlan.Mode.WORD_SEQUENCE else TextToAslPlan.Mode.MIXED_FINGERSPELLING,
            fingerspelledWords = spelled)
    }

    private fun findLongestMatch(text: String): Match? {
        for (alias in catalog.getAliasesLongestFirst()) {
            if (text == alias || text.startsWith("$alias ")) {
                val asset = catalog.findByAlias(alias)
                if (asset != null) return Match(alias, asset)
            }
        }
        return null
    }

    private fun consume(text: String, count: Int): String {
        return text
            .substring(minOf(count, text.length))
            .trim()
            .replace(Regex("^\\s+"), "")
    }

    private companion object {
        val WH_WORDS = setOf("what", "where", "when", "why", "who", "whose", "which", "how")
    }

    private data class Match(
        val alias: String,
        val asset: AslAnimationAsset,
    )
}

