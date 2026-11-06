package com.jarvis.companion.ui.common

import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.jarvis.companion.ui.theme.*

/** Cartão de status com borda cromática — usado na grade de métricas. */
@Composable
fun StatusCard(titulo: String, valor: String, destaque: Color = NucleoAzul) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(Superficie)
            .border(1.dp, Contorno, RoundedCornerShape(12.dp))
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(titulo, style = MaterialTheme.typography.labelMedium, color = destaque)
        Text(valor, style = MaterialTheme.typography.titleMedium, color = Texto)
    }
}

/** Pulso leve no núcleo, parecido com o canvas da PWA — sem gastar GPU. */
@Composable
fun CoreMark(modifier: Modifier = Modifier) {
    val transicao = rememberInfiniteTransition(label = "nucleo")
    val pulso by transicao.animateFloat(
        initialValue = 0.85f, targetValue = 1f,
        animationSpec = infiniteRepeatable(
            tween(1800, easing = FastOutSlowInEasing), RepeatMode.Reverse,
        ),
        label = "pulso",
    )
    Box(modifier = modifier.size(72.dp), contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) {
            drawCircle(
                brush = Brush.radialGradient(
                    colors = listOf(NucleoMagenta.copy(alpha = 0.6f * pulso), Color.Transparent),
                ),
                radius = size.minDimension / 2f,
            )
            drawCircle(color = NucleoAzul, radius = size.minDimension / 6f * pulso)
        }
    }
}

@Composable
fun StatusChip(texto: String, cor: Color) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(50))
            .background(cor.copy(alpha = 0.12f))
            .border(1.dp, cor.copy(alpha = 0.6f), RoundedCornerShape(50))
            .padding(horizontal = 12.dp, vertical = 4.dp)
    ) {
        Text(texto, style = MaterialTheme.typography.labelLarge, color = cor)
    }
}
