package com.tufenor.video

import android.app.Activity
import android.os.Bundle
import android.webkit.CookieManager
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.Toast
import java.io.File

class InstagramLoginActivity : Activity() {
    private lateinit var webView: WebView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        CookieManager.getInstance().setAcceptCookie(true)
        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.loadsImagesAutomatically = true
            webViewClient = WebViewClient()
            loadUrl("https://www.instagram.com/accounts/login/")
        }
        val finish = Button(this).apply {
            text = "Concluir login e salvar neste aparelho"
            setOnClickListener { saveSession() }
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(webView, LinearLayout.LayoutParams(-1, 0, 1f))
            addView(finish, LinearLayout.LayoutParams(-1, -2))
        })
    }

    private fun saveSession() {
        CookieManager.getInstance().flush()
        val cookieString = CookieManager.getInstance().getCookie("https://www.instagram.com").orEmpty()
        if (!cookieString.contains("sessionid=") && !cookieString.contains("ds_user_id=")) {
            Toast.makeText(this, "Faça login no Instagram antes de concluir.", Toast.LENGTH_LONG).show()
            return
        }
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
        webView.destroy()
        super.onDestroy()
    }
}
