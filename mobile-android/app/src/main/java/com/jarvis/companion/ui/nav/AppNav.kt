package com.jarvis.companion.ui.nav

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.jarvis.companion.core.di.Services
import com.jarvis.companion.data.auth.AuthEstado
import com.jarvis.companion.ui.auth.LoginScreen
import com.jarvis.companion.ui.diagnostics.DiagnosticsScreen
import com.jarvis.companion.ui.main.MainScreen
import com.jarvis.companion.ui.settings.SettingsScreen

object Rotas {
    const val LOGIN = "login"
    const val MAIN = "main"
    const val SETTINGS = "settings"
    const val DIAG = "diag"
}

@Composable
fun AppNav(services: Services) {
    val nav = rememberNavController()
    val auth by services.auth.estado.collectAsState()
    val baseUrl = services.settings.state.collectAsState().value.baseUrl
    val urlConfigurada = baseUrl.isNotBlank()

    // Primeira abertura (sem URL): tenta descobrir o JARVIS automaticamente
    // em endereços conhecidos. Se achar, grava e deixa o NavHost reavaliar.
    var procurando by remember { mutableStateOf(!urlConfigurada) }
    LaunchedEffect(urlConfigurada) {
        if (!urlConfigurada) {
            val achado = services.discovery.descobrir()
            if (achado != null) services.settings.updateBaseUrl(achado)
            procurando = false
        }
    }

    if (procurando) {
        TelaProcurando()
        return
    }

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
