package com.jarvis.kiosk

import android.app.Activity
import android.content.Intent
import android.content.SharedPreferences
import android.os.Bundle
import android.view.GestureDetector
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.webkit.*
import android.widget.FrameLayout
import android.widget.RelativeLayout
import android.widget.TextView

class KioskActivity : Activity() {

    private lateinit var webView: WebView
    private lateinit var prefs: SharedPreferences
    private lateinit var errorView: View
    private lateinit var tvErrorUrl: TextView

    private var tapCount = 0
    private var lastTapTime = 0L

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        window.addFlags(
            WindowManager.LayoutParams.FLAG_FULLSCREEN or
            WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON
        )

        prefs = getSharedPreferences(PREFS, MODE_PRIVATE)

        val root = FrameLayout(this)
        setContentView(root)

        webView = WebView(this).apply {
            layoutParams = FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
        }
        configureWebView()
        root.addView(webView)

        errorView = buildErrorView()
        root.addView(errorView)

        // 5× no canto superior direito abre configurações
        val gd = GestureDetector(this, object : GestureDetector.SimpleOnGestureListener() {
            override fun onSingleTapUp(e: MotionEvent): Boolean {
                val inCorner = e.x > webView.width * 0.85f && e.y < webView.height * 0.15f
                if (inCorner) {
                    val now = System.currentTimeMillis()
                    if (now - lastTapTime > 2000) tapCount = 0
                    lastTapTime = now
                    if (++tapCount >= 5) {
                        tapCount = 0
                        startActivity(Intent(this@KioskActivity, SettingsActivity::class.java))
                    }
                }
                return false
            }
        })
        webView.setOnTouchListener { _, event -> gd.onTouchEvent(event); false }

        loadPanel()
    }

    @Suppress("DEPRECATION", "SetJavaScriptEnabled")
    private fun configureWebView() {
        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            useWideViewPort = true
            loadWithOverviewMode = true
            builtInZoomControls = false
            displayZoomControls = false
            setSupportZoom(false)
            // Sem cache offline — o painel já tem polling próprio a cada 2s
            cacheMode = WebSettings.LOAD_NO_CACHE
        }

        webView.webViewClient = object : WebViewClient() {
            @Suppress("OVERRIDE_DEPRECATION")
            override fun shouldOverrideUrlLoading(view: WebView, url: String): Boolean = false

            @Suppress("OVERRIDE_DEPRECATION")
            override fun onReceivedError(
                view: WebView, errorCode: Int,
                description: String, failingUrl: String
            ) {
                showError(failingUrl)
            }
        }

        webView.webChromeClient = WebChromeClient()
        hideSystemUI(webView)
    }

    private fun loadPanel() {
        val url = prefs.getString(PREF_URL, DEFAULT_URL) ?: DEFAULT_URL
        errorView.visibility = View.GONE
        webView.visibility = View.VISIBLE
        webView.loadUrl(url)
    }

    private fun showError(url: String) {
        webView.visibility = View.GONE
        tvErrorUrl.text = url
        errorView.visibility = View.VISIBLE
    }

    private fun buildErrorView(): View {
        val layout = RelativeLayout(this).apply {
            layoutParams = FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
            setBackgroundColor(0xFF000000.toInt())
            visibility = View.GONE
        }

        // Título
        val tvTitle = TextView(this).apply {
            id = View.generateViewId()
            text = "JARVIS OS — SERVIDOR INDISPONÍVEL"
            textSize = 20f
            setTextColor(0xFF00D4FF.toInt())
            layoutParams = RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.WRAP_CONTENT,
                RelativeLayout.LayoutParams.WRAP_CONTENT
            ).also { lp ->
                lp.addRule(RelativeLayout.CENTER_HORIZONTAL)
                lp.topMargin = dpToPx(60)
            }
        }

        // URL atual
        tvErrorUrl = TextView(this).apply {
            id = View.generateViewId()
            text = DEFAULT_URL
            textSize = 13f
            setTextColor(0xFF7EE8FA.toInt())
            layoutParams = RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.WRAP_CONTENT,
                RelativeLayout.LayoutParams.WRAP_CONTENT
            ).also { lp ->
                lp.addRule(RelativeLayout.BELOW, tvTitle.id)
                lp.addRule(RelativeLayout.CENTER_HORIZONTAL)
                lp.topMargin = dpToPx(12)
            }
        }

        // Botão tentar novamente
        val btnRetry = TextView(this).apply {
            id = View.generateViewId()
            text = "[ TENTAR NOVAMENTE ]"
            textSize = 15f
            setTextColor(0xFF00D4FF.toInt())
            setPadding(dpToPx(24), dpToPx(12), dpToPx(24), dpToPx(12))
            layoutParams = RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.WRAP_CONTENT,
                RelativeLayout.LayoutParams.WRAP_CONTENT
            ).also { lp ->
                lp.addRule(RelativeLayout.BELOW, tvErrorUrl.id)
                lp.addRule(RelativeLayout.CENTER_HORIZONTAL)
                lp.topMargin = dpToPx(32)
            }
            setOnClickListener { loadPanel() }
        }

        // Dica para abrir settings
        val tvHint = TextView(this).apply {
            text = "Toque 5× no canto superior direito para configurar URL"
            textSize = 10f
            setTextColor(0xFF1A6677.toInt())
            layoutParams = RelativeLayout.LayoutParams(
                RelativeLayout.LayoutParams.WRAP_CONTENT,
                RelativeLayout.LayoutParams.WRAP_CONTENT
            ).also { lp ->
                lp.addRule(RelativeLayout.ALIGN_PARENT_BOTTOM)
                lp.addRule(RelativeLayout.CENTER_HORIZONTAL)
                lp.bottomMargin = dpToPx(16)
            }
        }

        layout.addView(tvTitle)
        layout.addView(tvErrorUrl)
        layout.addView(btnRetry)
        layout.addView(tvHint)
        return layout
    }

    private fun dpToPx(dp: Int): Int =
        (dp * resources.displayMetrics.density).toInt()

    private fun hideSystemUI(v: View) {
        v.systemUiVisibility = (
            View.SYSTEM_UI_FLAG_FULLSCREEN or
            View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or
            View.SYSTEM_UI_FLAG_LAYOUT_STABLE
        )
    }

    override fun onBackPressed() = Unit  // modo kiosk — bloqueia "voltar"

    override fun onResume() {
        super.onResume()
        // Recarrega se a URL foi alterada nas settings
        val saved = prefs.getString(PREF_URL, DEFAULT_URL) ?: DEFAULT_URL
        if (errorView.visibility == View.VISIBLE ||
            webView.url?.let { !it.startsWith(saved.substringBefore("?")) } != false
        ) {
            loadPanel()
        }
    }

    companion object {
        const val PREFS = "jarvis_kiosk"
        const val PREF_URL = "panel_url"
        const val DEFAULT_URL = "http://192.168.0.100:8080"
    }
}
