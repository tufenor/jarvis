package com.jarvis.companion.ui.nav

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.jarvis.companion.core.di.Services
import com.jarvis.companion.data.auth.AuthEstado
import com.jarvis.companion.data.network.WakeOnLan
import com.jarvis.companion.ui.auth.LoginScreen
import com.jarvis.companion.ui.diagnostics.DiagnosticsScreen
import com.jarvis.companion.ui.main.MainScreen
import com.jarvis.companion.ui.settings.SettingsScreen
import kotlinx.coroutines.launch

object Rotas {
    const val LOGIN = "login"
    const val MAIN = "main"
    const val SETTINGS = "settings"
    const val DIAG = "diag"
}

private enum class Fase { Procurando, NaoAchou, Pronto }

@Composable
fun AppNav(services: Services) {
    val nav = rememberNavController()
    val auth by services.auth.estado.collectAsState()
    val baseUrl = services.settings.state.collectAsState().value.baseUrl
    val urlConfigurada = baseUrl.isNotBlank()

    var fase by remember { mutableStateOf(if (urlConfigurada) Fase.Pronto else Fase.Procurando) }
    var tentativa by remember { mutableStateOf(0) }

    LaunchedEffect(tentativa, urlConfigurada) {
        if (urlConfigurada) {
            fase = Fase.Pronto
            return@LaunchedEffect
        }
        fase = Fase.Procurando
        val achado = services.discovery.descobrir()
        if (achado != null) {
            services.settings.updateBaseUrl(achado)
            fase = Fase.Pronto
        } else {
            fase = Fase.NaoAchou
        }
    }

    when (fase) {
        Fase.Procurando -> TelaProcurando()
        Fase.NaoAchou -> TelaAcordarPc(
            aoAcordar = { tentativa++ },
            aoConfigurarManual = { services.settings.updateBaseUrl("http://192.168.0.6:8080") },
        )
        Fase.Pronto -> {
            val inicial = when {
                !urlConfigurada -> Rotas.SETTINGS
                auth == AuthEstado.Deslogado -> Rotas.LOGIN
                else -> Rotas.MAIN
            }
            NavHost(navController = nav, startDestination = inicial) {
                composable(Rotas.LOGIN) {
                    LoginScreen(
                        services = services,
                        aoEntrar = { nav.navigate(Rotas.MAIN) { popUpTo(Rotas.LOGIN) { inclusive = true } } },
                        abrirServidor = { nav.navigate(Rotas.SETTINGS) },
                    )
                }
                composable(Rotas.MAIN) {
                    MainScreen(
                        services = services,
                        abrirSettings = { nav.navigate(Rotas.SETTINGS) },
                        abrirDiagnostico = { nav.navigate(Rotas.DIAG) },
                        sair = { services.auth.sair(); nav.navigate(Rotas.LOGIN) { popUpTo(Rotas.MAIN) { inclusive = true } } },
                    )
                }
                composable(Rotas.SETTINGS) {
                    SettingsScreen(services = services, voltar = { nav.popBackStack() })
                }
                composable(Rotas.DIAG) {
                    DiagnosticsScreen(services = services, voltar = { nav.popBackStack() })
                }
            }
        }
    }
}

@Composable
private fun TelaProcurando() {
    Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        Column(
            modifier = Modifier.fillMaxSize().padding(24.dp),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            CircularProgressIndicator()
            Text(
                text = "Procurando o JARVIS na rede...",
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onBackground,
                modifier = Modifier.padding(top = 24.dp),
            )
        }
    }
}

@Composable
private fun TelaAcordarPc(aoAcordar: () -> Unit, aoConfigurarManual: () -> Unit) {
    val escopo = rememberCoroutineScope()
    var status by remember { mutableStateOf<String?>(null) }

    Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
        Column(
            modifier = Modifier.fillMaxSize().padding(24.dp),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = "JARVIS não respondeu.",
                style = MaterialTheme.typography.titleLarge,
                color = MaterialTheme.colorScheme.onBackground,
            )
            Spacer(Modifier.height(16.dp))
            Text(
                text = "O PC pode estar desligado ou suspenso. Posso acordar com um pacote mágico.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onBackground,
                textAlign = TextAlign.Center,
            )
            Spacer(Modifier.height(24.dp))
            Button(onClick = {
                escopo.launch {
                    val ok = WakeOnLan.acordar()
                    status = if (ok) "Pacote enviado. Aguarde o PC ligar (~30 s)..." else "Falha ao enviar pacote"
                    if (ok) {
                        kotlinx.coroutines.delay(30_000)
                        aoAcordar()
                    }
                }
            }) { Text("LIGAR PC") }
            Spacer(Modifier.height(12.dp))
            OutlinedButton(onClick = aoAcordar) { Text("TENTAR DE NOVO") }
            Spacer(Modifier.height(12.dp))
            OutlinedButton(onClick = aoConfigurarManual) { Text("USAR 192.168.0.6") }
            status?.let {
                Spacer(Modifier.height(16.dp))
                Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onBackground)
            }
        }
    }
}
