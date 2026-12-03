package com.jarvis.kiosk

import android.animation.ValueAnimator
import android.content.Context
import android.graphics.*
import android.util.AttributeSet
import android.view.View
import android.view.animation.LinearInterpolator
import kotlin.math.*

/**
 * Animação de entrada estilo HUD do Homem de Ferro.
 * Compatible com API 17 (sem hardware-layer tricks de API 18+).
 */
class JarvisHudView @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null
) : View(context, attrs) {

    // Cores JARVIS (estilo arco reator / HUD ciano)
    private val colorPrimary = Color.parseColor("#00D4FF")
    private val colorAccent  = Color.parseColor("#7EE8FA")
    private val colorDim     = Color.parseColor("#1A6677")
    private val colorBg      = Color.BLACK

    // Progresso global da animação: 0.0 → 1.0
    private var progress = 0f

    // Arco externo gira; arco interno gira ao contrário
    private var outerAngle = -90f
    private var innerAngle = 0f

    // Linha de scan (Y normalizado 0→1)
    private var scanY = 0f

    // Opacidade do texto "J.A.R.V.I.S."
    private var textAlpha = 0

    private val paintArc = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = 3f
        strokeCap = Paint.Cap.ROUND
    }
    private val paintSolid = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
    }
    private val paintText = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = colorAccent
        textAlign = Paint.Align.CENTER
        isFakeBoldText = true
    }
    private val paintScan = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = 1.5f
    }

    private val oval = RectF()

    // Animator principal: 3 segundos de intro
    private val animator = ValueAnimator.ofFloat(0f, 1f).apply {
        duration = 3000L
        interpolator = LinearInterpolator()
        addUpdateListener { va ->
            progress = va.animatedFraction
            outerAngle = -90f + progress * 720f       // 2 voltas
            innerAngle = 0f - progress * 540f         // 1.5 voltas contrário
            scanY = (progress * 4f) % 1f              // 4 passes de scan
            textAlpha = if (progress > 0.65f) {
                ((progress - 0.65f) / 0.35f * 255f).toInt().coerceIn(0, 255)
            } else 0
            invalidate()
        }
    }

    var onAnimationEnd: (() -> Unit)? = null

    fun startAnimation() {
        animator.addListener(object : android.animation.AnimatorListenerAdapter() {
            override fun onAnimationEnd(animation: android.animation.Animator) {
                onAnimationEnd?.invoke()
            }
        })
        animator.start()
    }

    override fun onDraw(canvas: Canvas) {
        val cx = width / 2f
        val cy = height / 2f
        val base = min(width, height) / 2f * 0.85f

        // Fundo preto
        canvas.drawColor(colorBg)

        if (progress < 0.03f) return  // aguarda primeiro frame

        val fade = min(progress / 0.1f, 1f)  // fade-in rápido dos elementos

        // Grade HUD de fundo (linhas sutis)
        drawGrid(canvas, cx, cy, fade)

        // Círculo central (ponto de origem)
        paintSolid.color = Color.argb((fade * 180).toInt(), 0, 212, 255)
        canvas.drawCircle(cx, cy, base * 0.04f * min(progress / 0.05f, 1f), paintSolid)

        // Círculos concêntricos estáticos
        val rings = intArrayOf(100, 60, 35, 18)
        rings.forEachIndexed { i, pct ->
            val r = base * pct / 100f
            val a = (fade * (200 - i * 30)).toInt().coerceIn(0, 255)
            paintArc.color = Color.argb(a, 0, 100 + i * 30, 180 + i * 15)
            paintArc.strokeWidth = if (i == 0) 2f else 1.5f
            oval.set(cx - r, cy - r, cx + r, cy + r)
            canvas.drawOval(oval, paintArc)
        }

        // Arcos rotativos externos
        val r1 = base * 0.95f
        oval.set(cx - r1, cy - r1, cx + r1, cy + r1)
        paintArc.color = Color.argb((fade * 220).toInt(), 0, 212, 255)
        paintArc.strokeWidth = 4f
        canvas.drawArc(oval, outerAngle, 110f, false, paintArc)
        canvas.drawArc(oval, outerAngle + 180f, 60f, false, paintArc)

        val r2 = base * 0.75f
        oval.set(cx - r2, cy - r2, cx + r2, cy + r2)
        paintArc.color = Color.argb((fade * 180).toInt(), 126, 232, 250)
        paintArc.strokeWidth = 2.5f
        canvas.drawArc(oval, innerAngle, 80f, false, paintArc)
        canvas.drawArc(oval, innerAngle + 180f, 50f, false, paintArc)

        // Linha de scan horizontal
        if (progress in 0.1f..0.9f) {
            val sy = cy - base + scanY * base * 2f
            val scanAlpha = (sin(progress * Math.PI).toFloat() * 180).toInt().coerceIn(0, 255)
            paintScan.color = Color.argb(scanAlpha, 0, 212, 255)
            canvas.drawLine(cx - base, sy, cx + base, sy, paintScan)
            // Brilho abaixo da linha de scan
            paintScan.color = Color.argb(scanAlpha / 4, 0, 212, 255)
            canvas.drawLine(cx - base, sy + 3f, cx + base, sy + 3f, paintScan)
        }

        // Texto "J.A.R.V.I.S."
        if (textAlpha > 0) {
            val tSize = base * 0.22f
            paintText.textSize = tSize
            paintText.alpha = textAlpha
            canvas.drawText("J.A.R.V.I.S.", cx, cy + base * 0.55f, paintText)

            // Sub-texto
            paintText.textSize = tSize * 0.28f
            paintText.alpha = textAlpha / 2
            canvas.drawText("INICIANDO SISTEMA", cx, cy + base * 0.70f, paintText)
        }

        // Marcadores nos 4 cantos do círculo externo (tick marks)
        for (deg in 0..359 step 15) {
            val rad = Math.toRadians(deg.toDouble())
            val inner = base * 0.90f
            val outer2 = base * (if (deg % 90 == 0) 1.05f else 0.97f)
            val x1 = cx + cos(rad).toFloat() * inner
            val y1 = cy + sin(rad).toFloat() * inner
            val x2 = cx + cos(rad).toFloat() * outer2
            val y2 = cy + sin(rad).toFloat() * outer2
            paintArc.color = Color.argb((fade * 150).toInt(), 0, 212, 255)
            paintArc.strokeWidth = if (deg % 90 == 0) 3f else 1f
            canvas.drawLine(x1, y1, x2, y2, paintArc)
        }
    }

    private fun drawGrid(canvas: Canvas, cx: Float, cy: Float, fade: Float) {
        val gridPaint = Paint().apply {
            color = Color.argb((fade * 20).toInt(), 0, 212, 255)
            strokeWidth = 0.5f
            style = Paint.Style.STROKE
        }
        val step = 40f
        var x = cx % step
        while (x < width) {
            canvas.drawLine(x, 0f, x, height.toFloat(), gridPaint)
            x += step
        }
        var y = cy % step
        while (y < height) {
            canvas.drawLine(0f, y, width.toFloat(), y, gridPaint)
            y += step
        }
    }
}
