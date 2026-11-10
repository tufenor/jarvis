package com.tufenor.video

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.webkit.CookieManager
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import java.io.File

class InstagramLoginActivity : Activity() {
    private lateinit var webView: WebView
    private val handler = Handler(Looper.getMainLooper())
    private var saved = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        CookieManager.getInstance().setAcceptCookie(true)
        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.loadsImagesAutomatically = true
            webViewClient = object : WebViewClient() {
                override fun onPageFinished(view: WebView?, url: String?) {
                    super.onPageFinished(view, url)
                    handler.postDelayed({ if (!saved && hasSession()) saveSession() }, 1200)
                }
            }
            loadUrl("https://www.instagram.com/accounts/login/")
        }
        val finish = Button(this).apply {
            text = "Concluir login e voltar ao app"
            setTextColor(Color.BLACK)
            setBackgroundColor(Color.rgb(123, 215, 208))
            isAllCaps = false
            setOnClickListener { saveSession() }
        }
        val hint = TextView(this).apply {
            text = "Entre no Instagram. O app volta automaticamente quando a sessão for detectada."
            setTextColor(Color.WHITE)
            setPadding(24, 18, 24, 18)
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(11, 13, 16))
            addView(hint, LinearLayout.LayoutParams(-1, -2))
            addView(finish, LinearLayout.LayoutParams(-1, -2))
            addView(webView, LinearLayout.LayoutParams(-1, 0, 1f))
        })
    }

    private fun hasSession(): Boolean {
        val cookies = CookieManager.getInstance().getCookie("https://www.instagram.com").orEmpty()
        return cookies.contains("sessionid=") || cookies.contains("ds_user_id=")
    }

    private fun saveSession() {
        if (saved) return
        CookieManager.getInstance().flush()
        val cookieString = CookieManager.getInstance().getCookie("https://www.instagram.com").orEmpty()
        if (!hasSession()) {
            Toast.makeText(this, "Faça login no Instagram antes de concluir.", Toast.LENGTH_LONG).show()
            return
        }
        saved = true
        val netscape = buildString {
            append("# Netscape HTTP Cookie File\n")
            cookieString.split(';').map { it.trim() }.filter { it.contains('=') }.forEach { pair ->
                val separator = pair.indexOf('=')
                val name = pair.substring(0, separator).trim()
                val value = pair.substring(separator + 1).trim()
                append(".instagram.com\tTRUE\t/\tTRUE\t0\t$name\t$value\n")
            }
        }
        File(filesDir, "instagram-cookies.txt").writeText(netscape)
        setResult(RESULT_OK)
        finish()
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        webView.destroy()
        super.onDestroy()
    }
}
