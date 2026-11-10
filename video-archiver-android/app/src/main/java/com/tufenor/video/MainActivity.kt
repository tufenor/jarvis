package com.tufenor.video

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.Checkbox
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import com.yausername.youtubedl_android.YoutubeDLException
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.mapper.VideoInfo
import java.io.File
import androidx.core.content.FileProvider

class MainActivity : ComponentActivity() {
    private var incomingUrl: String = ""
    private val chooseVideo = registerForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) shareVideo(uri, currentCaption)
    }
    private var currentCaption: String = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        incomingUrl = intent?.getStringExtra(Intent.EXTRA_TEXT).orEmpty()
        try {
            YoutubeDL.getInstance().init(this)
            FFmpeg.getInstance().init(this)
        } catch (_: YoutubeDLException) { }
        setContent { VideoApp(initialUrl = incomingUrl) }
    }

    private fun shareVideo(uri: Uri, caption: String) {
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "video/*"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_TEXT, caption)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            clipData = android.content.ClipData.newRawUri("video", uri)
        }
        startActivity(Intent.createChooser(send, "Publicar vídeo em..."))
    }

    @androidx.compose.runtime.Composable
    private fun VideoApp(initialUrl: String) {
        var url by remember { mutableStateOf(initialUrl) }
        var rights by remember { mutableStateOf(false) }
        var status by remember { mutableStateOf("Cole um link público ou compartilhe para este app.") }
        var caption by remember { mutableStateOf("") }
        var limit by remember { mutableStateOf("50") }
        var title by remember { mutableStateOf("") }
        var downloading by remember { mutableStateOf(false) }
        val scroll = rememberScrollState()

        MaterialTheme(colorScheme = darkColorScheme(
            primary = androidx.compose.ui.graphics.Color(0xFF7BD7D0),
            onPrimary = androidx.compose.ui.graphics.Color(0xFF071012),
            background = androidx.compose.ui.graphics.Color(0xFF0B0D10),
            surface = androidx.compose.ui.graphics.Color(0xFF13181D),
            onBackground = androidx.compose.ui.graphics.Color(0xFFEEF2F3),
            onSurface = androidx.compose.ui.graphics.Color(0xFFEEF2F3)
        )) {
        Surface(color = androidx.compose.ui.graphics.Color(0xFF0B0D10), modifier = Modifier.fillMaxSize()) {
            Column(Modifier.padding(20.dp).verticalScroll(scroll), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("Tufenor Video", style = MaterialTheme.typography.headlineMedium, color = androidx.compose.ui.graphics.Color(0xFF7BD7D0))
                Text("Arquive conteúdo próprio ou autorizado", color = androidx.compose.ui.graphics.Color(0xFFB9C4CA))
                OutlinedTextField(value = url, onValueChange = { url = it }, modifier = Modifier.fillMaxWidth(), label = { Text("URL de vídeo, canal ou perfil") })
                OutlinedTextField(value = caption, onValueChange = { caption = it; currentCaption = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Legenda para publicar") }, minLines = 3)
                OutlinedTextField(value = limit, onValueChange = { value -> if (value.all { it.isDigit() }) limit = value }, modifier = Modifier.fillMaxWidth(), label = { Text("Limite do lote (0 = todos disponíveis)") })
                Row { Checkbox(checked = rights, onCheckedChange = { rights = it }); Text("Tenho autorização para salvar este conteúdo", modifier = Modifier.padding(top = 12.dp)) }
                Button(enabled = !downloading, onClick = {
                    downloading = true
                    status = "Atualizando o mecanismo yt-dlp..."
                    lifecycleScope.launch(Dispatchers.IO) {
                        try {
                            YoutubeDL.getInstance().updateYoutubeDL(this@MainActivity, YoutubeDL.UpdateChannel.STABLE)
                            withContext(Dispatchers.Main) {
                                status = "Mecanismo atualizado. Tente o download novamente."
                                downloading = false
                            }
                        } catch (e: Exception) {
                            withContext(Dispatchers.Main) {
                                status = "Não foi possível atualizar o mecanismo: ${e.message ?: e.javaClass.simpleName}"
                                downloading = false
                            }
                        }
                    }
                }, modifier = Modifier.fillMaxWidth()) { Text("Atualizar mecanismo de sites") }
                Button(enabled = url.isNotBlank() && !downloading, onClick = {
                    if (!rights) { status = "Confirme a autorização antes de continuar."; return@Button }
                    downloading = true; status = "Analisando e preparando a fila..."
                    lifecycleScope.launch(Dispatchers.IO) {
                        try {
                            val info: VideoInfo = YoutubeDL.getInstance().getInfo(url.trim())
                            title = info.title ?: "Coleção detectada"
                            val batchLimit = limit.toIntOrNull() ?: 50
                            if (batchLimit < 0) throw IllegalArgumentException("O limite deve ser 0 ou maior")
                            val dir = File(getExternalFilesDir(null), "videos")
                            dir.mkdirs()
                            val archive = File(getExternalFilesDir(null), "video-history.txt")
                            val request = YoutubeDLRequest(url.trim())
                            request.addOption("--yes-playlist")
                            request.addOption("--continue")
                            request.addOption("--download-archive", archive.absolutePath)
                            request.addOption("-f", "bv*+ba/b")
                            request.addOption("--merge-output-format", "mp4")
                            if (batchLimit > 0) request.addOption("--playlist-end", batchLimit.toString())
                            request.addOption("-o", "${dir.absolutePath}/%(uploader|sem_autor)s/%(upload_date|sem_data)s - %(title).180B [%(id)s].%(ext)s")
                            YoutubeDL.getInstance().execute(request, "tufenor-video") { progress, eta, _ ->
                                runOnUiThread { status = "Baixando: ${progress.toInt()}% · ETA ${eta}s" }
                            }
                            withContext(Dispatchers.Main) { status = "Concluído: $dir"; downloading = false }
                        } catch (e: Exception) {
                            withContext(Dispatchers.Main) { status = "Não foi possível baixar: ${e.message ?: e.javaClass.simpleName}"; downloading = false }
                        }
                    }
                }) { Text(if (downloading) "Baixando..." else "Analisar e baixar") }
                Button(onClick = { currentCaption = caption; chooseVideo.launch("video/*") }, modifier = Modifier.fillMaxWidth()) {
                    Text("Escolher vídeo e publicar")
                }
                Text("O Android abrirá o aplicativo da rede social. Você revisa a legenda e confirma a publicação por lá.", color = androidx.compose.ui.graphics.Color(0xFF88949B))
                if (title.isNotBlank()) Card(Modifier.fillMaxWidth()) { Text(title, Modifier.padding(16.dp)) }
                Spacer(Modifier.height(8.dp))
                Text(status, color = androidx.compose.ui.graphics.Color(0xFFB9C4CA))
                Text("O app baixa a melhor combinação disponível. Perfil inteiro depende de a plataforma fornecer uma lista pública.", color = androidx.compose.ui.graphics.Color(0xFF88949B))
            }
        }
        }
    }
}
