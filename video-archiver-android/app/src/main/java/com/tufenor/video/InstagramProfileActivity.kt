package com.tufenor.video

import android.app.Activity
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONTokener

class InstagramProfileActivity : Activity() {
    private lateinit var webView: WebView
    private lateinit var status: TextView
    private val handler = Handler(Looper.getMainLooper())
    private val links = LinkedHashSet<String>()
    private var attempts = 0
    private var limit = 50

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        limit = intent.getIntExtra("limit", 50).coerceAtLeast(1)
        val url = intent.getStringExtra("url").orEmpty()
        CookieManager.getInstance().setAcceptCookie(true)
        status = TextView(this).apply { setTextColor(Color.WHITE); setPadding(24, 18, 24, 18); text = "Abrindo perfil autenticado..." }
        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.loadsImagesAutomatically = true
            settings.userAgentString = "Mozilla/5.0 (Linux; Android 13; SM-A536E) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36"
            addJavascriptInterface(Bridge(), "Tufenor")
            webViewClient = object : WebViewClient() {
                override fun onPageFinished(view: WebView?, pageUrl: String?) {
                    super.onPageFinished(view, pageUrl)
                    if (attempts == 0) handler.postDelayed({ scanPage() }, 2500)
                }
            }
        }
        val scan = Button(this).apply {
            text = "Coletar vídeos visíveis"
            setTextColor(Color.BLACK)
            setBackgroundColor(Color.rgb(123, 215, 208))
            isAllCaps = false
            setOnClickListener { scanPage() }
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(11, 13, 16))
            addView(status, LinearLayout.LayoutParams(-1, -2))
            addView(scan, LinearLayout.LayoutParams(-1, -2))
            addView(webView, LinearLayout.LayoutParams(-1, 0, 1f))
        })
        webView.loadUrl(url)
    }

    private fun scanPage() {
        if (attempts >= 12 || links.size >= limit) return finishWithLinks()
        attempts++
        status.text = "Encontrados ${links.size}/$limit · rolando o perfil..."
        webView.evaluateJavascript("""
            (function() {
              window.scrollBy(0, Math.max(window.innerHeight * 0.85, 500));
              var out = Array.from(document.querySelectorAll('a[href]'))
                .map(function(a) { return a.href; })
                .filter(function(h) { return /\/(reel|p|tv)\/[^/]+/.test(h); });
              return JSON.stringify(Array.from(new Set(out)));
            })()
        """.trimIndent(), null)
        handler.postDelayed({
            webView.evaluateJavascript("""
                JSON.stringify(Array.from(new Set(Array.from(document.querySelectorAll('a[href]')).map(function(a){return a.href;}).filter(function(h){return /\/(reel|p|tv)\/[^/]+/.test(h);}))))
            """.trimIndent()) { raw -> onLinks(raw) }
        }, 700)
    }

    private fun onLinks(raw: String) {
        try {
            val decoded = JSONTokener(raw).nextValue() as? String ?: return scheduleNext()
            val array = JSONArray(decoded)
            for (i in 0 until array.length()) {
                if (links.size >= limit) break
                links.add(normalizeInstagramUrl(array.optString(i)))
            }
        } catch (_: Exception) { }
        scheduleNext()
    }

    private fun normalizeInstagramUrl(raw: String): String {
        val parsed = runCatching { Uri.parse(raw) }.getOrNull() ?: return raw
        val parts = parsed.pathSegments.filter { it.isNotBlank() }
        if (parts.size >= 3 && parts[1] in setOf("p", "reel", "tv")) {
            return parsed.buildUpon()
                .path("/${parts[1]}/${parts[2]}/")
                .clearQuery()
                .fragment(null)
                .build()
                .toString()
        }
        return raw
    }

    private fun scheduleNext() {
        if (links.size >= limit || attempts >= 12) finishWithLinks()
        else handler.postDelayed({ scanPage() }, 700)
    }

    private fun finishWithLinks() {
        if (links.isEmpty()) {
            status.text = "Não encontrei links de vídeo nesta página. Verifique o login, role o perfil e toque novamente em Coletar vídeos."
            attempts = 0
            return
        }
        val result = intent
        result.putStringArrayListExtra("urls", ArrayList(links.take(limit)))
        setResult(RESULT_OK, result)
        finish()
    }

    private inner class Bridge {
        @JavascriptInterface fun noop() = Unit
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        webView.destroy()
        super.onDestroy()
    }
}
