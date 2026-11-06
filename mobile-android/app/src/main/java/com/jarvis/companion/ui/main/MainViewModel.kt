package com.jarvis.companion.ui.main

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.jarvis.companion.core.di.Services
import com.jarvis.companion.data.network.ConexaoCanal
import com.jarvis.companion.data.network.Retrato
import com.jarvis.companion.data.presence.PresenceReporter
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.launch

class MainViewModel(private val services: Services) : ViewModel() {

    private val _aviso = MutableStateFlow<String?>(null)
    val aviso: StateFlow<String?> = _aviso.asStateFlow()

    val conexao: StateFlow<ConexaoCanal> = services.channel.conexao
    val retrato: StateFlow<Retrato?> = services.channel.ultimo

    /** Estado derivado para a UI, compilado num único objeto. */
    val visao: StateFlow<MainVisao> = combine(
        services.channel.conexao, services.channel.ultimo, services.settings.state,
    ) { canal, retrato, cfg ->
        MainVisao(conexao = canal, retrato = retrato, nomeAparelho = cfg.deviceName,
                  modoEconomico = cfg.batterySaver)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000),
              MainVisao(ConexaoCanal.Offline, null, "a53", false))

    init {
        services.channel.conectar()
    }

    override fun onCleared() { services.channel.desconectar() }

    fun enviar(texto: String) = viewModelScope.launch {
        if (texto.isBlank()) return@launch
        runCatching { services.api.comando(texto) }
            .onSuccess { _aviso.value = "Comando enviado." }
            .onFailure { _aviso.value = "Falhou: ${it.message}" }
    }

    fun ouvirNoPc() = viewModelScope.launch {
        runCatching { services.api.escutar() }
            .onSuccess { _aviso.value = "Microfone do PC aberto." }
            .onFailure { _aviso.value = "Não consegui abrir o microfone." }
    }

    fun cancelar() = viewModelScope.launch {
        runCatching { services.api.cancelar() }
            .onSuccess { _aviso.value = "Tarefa cancelada." }
            .onFailure { _aviso.value = "Não consegui cancelar." }
    }

    fun verificarPresenca() = viewModelScope.launch {
        when (val r = services.presence.reportar("manual")) {
            is PresenceReporter.Resultado.Enviado ->
                _aviso.value = if (r.temGps) "Presença enviada com GPS."
                               else "Enviado sem GPS (sem permissão ou sem sinal)."
            is PresenceReporter.Resultado.Erro -> _aviso.value = "Falhou: ${r.mensagem}"
        }
    }

    fun limparAviso() { _aviso.value = null }
}

data class MainVisao(
    val conexao: ConexaoCanal,
    val retrato: Retrato?,
    val nomeAparelho: String,
    val modoEconomico: Boolean,
)
