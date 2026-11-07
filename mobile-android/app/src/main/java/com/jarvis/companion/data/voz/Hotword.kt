package com.jarvis.companion.data.voz

/**
 * Detecta "Jarvis" no texto reconhecido pelo microfone do celular e devolve
 * o resto da frase como comando. Fica aqui (puro, sem Android) para ser
 * testado como qualquer Kotlin.
 */
object Hotword {
    private val VARIANTES = setOf(
        "jarvis", "javis", "jaris", "javir", "jarvi", "jarves", "jarvez", "jarvs",
    )

    /**
     * @return o comando depois do hotword (string vazia se so disse "Jarvis"),
     *         ou null se o hotword nao apareceu.
     */
    fun extrairComando(texto: String?): String? {
        if (texto.isNullOrBlank()) return null
        val norm = texto.trim().lowercase()
            .replace(Regex("[,.;:!?]"), " ")
            .replace(Regex("\\s+"), " ")
        val palavras = norm.split(' ')
        val idx = palavras.indexOfFirst { it in VARIANTES }
        if (idx < 0) return null
        return palavras.drop(idx + 1).joinToString(" ").trim()
    }
}
