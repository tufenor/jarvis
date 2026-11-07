package com.jarvis.companion.ui.main

import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.MicOff
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material.icons.outlined.Troubleshoot
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.ViewModel
import com.jarvis.companion.R
import com.jarvis.companion.core.di.Services
import com.jarvis.companion.data.network.ConexaoCanal
import com.jarvis.companion.data.voz.VozMovel
import com.jarvis.companion.ui.common.CoreMark
import com.jarvis.companion.ui.common.StatusCard
import com.jarvis.companion.ui.common.StatusChip
import com.jarvis.companion.ui.theme.*

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MainScreen(
    services: Services,
    abrirSettings: () -> Unit,
    abrirDiagnostico: () -> Unit,
    sair: () -> Unit,
) {
    val vm: MainViewModel = viewModel(factory = object : ViewModelProvider.Factory {
        @Suppress("UNCHECKED_CAST")
        override fun <T : ViewModel> create(modelClass: Class<T>): T = MainViewModel(services) as T
    })

    val visao by vm.visao.collectAsState()
    val aviso by vm.aviso.collectAsState()
    val vozEstado by vm.vozEstado.collectAsState()
    val vozParcial by vm.vozParcial.collectAsState()
    val modoContinuo by vm.modoContinuo.collectAsState()
    val ctx = LocalContext.current
    val permissao = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        vm.verificarPresenca()
    }
    val micPerm = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        if (ok) vm.falarUmaVez()
    }
    val micPermContinuo = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        if (ok) vm.alternarModoContinuo()
    }

    var comando by remember { mutableStateOf("") }

    aviso?.let { texto ->
        LaunchedEffect(texto) { /* o SnackbarHost cuida do tempo */ }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("J.A.R.V.I.S.", style = MaterialTheme.typography.titleLarge) },
                actions = {
                    ConexaoChip(visao.conexao)
                    IconButton(onClick = abrirDiagnostico) {
                        Icon(Icons.Outlined.Troubleshoot, contentDescription = "Diagnóstico")
                    }
                    IconButton(onClick = abrirSettings) {
                        Icon(Icons.Outlined.Settings, contentDescription = "Configurações")
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = Fundo),
            )
        },
        snackbarHost = {
            aviso?.let {
                Snackbar(
                    modifier = Modifier.padding(12.dp),
                    action = { TextButton(onClick = vm::limparAviso) { Text("OK") } },
                ) { Text(it) }
            }
        },
        containerColor = Fundo,
    ) { padding ->
        Column(
            modifier = Modifier
                .padding(padding)
                .padding(horizontal = 16.dp)
                .verticalScroll(rememberScrollState())
                .semantics { contentDescription = "Painel do JARVIS" },
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            HeroCard(visao)
            GradeStatus(visao)
            CartaoVoz(
                estado = vozEstado,
                parcial = vozParcial,
                modoContinuo = modoContinuo,
                aoFalar = { micPerm.launch(Manifest.permission.RECORD_AUDIO) },
                aoAlternarContinuo = { micPermContinuo.launch(Manifest.permission.RECORD_AUDIO) },
            )
            CartaoComando(
                texto = comando,
                onTexto = { comando = it },
                enviar = { if (comando.isNotBlank()) { vm.enviar(comando); comando = "" } },
                ouvirPc = vm::ouvirNoPc,
                cancelar = vm::cancelar,
            )
            CartaoPresenca(
                nomeAparelho = visao.nomeAparelho,
                verificar = {
                    permissao.launch(Manifest.permission.ACCESS_COARSE_LOCATION)
                },
            )
            CartaoResposta(visao)
            TextButton(onClick = sair) { Text("Sair da sessão") }
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun ConexaoChip(canal: ConexaoCanal) {
    val (texto, cor) = when (canal) {
        ConexaoCanal.Online -> stringResource(R.string.status_online) to SucessoVerde
        ConexaoCanal.Conectando, ConexaoCanal.Reconectando -> stringResource(R.string.status_reconnecting) to NucleoAmbar
        ConexaoCanal.AguardandoAuth -> stringResource(R.string.status_waiting_auth) to NucleoAmbar
        ConexaoCanal.AguardandoConfig -> "SEM SERVIDOR" to TextoSuave
        ConexaoCanal.Offline -> stringResource(R.string.status_offline) to TextoAtenuado
        is ConexaoCanal.Erro -> stringResource(R.string.status_error) to PerigoVermelho
    }
    StatusChip(texto, cor)
}

@Composable
private fun HeroCard(v: MainVisao) {
    ElevatedCard(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.elevatedCardColors(containerColor = SuperficieAlta),
    ) {
        Row(
            modifier = Modifier.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            CoreMark()
            Column {
                Text("SESSÃO REMOTA", style = MaterialTheme.typography.labelLarge, color = NucleoAzul)
                Text("Controle o JARVIS do ${v.nomeAparelho}",
                     style = MaterialTheme.typography.titleLarge, color = Texto)
                Text(v.retrato?.agente?.detalhe?.ifBlank { "aguardando comando" } ?: "conectando…",
                     style = MaterialTheme.typography.bodyMedium, color = TextoSuave)
            }
        }
    }
}

@Composable
private fun GradeStatus(v: MainVisao) {
    val placa = v.retrato?.placa
    val agente = v.retrato?.agente
    val presenca = v.retrato?.presencasMoveis?.get(v.nomeAparelho) ?: v.retrato?.presencaMobile
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Box(Modifier.weight(1f)) { StatusCard(stringResource(R.string.pc_label),
                agente?.estado?.uppercase() ?: "—") }
            Box(Modifier.weight(1f)) { StatusCard(stringResource(R.string.board_label),
                if (placa?.online == true) "ONLINE" else "OFFLINE",
                destaque = if (placa?.online == true) SucessoVerde else PerigoVermelho) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Box(Modifier.weight(1f)) { StatusCard(stringResource(R.string.motion_label),
                if (placa?.movimento == true) "DETECTADO" else "NENHUM") }
            Box(Modifier.weight(1f)) { StatusCard(v.nomeAparelho.uppercase(),
                when (presenca?.presente) {
                    true -> "PRESENTE"; false -> "AUSENTE"; null -> "—"
                }, destaque = if (presenca?.presente == true) SucessoVerde else NucleoAmbar) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Box(Modifier.weight(1f)) { StatusCard(stringResource(R.string.temperature_label),
                placa?.temperatura?.let { "${it.toInt()} °C" } ?: "—") }
            Box(Modifier.weight(1f)) { StatusCard(stringResource(R.string.humidity_label),
                placa?.umidade?.let { "${it.toInt()}%" } ?: "—") }
        }
    }
}

@Composable
private fun CartaoComando(
    texto: String, onTexto: (String) -> Unit,
    enviar: () -> Unit, ouvirPc: () -> Unit, cancelar: () -> Unit,
) {
    ElevatedCard(colors = CardDefaults.elevatedCardColors(containerColor = Superficie)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(stringResource(R.string.command_title),
                 style = MaterialTheme.typography.titleMedium, color = Texto)
            OutlinedTextField(
                value = texto, onValueChange = onTexto,
                placeholder = { Text(stringResource(R.string.command_hint)) },
                modifier = Modifier.fillMaxWidth(), minLines = 2, maxLines = 4,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = enviar, modifier = Modifier.weight(1f)) {
                    Text(stringResource(R.string.command_send))
                }
                OutlinedButton(onClick = ouvirPc, modifier = Modifier.weight(1f)) {
                    Text(stringResource(R.string.command_listen))
                }
            }
            TextButton(onClick = cancelar) { Text(stringResource(R.string.command_cancel)) }
            Text("Ações perigosas ainda exigem confirmação falada no PC.",
                 style = MaterialTheme.typography.bodyMedium, color = TextoAtenuado)
        }
    }
}

@Composable
private fun CartaoPresenca(nomeAparelho: String, verificar: () -> Unit) {
    ElevatedCard(colors = CardDefaults.elevatedCardColors(containerColor = Superficie)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(stringResource(R.string.presence_title),
                 style = MaterialTheme.typography.titleMedium, color = Texto)
            Text(stringResource(R.string.presence_explain),
                 style = MaterialTheme.typography.bodyMedium, color = TextoSuave)
            Button(onClick = verificar, modifier = Modifier.fillMaxWidth()) {
                Text(stringResource(R.string.presence_now))
            }
            Text("Aparelho: $nomeAparelho", style = MaterialTheme.typography.labelMedium, color = TextoAtenuado)
        }
    }
}

@Composable
private fun CartaoVoz(
    estado: VozMovel.Estado,
    parcial: String,
    modoContinuo: Boolean,
    aoFalar: () -> Unit,
    aoAlternarContinuo: () -> Unit,
) {
    val (titulo, cor) = when (estado) {
        VozMovel.Estado.Ouvindo -> "OUVINDO..." to NucleoAzul
        VozMovel.Estado.Processando -> "PENSANDO..." to NucleoAmbar
        VozMovel.Estado.Falando -> "FALANDO..." to NucleoAzul
        VozMovel.Estado.SemSuporte -> "SEM SERVICO DE VOZ" to PerigoVermelho
        VozMovel.Estado.SemPermissao -> "SEM PERMISSAO DE MIC" to PerigoVermelho
        VozMovel.Estado.Repouso -> if (modoContinuo) "ESPERANDO 'JARVIS'..." to TextoSuave
                                   else "TOQUE PARA FALAR" to TextoSuave
    }
    ElevatedCard(colors = CardDefaults.elevatedCardColors(containerColor = Superficie)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("Voz", style = MaterialTheme.typography.titleMedium, color = Texto)
                StatusChip(titulo, cor)
            }
            if (parcial.isNotBlank()) {
                Text("\"$parcial\"", style = MaterialTheme.typography.bodyMedium, color = TextoSuave)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = aoFalar, modifier = Modifier.weight(1f),
                       enabled = estado != VozMovel.Estado.Ouvindo) {
                    Icon(Icons.Filled.Mic, contentDescription = null)
                    Spacer(Modifier.width(6.dp))
                    Text("FALAR")
                }
                val icone = if (modoContinuo) Icons.Filled.MicOff else Icons.Filled.Mic
                val rotulo = if (modoContinuo) "DESATIVAR" else "SEMPRE OUVINDO"
                FilledTonalButton(onClick = aoAlternarContinuo, modifier = Modifier.weight(1f)) {
                    Icon(icone, contentDescription = null)
                    Spacer(Modifier.width(6.dp))
                    Text(rotulo)
                }
            }
            Text("Sempre ouvindo: diga 'Jarvis, ...' para dar um comando. A resposta é falada no celular.",
                 style = MaterialTheme.typography.bodySmall, color = TextoAtenuado)
        }
    }
}

@Composable
private fun CartaoResposta(v: MainVisao) {
    val resposta = v.retrato?.agente?.ultimaResposta?.ifBlank { null } ?: "—"
    val fala = v.retrato?.agente?.ultimaFala?.ifBlank { null } ?: "Nenhum comando enviado."
    ElevatedCard(colors = CardDefaults.elevatedCardColors(containerColor = Superficie)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(stringResource(R.string.last_response),
                 style = MaterialTheme.typography.titleMedium, color = Texto)
            Text(resposta, style = MaterialTheme.typography.bodyLarge, color = Texto)
            Text("Última fala: $fala",
                 style = MaterialTheme.typography.bodyMedium, color = TextoSuave)
        }
    }
}
