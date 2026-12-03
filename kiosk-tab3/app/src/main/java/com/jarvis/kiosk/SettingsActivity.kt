package com.jarvis.kiosk

import android.app.Activity
import android.content.SharedPreferences
import android.os.Bundle
import android.view.WindowManager
import android.widget.*

class SettingsActivity : Activity() {

    private lateinit var prefs: SharedPreferences

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        window.addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN)

        prefs = getSharedPreferences(KioskActivity.PREFS, MODE_PRIVATE)

        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(0xFF000000.toInt())
            setPadding(dp(32), dp(32), dp(32), dp(32))
        }

        val tvTitle = TextView(this).apply {
            text = "JARVIS KIOSK — CONFIGURAÇÕES"
            textSize = 18f
            setTextColor(0xFF00D4FF.toInt())
        }

        val tvLabel = TextView(this).apply {
            text = "URL do painel JARVIS OS"
            textSize = 13f
            setTextColor(0xFF7EE8FA.toInt())
            setPadding(0, dp(24), 0, dp(8))
        }

        val etUrl = EditText(this).apply {
            setText(prefs.getString(KioskActivity.PREF_URL, KioskActivity.DEFAULT_URL))
            setTextColor(0xFFFFFFFF.toInt())
            setHintTextColor(0xFF444444.toInt())
            hint = "http://192.168.0.X:8080"
            textSize = 15f
            setBackgroundColor(0xFF111111.toInt())
            setPadding(dp(12), dp(10), dp(12), dp(10))
        }

        val tvNote = TextView(this).apply {
            text = "Exemplo: http://192.168.0.5:8080\nUse o IP local do PC onde o JARVIS está rodando."
            textSize = 11f
            setTextColor(0xFF1A6677.toInt())
            setPadding(0, dp(8), 0, 0)
        }

        val btnSave = Button(this).apply {
            text = "SALVAR E VOLTAR"
            setTextColor(0xFF000000.toInt())
            setBackgroundColor(0xFF00D4FF.toInt())
            setPadding(dp(16), dp(10), dp(16), dp(10))
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).also { it.topMargin = dp(24) }
            setOnClickListener {
                val url = etUrl.text.toString().trim()
                if (url.startsWith("http://") || url.startsWith("https://")) {
                    prefs.edit().putString(KioskActivity.PREF_URL, url).apply()
                    Toast.makeText(this@SettingsActivity, "URL salva", Toast.LENGTH_SHORT).show()
                    finish()
                } else {
                    Toast.makeText(
                        this@SettingsActivity,
                        "URL inválida — comece com http://",
                        Toast.LENGTH_LONG
                    ).show()
                }
            }
        }

        val btnCancel = Button(this).apply {
            text = "CANCELAR"
            setTextColor(0xFF7EE8FA.toInt())
            setBackgroundColor(0xFF111111.toInt())
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).also { it.topMargin = dp(12) }
            setOnClickListener { finish() }
        }

        layout.addView(tvTitle)
        layout.addView(tvLabel)
        layout.addView(etUrl)
        layout.addView(tvNote)
        layout.addView(btnSave)
        layout.addView(btnCancel)

        setContentView(layout)
    }

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
}
