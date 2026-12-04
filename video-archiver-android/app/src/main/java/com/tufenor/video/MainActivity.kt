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
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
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
import org.json.JSONArray
import org.json.JSONObject
import android.widget.Toast
import android.webkit.CookieManager
import android.Manifest
import android.os.Build
import androidx.work.Data
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import java.util.concurrent.TimeUnit

private data class PreviewItem(val key: String, val title: String, val url: String)

private fun normalizeInput(raw: String): String {
    val value = raw.trim()
    return try {
        val parsed = Uri.parse(value)
        if (parsed.host?.contains("instagram.com", ignoreCase = true) == true) {
            parsed.buildUpon().clearQuery().fragment(null).build().toString()
        } else value
    } catch (_: Exception) {
        value
    }
}

private fun explainDownloadError(message: String, url: String): String {
    if (url.contains("instagram.com", ignoreCase = true) &&
        message.contains("Unable to extract data", ignoreCase = true)) {
        return "O Instagram bloqueou a leitura deste perfil. O extrator atual do yt-dlp também registra falha em perfis públicos. Tente um link direto de Reel/vídeo público; perfil privado ou lista de perfil pode exigir login e não é garantido."
    }
    return message
}

private fun isInstagramProfile(url: String): Boolean {
    val parsed = Uri.parse(url)
    val host = parsed.host.orEmpty().lowercase()
    val parts = parsed.pathSegments.filter { it.isNotBlank() }
    return host.endsWith("instagram.com") && parts.size == 1 && parts[0] !in setOf("accounts", "explore", "direct")
}

class MainActivity : ComponentActivity() {
    private var incomingUrl: String = ""
    private val exportStatus = mutableStateOf("")
    private val exporting = mutableStateOf(false)
    private val exportCampaign = registerForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri ->
        if (uri != null && !exporting.value) {
            exporting.value = true
            exportStatus.value = "Exportando a fila na ordem salva..."
            lifecycleScope.launch {
                try {
                    val count = withContext(Dispatchers.IO) { CampaignPcExport.export(this@MainActivity, uri) }
                    exportStatus.value = "Fila exportada: $count vídeo(s). Envie o ZIP ao PC."
                } catch (cancel: kotlinx.coroutines.CancellationException) {
                    throw cancel
                } catch (e: Exception) {
                    exportStatus.value = e.message ?: "Não foi possível concluir a exportação."
                } finally {
                    exporting.value = false
                }
            }
        }
    }
    private val cookiesImported = mutableStateOf(false)
    private val loginInstagram = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        cookiesImported.value = File(filesDir, "instagram-cookies.txt").isFile
    }
    private val profileUrls = mutableStateOf(listOf<String>())
    private val profileScan = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        profileUrls.value = result.data?.getStringArrayListExtra("urls").orEmpty()
    }
    private val chooseCookies = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@registerForActivityResult
        try {
            val target = File(filesDir, "instagram-cookies.txt")
            val bytes = contentResolver.openInputStream(uri)?.use { input -> input.readBytes() }
                ?: throw IllegalStateException("Não foi possível ler o arquivo selecionado.")
            if (bytes.size > 10 * 1024 * 1024) throw IllegalArgumentException("Arquivo muito grande.")
            val header = bytes.toString(Charsets.UTF_8).take(4096)
            if (!header.contains("# Netscape HTTP Cookie File") && !header.contains("# HTTP Cookie File")) {
                throw IllegalArgumentException("Selecione um cookies.txt Netscape. Arquivos XML do Android não servem para login.")
            }
            target.writeBytes(bytes)
            cookiesImported.value = true
            Toast.makeText(this, "Sessão importada somente neste aparelho.", Toast.LENGTH_LONG).show()
        } catch (e: Exception) {
            Toast.makeText(this, "Falha ao importar cookies: ${e.message ?: "arquivo inválido"}", Toast.LENGTH_LONG).show()
        }
    }
    private val chooseVideo = registerForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) shareMedia(uri, currentCaption, "video/*")
    }
    private val choosePhoto = registerForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) shareMedia(uri, currentCaption, "image/*")
    }
    private val driveHelper by lazy { DriveHelper(this) }
    private val driveFolderName = mutableStateOf<String?>(null)
    private val chooseDriveFolder = registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri != null) {
            driveHelper.saveFolderUri(uri)
            driveFolderName.value = driveHelper.getFolderName()
        }
    }
    private val requestNotifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (!granted && Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            Toast.makeText(this, "Permita notificações para receber os vídeos no horário agendado.", Toast.LENGTH_LONG).show()
        }
    }
    private var currentCaption: String = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        incomingUrl = intent?.getStringExtra(Intent.EXTRA_TEXT).orEmpty()
        try {
            YoutubeDL.getInstance().init(this)
            FFmpeg.getInstance().init(this)
        } catch (_: YoutubeDLException) { }
        cookiesImported.value = File(filesDir, "instagram-cookies.txt").isFile
        driveFolderName.value = driveHelper.getFolderName()
        if (driveFolderName.value == null && driveHelper.isConnected()) driveHelper.clearFolder()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
        setContent { VideoApp(initialUrl = incomingUrl) }
        openScheduledItem(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        openScheduledItem(intent)
    }

    private fun openScheduledItem(intent: Intent?) {
        if (intent?.action != "com.tufenor.video.OPEN_CAMPAIGN_ITEM") return
        val filePath = intent.getStringExtra("campaign_file") ?: return
        val file = File(filePath)
        if (!file.isFile) {
            Toast.makeText(this, "O vídeo agendado não está mais disponível.", Toast.LENGTH_LONG).show()
            return
        }
        val uri = FileProvider.getUriForFile(this, "com.tufenor.video.files", file)
        val caption = intent.getStringExtra("campaign_caption").orEmpty()
        shareMedia(uri, caption)
    }

    private fun addCookies(request: YoutubeDLRequest) {
        val cookies = File(filesDir, "instagram-cookies.txt")
        if (cookies.isFile && cookies.length() > 0) request.addOption("--cookies", cookies.absolutePath)
    }

    private fun removeCookies() {
        File(filesDir, "instagram-cookies.txt").delete()
        CookieManager.getInstance().removeAllCookies(null)
        CookieManager.getInstance().flush()
        cookiesImported.value = false
    }

    private fun shareMedia(uri: Uri, caption: String, mimeType: String = "video/*") {
        val send = Intent(Intent.ACTION_SEND).apply {
            type = mimeType
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_TEXT, caption)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            clipData = android.content.ClipData.newRawUri("media", uri)
        }
        startActivity(Intent.createChooser(send, "Publicar em..."))
    }

    private fun scheduleDownloadedCampaign(caption: String): Int {
        val dir = File(getExternalFilesDir(null), "videos")
        val files = dir.walkTopDown().filter { it.isFile && it.extension.lowercase() == "mp4" }.toList()
        if (files.isEmpty()) return 0
        val videos = files.mapIndexed { index, file ->
            CampaignVideo(
                id = "local-${file.lastModified()}-$index",
                filePath = file.absolutePath,
                fileName = file.name,
                caption = caption,
                networks = setOf("instagram", "facebook", "tiktok", "youtube"),
                preWatched = true
            )
        }
        val planned = CampaignScheduler.plan(videos, System.currentTimeMillis())
        CampaignStore.save(this, planned)
        val workManager = WorkManager.getInstance(this)
        planned.forEach { item ->
            val delay = (item.scheduledAtMillis - System.currentTimeMillis()).coerceAtLeast(0L)
            val data = Data.Builder()
                .putString("filePath", item.video.filePath)
                .putString("caption", item.video.caption)
                .build()
            val work = OneTimeWorkRequestBuilder<CampaignWorker>()
                .setInitialDelay(delay, TimeUnit.MILLISECONDS)
                .setInputData(data)
                .addTag("campaign:${item.video.id}")
                .build()
            workManager.enqueue(work)
        }
        return planned.size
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
        var preview by remember { mutableStateOf(listOf<PreviewItem>()) }
        var selectedKeys by remember { mutableStateOf(setOf<String>()) }
        val collectedProfileUrls by profileUrls
        val scroll = rememberScrollState()
        val keyboardController = LocalSoftwareKeyboardController.current
        val focusManager = LocalFocusManager.current

        LaunchedEffect(collectedProfileUrls) {
            if (collectedProfileUrls.isNotEmpty()) {
                preview = collectedProfileUrls.mapIndexed { index, item -> PreviewItem(item, "Vídeo ${index + 1}", item) }
                selectedKeys = preview.map { it.key }.toSet()
                title = "${preview.size} vídeos encontrados no perfil"
                status = "Selecione os vídeos e toque em Baixar selecionados."
            }
        }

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
                Text("Frequency Post", style = MaterialTheme.typography.headlineMedium, color = androidx.compose.ui.graphics.Color(0xFF7BD7D0))
                Text("Arquive conteúdo próprio ou autorizado", color = androidx.compose.ui.graphics.Color(0xFFB9C4CA))
                OutlinedTextField(value = url, onValueChange = { url = it }, modifier = Modifier.fillMaxWidth(), label = { Text("URL de vídeo, canal ou perfil") })
                OutlinedTextField(value = caption, onValueChange = { caption = it; currentCaption = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Legenda para publicar") }, minLines = 3)
                OutlinedTextField(value = limit, onValueChange = { value -> if (value.all { it.isDigit() }) limit = value }, modifier = Modifier.fillMaxWidth(), label = { Text("Limite do lote (0 = todos disponíveis)") })
                Row { Checkbox(checked = rights, onCheckedChange = { rights = it }); Text("Tenho autorização para salvar este conteúdo", modifier = Modifier.padding(top = 12.dp)) }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { loginInstagram.launch(Intent(this@MainActivity, InstagramLoginActivity::class.java)) }) {
                        Text(if (cookiesImported.value) "Instagram conectado" else "Entrar no Instagram")
                    }
                    if (cookiesImported.value) {
                        Button(onClick = { removeCookies(); status = "Sessão local removida." }) { Text("Remover sessão") }
                    }
                }
                androidx.compose.material3.TextButton(onClick = { chooseCookies.launch(arrayOf("text/*", "application/octet-stream")) }) {
                    Text("Importar cookies.txt manualmente (avançado)")
                }
                Text("Entre uma vez no Instagram; depois cole apenas o URL. A sessão fica somente neste aparelho.", color = androidx.compose.ui.graphics.Color(0xFF88949B))
                Button(enabled = !downloading, onClick = {
                    keyboardController?.hide()
                    focusManager.clearFocus()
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
                    keyboardController?.hide()
                    focusManager.clearFocus()
                    if (!rights) { status = "Confirme a autorização antes de continuar."; return@Button }
                    downloading = true; status = "Analisando a coleção..."; preview = emptyList(); selectedKeys = emptySet()
                    val cleanUrl = normalizeInput(url)
                    if (isInstagramProfile(cleanUrl)) {
                        downloading = false
                        status = "Lendo o perfil autenticado..."
                        profileScan.launch(Intent(this@MainActivity, InstagramProfileActivity::class.java).apply {
                            putExtra("url", cleanUrl)
                            putExtra("limit", limit.toIntOrNull()?.coerceAtLeast(1) ?: 50)
                        })
                        return@Button
                    }
                    lifecycleScope.launch(Dispatchers.IO) {
                        try {
                            val batchLimit = limit.toIntOrNull() ?: 50
                            if (batchLimit < 0) throw IllegalArgumentException("O limite deve ser 0 ou maior")
                            val request = YoutubeDLRequest(cleanUrl)
                            addCookies(request)
                            request.addOption("--flat-playlist")
                            request.addOption("--dump-single-json")
                            request.addOption("--skip-download")
                            request.addOption("--no-warnings")
                            if (batchLimit > 0) request.addOption("--playlist-end", batchLimit.toString())
                            val response = YoutubeDL.getInstance().execute(request, "tufenor-preview")
                            if (response.exitCode != 0) throw IllegalStateException(response.err.ifBlank { "O site não forneceu uma lista utilizável." })
                            val root = JSONObject(response.out.trim())
                            val entries = root.optJSONArray("entries")
                            val parsed = ArrayList<PreviewItem>()
                            if (entries != null) {
                                for (i in 0 until entries.length()) {
                                    val item = entries.optJSONObject(i) ?: continue
                                    val id = item.optString("id", "item-$i")
                                    val itemUrl = item.optString("webpage_url").ifBlank { item.optString("url") }
                                    if (itemUrl.isNotBlank()) parsed += PreviewItem(id, item.optString("title", id), itemUrl)
                                }
                            } else {
                                val id = root.optString("id", "video")
                                val itemUrl = root.optString("webpage_url").ifBlank { cleanUrl }
                                parsed += PreviewItem(id, root.optString("title", "Vídeo"), itemUrl)
                            }
                            withContext(Dispatchers.Main) {
                                title = if (parsed.size == 1) parsed.first().title else "${parsed.size} itens encontrados"
                                preview = parsed
                                selectedKeys = parsed.map { it.key }.toSet()
                                status = if (parsed.isEmpty()) "Nenhum vídeo foi encontrado." else "Selecione os vídeos e toque em Baixar selecionados."
                                downloading = false
                            }
                        } catch (e: Exception) {
                            withContext(Dispatchers.Main) { status = explainDownloadError(e.message ?: e.javaClass.simpleName, normalizeInput(url)); downloading = false }
                        }
                    }
                }) { Text(if (downloading) "Analisando..." else "Analisar vídeos") }
                if (preview.isNotEmpty()) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = { selectedKeys = preview.map { it.key }.toSet() }) { Text("Selecionar todos") }
                        Button(onClick = { selectedKeys = emptySet() }) { Text("Limpar") }
                    }
                    preview.forEach { item ->
                        Row(Modifier.fillMaxWidth()) {
                            Checkbox(checked = item.key in selectedKeys, onCheckedChange = { checked ->
                                selectedKeys = if (checked) selectedKeys + item.key else selectedKeys - item.key
                            })
                            Text(item.title, Modifier.padding(top = 12.dp))
                        }
                    }
                    Button(enabled = selectedKeys.isNotEmpty() && !downloading, onClick = {
                        keyboardController?.hide(); focusManager.clearFocus(); downloading = true
                        status = "Preparando ${selectedKeys.size} download(s)..."
                        lifecycleScope.launch(Dispatchers.IO) {
                            try {
                                val dir = File(getExternalFilesDir(null), "videos"); dir.mkdirs()
                                val startTime = System.currentTimeMillis()
                                val archive = File(getExternalFilesDir(null), "video-history.txt")
                                val itens = preview.filter { it.key in selectedKeys }
                                itens.forEachIndexed { index, item ->
                                    val request = YoutubeDLRequest(item.url)
                                    addCookies(request)
                                    request.addOption("--continue")
                                    request.addOption("--no-warnings")
                                    request.addOption("--download-archive", archive.absolutePath)
                                    request.addOption("-f", "bv*+ba/b")
                                    request.addOption("--merge-output-format", "mp4")
                                    request.addOption("-o", "${dir.absolutePath}/%(uploader|sem_autor)s/%(upload_date|sem_data)s - %(title).180B [%(id)s].%(ext)s")
                                    YoutubeDL.getInstance().execute(request, "tufenor-video-$index") { progress, eta, _ ->
                                        runOnUiThread { status = "${index + 1}/${itens.size}: ${progress.toInt()}% · ETA ${eta}s" }
                                    }
                                }
                                var driveMsg = ""
                                if (driveHelper.isConnected()) {
                                    val copied = dir.walkTopDown()
                                        .filter { it.isFile && it.extension.lowercase() in setOf("mp4","webm") && it.lastModified() >= startTime }
                                        .count { driveHelper.copyToDriveFolder(it) }
                                    if (copied > 0) driveMsg = " · $copied→Drive"
                                }
                                withContext(Dispatchers.Main) { status = "Concluído: ${itens.size} vídeo(s)$driveMsg"; downloading = false }
                            } catch (e: Exception) {
                                withContext(Dispatchers.Main) { status = "Não foi possível baixar: ${e.message ?: e.javaClass.simpleName}"; downloading = false }
                            }
                        }
                    }, modifier = Modifier.fillMaxWidth()) { Text("Baixar selecionados (${selectedKeys.size})") }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { currentCaption = caption; chooseVideo.launch("video/*") }, modifier = Modifier.weight(1f)) {
                        Text("Escolher vídeo")
                    }
                    Button(onClick = { currentCaption = caption; choosePhoto.launch("image/*") }, modifier = Modifier.weight(1f)) {
                        Text("Escolher foto")
                    }
                }
                val linkedDriveName by driveFolderName
                androidx.compose.material3.Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("Pasta do Drive", style = MaterialTheme.typography.labelLarge, color = androidx.compose.ui.graphics.Color(0xFF7BD7D0))
                        if (linkedDriveName != null) {
                            Text("Vinculada: $linkedDriveName", color = androidx.compose.ui.graphics.Color(0xFF88949B), style = MaterialTheme.typography.bodySmall)
                        } else {
                            Text("Não vinculada — vídeos ficam só no aparelho", color = androidx.compose.ui.graphics.Color(0xFF88949B), style = MaterialTheme.typography.bodySmall)
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(onClick = { chooseDriveFolder.launch(driveHelper.getFolderUri()) }, modifier = Modifier.weight(1f)) {
                                Text(if (linkedDriveName != null) "Mudar pasta" else "Vincular Drive")
                            }
                            if (linkedDriveName != null) {
                                Button(onClick = { driveHelper.clearFolder(); driveFolderName.value = null }, modifier = Modifier.weight(1f)) {
                                    Text("Desvincular")
                                }
                            }
                        }
                    }
                }
                Button(modifier = Modifier.fillMaxWidth(), enabled = !exporting.value, onClick = { exportCampaign.launch("FrequencyPost-fila.zip") }) {
                    Text("Exportar fila para o PC")
                }
                if (exportStatus.value.isNotBlank()) Text(exportStatus.value)
                Button(enabled = !downloading, onClick = {
                    val count = scheduleDownloadedCampaign(caption)
                    status = if (count == 0) {
                        "Nenhum MP4 baixado. Baixe os vídeos antes de criar a campanha."
                    } else {
                        "Campanha confirmada: $count vídeo(s) agendados a cada 60 minutos. O app notificará no horário."
                    }
                }, modifier = Modifier.fillMaxWidth()) {
                    Text("Confirmar campanha dos vídeos baixados")
                }
                Text("O Android abrirá o aplicativo da rede social. Você revisa a legenda e confirma a publicação por lá.", color = androidx.compose.ui.graphics.Color(0xFF88949B))
                if (title.isNotBlank()) Card(Modifier.fillMaxWidth()) { Text(title, Modifier.padding(16.dp)) }
                Spacer(Modifier.height(8.dp))
                Card(Modifier.fillMaxWidth()) {
                    Text(status, Modifier.padding(16.dp), color = androidx.compose.ui.graphics.Color(0xFFEEF2F3))
                }
                Text("O app baixa a melhor combinação disponível. Perfil inteiro depende de a plataforma fornecer uma lista pública.", color = androidx.compose.ui.graphics.Color(0xFF88949B))
            }
        }
        }
    }
}
