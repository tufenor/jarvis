package com.jarvis.companion.ui.main

import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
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
import com.jarvis.companion.ui.common.*
import com.jarvis.companion.ui.theme.*
import kotlinx.coroutines.launch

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
    val escopo = rememberCoroutineScope()

    val micPerm = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        if (ok) vm.falarUmaVez()
    }

    var comando by remember { mutableStateOf("") }
    var pedindoConfirmacao by remember { mutableStateOf<ConfirmarAcao?>(null) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text("J.A.R.V.I.S.",
                            style = MaterialTheme.typography.titleLarge, color = Texto)
                        Text(visao.retrato?.agente?.estado?.uppercase()?.let { "$it · ${visao.nomeAparelho}" }
                             ?: visao.nomeAparelho,
                             style = MaterialTheme.typography.labelSmall, color = TextoSuave)
                    }
                },
                actions = {
                    ConexaoChip(visao.conexao)
                    Spacer(Modifier.width(4.dp))
                    IconButton(onClick = abrirDiagnostico) {
                        Icon(Icons.Outlined.Troubleshoot, contentDescription = "Diagnóstico", tint = TextoSuave)
                    }
                    IconButton(onClick = abrirSettings) {
                        Icon(Icons.Outlined.Settings, contentDescription = "Configurações", tint = TextoSuave)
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
                .padding(horizontal = 14.dp)
                .verticalScroll(rememberScrollState())
                .semantics { contentDescription = "Painel do JARVIS" },
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            BlocoVoz(
                estado = vozEstado,
                parcial = vozParcial,
                modoContinuo = modoContinuo,
                aoTocar = { micPerm.launch(Manifest.permission.RECORD_AUDIO) },
                aoAlternar = { vm.alternarModoContinuo() },
            )
            GradeStatus(visao)
            BlocoAcoes(
                ativo = visao.conexao is ConexaoCanal.Online,
                onIniciarJarvis = { escopo.launch {
                    when (vm.iniciarJarvisPC()) {
                        true -> vm.setAviso("JARVIS pedido ao PC.")
                        false -> vm.setAviso("PC não respondeu.")
                    }
                }},
                onPararJarvis  = { pedindoConfirmacao = ConfirmarAcao.PararJarvis },
                onLigarPc      = { escopo.launch { vm.acordarPc() } },
                onSuspenderPc  = { pedindoConfirmacao = ConfirmarAcao.SuspenderPc },
                onDesligarPc   = { pedindoConfirmacao = ConfirmarAcao.DesligarPc },
            )
            BlocoComando(
                texto = comando,
                onTexto = { comando = it },
                enviar = { if (comando.isNotBlank()) { vm.enviar(comando); comando = "" } },
                cancelar = vm::cancelar,
            )
            BlocoResposta(visao)
            TextButton(onClick = sair) { Text("Sair da sessão", color = TextoSuave) }
            Spacer(Modifier.height(24.dp))
        }
    }

    pedindoConfirmacao?.let { acao ->
        AlertDialog(
            onDismissRequest = { pedindoConfirmacao = null },
            containerColor = SuperficieAlta,
            title = { Text(acao.titulo, color = Texto) },
            text = { Text(acao.detalhe, color = TextoSuave) },
            confirmButton = {
                TextButton(onClick = {
                    pedindoConfirmacao = null
                    escopo.launch {
                        when (acao) {
                            ConfirmarAcao.PararJarvis -> vm.pararJarvisPC()
                            ConfirmarAcao.SuspenderPc -> vm.suspenderPc()
                            ConfirmarAcao.DesligarPc  -> vm.desligarPc()
                        }
                    }
                }) { Text("CONFIRMAR", color = PerigoVermelho) }
            },
            dismissButton = {
                TextButton(onClick = { pedindoConfirmacao = null }) { Text("CANCELAR", color = TextoSuave) }
            },
        )
    }
}

private enum class ConfirmarAcao(val titulo: String, val detalhe: String) {
    PararJarvis("Parar o JARVIS?", "Encerra o processo no PC. O painel web e esta conversa caem até você reiniciar."),
    SuspenderPc("Suspender o PC?", "Coloca o PC em espera (S3). Wake-on-LAN só acorda se estiver pronto."),
    DesligarPc("Desligar o PC?", "Agendado para 30 segundos. Você pode cancelar nesse tempo pelo painel do PC."),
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
private fun BlocoVoz(
    estado: VozMovel.Estado, parcial: String, modoContinuo: Boolean,
    aoTocar: () -> Unit, aoAlternar: () -> Unit,
) {
    val rotulo = when (estado) {
        VozMovel.Estado.Ouvindo -> "ESCUTANDO"
        VozMovel.Estado.Processando -> "PROCESSANDO"
        VozMovel.Estado.Falando -> "RESPONDENDO"
        VozMovel.Estado.SemSuporte -> "SEM SERVIÇO DE VOZ"
        VozMovel.Estado.SemPermissao -> "SEM PERMISSÃO"
        VozMovel.Estado.Repouso -> if (modoContinuo) "AGUARDANDO 'JARVIS'" else "TOQUE PARA FALAR"
    }
    HudPanel {
        Row(verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(16.dp)) {
            MicButton(
                ativo = estado == VozMovel.Estado.Ouvindo || estado == VozMovel.Estado.Processando
                        || estado == VozMovel.Estado.Falando,
                modoContinuo = modoContinuo,
                aoTocar = aoTocar,
            )
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(rotulo, style = MaterialTheme.typography.labelLarge, color = NucleoAzul)
                if (parcial.isNotBlank()) {
                    Text("\"$parcial\"", style = MaterialTheme.typography.bodyMedium, color = Texto, maxLines = 3)
                } else {
                    Text("Toque o círculo para falar. Toque de novo em MODO CONTÍNUO para ficar ouvindo \"Jarvis\".",
                         style = MaterialTheme.typography.bodySmall, color = TextoSuave)
                }
                Spacer(Modifier.height(2.dp))
                NeonLine(cor = NucleoAzul.copy(alpha = 0.4f))
                TextButton(onClick = aoAlternar, contentPadding = PaddingValues(0.dp)) {
                    Text(if (modoContinuo) "DESLIGAR MODO CONTÍNUO" else "ATIVAR MODO CONTÍNUO",
                         color = if (modoContinuo) NucleoMagenta else NucleoAzul,
                         style = MaterialTheme.typography.labelLarge)
                }
            }
        }
    }
}

@Composable
private fun GradeStatus(v: MainVisao) {
    val placa = v.retrato?.placa
    val agente = v.retrato?.agente
    HudPanel(corBorda = NucleoAzul.copy(alpha = 0.25f)) {
        Text("SISTEMA", style = MaterialTheme.typography.labelLarge, color = NucleoAzul)
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Box(Modifier.weight(1f)) {
                StatusCard("PC", agente?.estado?.uppercase() ?: "—",
                    destaque = if (agente != null) NucleoAzul else TextoAtenuado)
            }
            Box(Modifier.weight(1f)) {
                StatusCard("PLACA", if (placa?.online == true) "ONLINE" else "OFFLINE",
                    destaque = if (placa?.online == true) SucessoVerde else PerigoVermelho)
            }
        }
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Box(Modifier.weight(1f)) {
                StatusCard("TEMP", placa?.temperatura?.let { "${it.toInt()} °C" } ?: "—",
                    destaque = NucleoAmbar)
            }
            Box(Modifier.weight(1f)) {
                StatusCard("UMIDADE", placa?.umidade?.let { "${it.toInt()}%" } ?: "—",
                    destaque = NucleoMagenta)
            }
        }
    }
}

@Composable
private fun BlocoAcoes(
    ativo: Boolean,
    onIniciarJarvis: () -> Unit, onPararJarvis: () -> Unit,
    onLigarPc: () -> Unit, onSuspenderPc: () -> Unit, onDesligarPc: () -> Unit,
) {
    HudPanel(corBorda = NucleoMagenta.copy(alpha = 0.3f)) {
        Text("AÇÕES RÁPIDAS", style = MaterialTheme.typography.labelLarge, color = NucleoMagenta)
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilledTonalButton(onClick = onIniciarJarvis, modifier = Modifier.weight(1f)) {
                Text("INICIAR JARVIS", style = MaterialTheme.typography.labelMedium)
            }
            OutlinedButton(onClick = onPararJarvis, modifier = Modifier.weight(1f), enabled = ativo) {
                Text("PARAR JARVIS", style = MaterialTheme.typography.labelMedium)
            }
        }
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilledTonalButton(onClick = onLigarPc, modifier = Modifier.weight(1f)) {
                Text("LIGAR PC", style = MaterialTheme.typography.labelMedium)
            }
            OutlinedButton(onClick = onSuspenderPc, modifier = Modifier.weight(1f)) {
                Text("SUSPENDER", style = MaterialTheme.typography.labelMedium)
            }
        }
        Spacer(Modifier.height(8.dp))
        OutlinedButton(onClick = onDesligarPc, modifier = Modifier.fillMaxWidth(),
            colors = ButtonDefaults.outlinedButtonColors(contentColor = PerigoVermelho)) {
            Text("DESLIGAR PC", style = MaterialTheme.typography.labelMedium)
        }
    }
}

@Composable
private fun BlocoComando(
    texto: String, onTexto: (String) -> Unit, enviar: () -> Unit, cancelar: () -> Unit,
) {
    HudPanel(corBorda = Contorno) {
        Text("COMANDO POR TEXTO", style = MaterialTheme.typography.labelLarge, color = TextoSuave)
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            value = texto, onValueChange = onTexto,
            placeholder = { Text("Diga ao JARVIS o que fazer", color = TextoAtenuado) },
            modifier = Modifier.fillMaxWidth(), minLines = 1, maxLines = 3,
        )
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = enviar, modifier = Modifier.weight(1f)) { Text("ENVIAR") }
            TextButton(onClick = cancelar) { Text("CANCELAR TAREFA", color = TextoSuave) }
        }
    }
}

@Composable
private fun BlocoResposta(v: MainVisao) {
    val resposta = v.retrato?.agente?.ultimaResposta?.ifBlank { null } ?: "—"
    val fala = v.retrato?.agente?.ultimaFala?.ifBlank { null } ?: "—"
    HudPanel(corBorda = NucleoAzul.copy(alpha = 0.3f)) {
        Text("RESPOSTA", style = MaterialTheme.typography.labelLarge, color = NucleoAzul)
        Spacer(Modifier.height(6.dp))
        Text(resposta, style = MaterialTheme.typography.bodyLarge, color = Texto)
        Spacer(Modifier.height(6.dp))
        NeonLine()
        Spacer(Modifier.height(6.dp))
        Text("Última fala: $fala", style = MaterialTheme.typography.bodySmall, color = TextoAtenuado)
    }
}
