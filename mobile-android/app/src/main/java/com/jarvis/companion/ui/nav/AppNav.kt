package com.jarvis.companion.ui.nav

import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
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
    val urlConfigurada = services.settings.state.collectAsState().value.baseUrl.isNotBlank()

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
