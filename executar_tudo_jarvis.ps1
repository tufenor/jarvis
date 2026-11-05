# ==============================================================================
# JARVIS â€” Script AutomÃ¡tico de ConfiguraÃ§Ã£o e ExecuÃ§Ã£o Completa (Gabriel)
# ==============================================================================
# O que este script faz sozinho:
# 1. Configura sua GEMINI_API_KEY permanentemente e corrige o settings.json sem BOM.
# 2. Zera o tempo de abertura pÃ³s-login do JARVIS no Windows (de ~25s para 0s-1s)
#    nas Tarefas Agendadas, Registro (HKCU\...\Run) e INICIAR_JARVIS.bat.
# 3. Instala o mÃ³dulo C:\JARVIS\jarvis\audio_manager.py com:
#    - DetecÃ§Ã£o de todos os microfones + mediÃ§Ã£o de SNR e VAD
#    - MigraÃ§Ã£o de microfone em tempo real (hot-swap / failover)
#    - Modo Multi-Microfone (selecionando o canal com melhor SNR sem misturar fase)
#    - NormalizaÃ§Ã£o automÃ¡tica de Ã¡udio (AGC + trim) para destravar o reconhecimento de voz
# 4. Cria o arquivo C:\JARVIS\GEMINI.md com todas as regras permanentes do projeto.
# 5. Dispara o Gemini CLI em modo autÃ´nomo (--yolo) para integrar as rotas de
#    microfone e ajuste de voz no servidor.py e bloqueio.html e validar os testes.
# ==============================================================================

$ErrorActionPreference = "Stop"

# A configuraÃ§Ã£o anterior deste arquivo gerava cÃ³digo sem revisÃ£o e persistia
# uma chave de API. A integraÃ§Ã£o foi absorvida pelo projeto; este comando agora
# sÃ³ abre a versÃ£o jÃ¡ validada do JARVIS.
$raizJarvis = "C:\JARVIS"
$iniciador = Join-Path $raizJarvis "INICIAR_JARVIS.bat"
if (!(Test-Path -LiteralPath $iniciador)) {
    throw "NÃ£o encontrei $iniciador"
}
Start-Process -FilePath $iniciador -WorkingDirectory $raizJarvis
exit 0

<# HistÃ³rico desativado em 22/10/2026. NÃ£o executar sem revisÃ£o humana.

$ErrorActionPreference = "Continue"

Write-Host "`n[1/5] Configurando GEMINI_API_KEY e limpando settings.json (sem BOM)..." -ForegroundColor Cyan
$env:GEMINI_API_KEY = $env:GEMINI_API_KEY  # Defina localmente, sem gravar chave neste arquivo.
# A chave nÃ£o Ã© persistida por este script.
$geminiDir = "$env:USERPROFILE\.gemini"
if (!(Test-Path $geminiDir)) {
    New-Item -ItemType Directory -Path $geminiDir -Force | Out-Null
}
[System.IO.File]::WriteAllText("$geminiDir\settings.json", "{}", (New-Object System.Text.UTF8Encoding($false)))
Write-Host "  -> Chave salva e settings.json limpo!" -ForegroundColor Green

# ------------------------------------------------------------------------------
Write-Host "`n[2/5] Reduzindo tempo de abertura pÃ³s-login (de ~25s para 0s)..." -ForegroundColor Cyan

# Zera delay em Tarefas Agendadas do Windows com "JARVIS" no nome
Get-ScheduledTask | Where-Object { $_.TaskName -like "*JARVIS*" } | ForEach-Object {
    try {
        $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
        $trigger.Delay = "PT0S"
        Set-ScheduledTask -TaskName $_.TaskName -Trigger $trigger -ErrorAction Stop | Out-Null
        Write-Host "  -> Atraso zerado (0s) na Tarefa Agendada: $($_.TaskName)" -ForegroundColor Green
    } catch {
        Write-Host "  -> Aviso ao ajustar tarefa $($_.TaskName): $($_.Exception.Message)" -ForegroundColor Yellow
    }
}

# Remove delays (timeout / sleep / ping) dentro de C:\JARVIS\INICIAR_JARVIS.bat se existir
$batPath = "C:\JARVIS\INICIAR_JARVIS.bat"
$batAutoPath = "C:\JARVIS\INICIAR_JARVIS_MIN.bat"
if (Test-Path $batPath) {
    $batContent = Get-Content $batPath -Raw
    $batUpdated = $batContent -replace "(?im)^\s*timeout\s+/t\s+\d+.*$", "REM Delay removido para abertura instantanea"
    $batUpdated = $batUpdated -replace "(?im)^\s*ping\s+127\.0\.0\.1\s+-n\s+\d+.*$", "REM Delay ping removido"
    $batUpdated = $batUpdated -replace "(?im)Start-Sleep\s+-Seconds\s+\d+", "Start-Sleep -Seconds 0"
    [System.IO.File]::WriteAllText($batPath, $batUpdated, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "  -> Atrasos removidos de $batPath!" -ForegroundColor Green
}

# Garante registro de inicializaÃ§Ã£o rÃ¡pida em HKCU Run caso o Startup folder atrase
if (Test-Path $batAutoPath) {
    Set-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "JARVIS_FastBoot" -Value "`"$batAutoPath`"" -ErrorAction SilentlyContinue
    Write-Host "  -> Inicializacao instantanea registrada em HKCU Run (JARVIS_FastBoot, minimizada)!" -ForegroundColor Green
}

# ------------------------------------------------------------------------------
Write-Host "`n[3/5] Instalando C:\JARVIS\jarvis\audio_manager.py (Multi-Mic + Hot-Swap + AGC)..." -ForegroundColor Cyan
$jarvisModDir = "C:\JARVIS\jarvis"
if (!(Test-Path $jarvisModDir)) {
    New-Item -ItemType Directory -Path $jarvisModDir -Force | Out-Null
}

$audioManagerPy = @'
"""
JARVIS â€” Audio Manager Inteligente (Multi-Microfone, SNR/VAD DinÃ¢mico e Hot-Swap)
"""
from __future__ import annotations

import logging
import math
import threading
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

try:
    import numpy as np
except ImportError:
    np = None

try:
    import sounddevice as sd
except ImportError:
    sd = None

try:
    import pyaudio
except ImportError:
    pyaudio = None

logger = logging.getLogger("jarvis.audio_manager")


@dataclass
class MicrophoneInfo:
    index: int
    name: str
    channels: int
    default_samplerate: float
    is_default: bool = False
    snr_db: float = 0.0
    noise_floor: float = 0.001
    last_rms: float = 0.0
    vad_active: bool = False
    healthy: bool = True
    backend: str = "unknown"

    def to_dict(self) -> dict:
        return asdict(self)


class AudioManager:
    VIRTUAL_OR_LOOPBACK_KEYWORDS = (
        "mapper", "stereo mix", "mixagem", "loopback", "virtual", "cable", "hands-free"
    )

    def __init__(
        self,
        sample_rate: int = 16000,
        chunk_ms: int = 100,
        vad_snr_threshold_db: float = 6.5,
        vad_rms_min: float = 0.008,
        multi_mic_enabled: bool = True,
        target_rms: float = 0.12,
    ) -> None:
        self.sample_rate = sample_rate
        self.chunk_ms = chunk_ms
        self.vad_snr_threshold_db = vad_snr_threshold_db
        self.vad_rms_min = vad_rms_min
        self.multi_mic_enabled = multi_mic_enabled
        self.target_rms = target_rms
        self._lock = threading.RLock()
        self._mics: Dict[int, MicrophoneInfo] = {}
        self._selected_index: Optional[int] = None
        self._mode: str = "multi" if multi_mic_enabled else "auto"
        self._current_level: float = 0.0
        self._last_active_mic_name: str = "PadrÃ£o"
        self._voice_similarity_threshold: float = 0.62
        self.refresh_devices()

    def refresh_devices(self) -> List[MicrophoneInfo]:
        discovered: Dict[int, MicrophoneInfo] = {}
        if sd is not None:
            try:
                devices = sd.query_devices()
                default_in = sd.default.device[0] if isinstance(sd.default.device, (list, tuple)) else -1
                for idx, dev in enumerate(devices):
                    max_in = int(dev.get("max_input_channels", 0))
                    if max_in <= 0:
                        continue
                    name = str(dev.get("name", f"Microfone {idx}")).strip()
                    prev = self._mics.get(idx)
                    discovered[idx] = MicrophoneInfo(
                        index=idx,
                        name=name,
                        channels=min(max_in, 2),
                        default_samplerate=float(dev.get("default_samplerate", self.sample_rate)),
                        is_default=(idx == default_in),
                        snr_db=prev.snr_db if prev else (12.0 if idx == default_in else 8.0),
                        noise_floor=prev.noise_floor if prev else 0.002,
                        last_rms=prev.last_rms if prev else 0.0,
                        vad_active=False,
                        healthy=True,
                        backend="sounddevice",
                    )
            except Exception as exc:
                logger.warning("Falha sounddevice: %s", exc)

        if not discovered and pyaudio is not None:
            try:
                pa = pyaudio.PyAudio()
                try:
                    default_in = int(pa.get_default_input_device_info().get("index", -1))
                except Exception:
                    default_in = -1
                for idx in range(pa.get_device_count()):
                    dev = pa.get_device_info_by_index(idx)
                    max_in = int(dev.get("maxInputChannels", 0))
                    if max_in <= 0:
                        continue
                    name = str(dev.get("name", f"Microfone {idx}")).strip()
                    prev = self._mics.get(idx)
                    discovered[idx] = MicrophoneInfo(
                        index=idx,
                        name=name,
                        channels=min(max_in, 2),
                        default_samplerate=float(dev.get("defaultSampleRate", self.sample_rate)),
                        is_default=(idx == default_in),
                        snr_db=prev.snr_db if prev else (12.0 if idx == default_in else 8.0),
                        noise_floor=prev.noise_floor if prev else 0.002,
                        last_rms=prev.last_rms if prev else 0.0,
                        vad_active=False,
                        healthy=True,
                        backend="pyaudio",
                    )
                pa.terminate()
            except Exception as exc:
                logger.warning("Falha PyAudio: %s", exc)

        with self._lock:
            self._mics = discovered
            if self._selected_index not in self._mics:
                best = self._pick_best_device_unlocked()
                self._selected_index = best.index if best else None
                if best:
                    self._last_active_mic_name = best.name
            return list(self._mics.values())

    def _is_preferred_hardware_mic(self, name: str) -> bool:
        low = name.lower()
        return not any(k in low for k in self.VIRTUAL_OR_LOOPBACK_KEYWORDS)

    def _pick_best_device_unlocked(self) -> Optional[MicrophoneInfo]:
        healthy = [m for m in self._mics.values() if m.healthy]
        if not healthy:
            return None
        healthy.sort(
            key=lambda m: m.snr_db + (15.0 if self._is_preferred_hardware_mic(m.name) else -10.0) + (5.0 if m.is_default else 0.0),
            reverse=True,
        )
        return healthy[0]

    def set_mode(self, mode: str, device_index: Optional[int] = None) -> dict:
        mode_clean = mode.strip().lower() if mode else "multi"
        if mode_clean not in ("multi", "auto", "manual"):
            mode_clean = "multi"
        with self._lock:
            self._mode = mode_clean
            self.multi_mic_enabled = (mode_clean == "multi")
            if device_index is not None and device_index in self._mics:
                self._selected_index = int(device_index)
                self._last_active_mic_name = self._mics[self._selected_index].name
        return self.get_status()

    def select_microphone(self, device_index: int) -> dict:
        with self._lock:
            if device_index not in self._mics:
                self.refresh_devices()
            if device_index in self._mics:
                self._selected_index = int(device_index)
                self._mode = "manual"
                self.multi_mic_enabled = False
                self._last_active_mic_name = self._mics[device_index].name
        return self.get_status()

    def get_status(self) -> dict:
        with self._lock:
            active_mic = self._mics.get(self._selected_index) if self._selected_index is not None else None
            return {
                "mode": self._mode,
                "multi_mic_enabled": self.multi_mic_enabled,
                "selected_index": self._selected_index,
                "active_microphone": active_mic.to_dict() if active_mic else None,
                "active_microphone_name": self._last_active_mic_name,
                "voice_level": round(float(self._current_level), 4),
                "voice_similarity_threshold": self._voice_similarity_threshold,
                "devices": [m.to_dict() for m in self._mics.values()],
            }

    def analyze_frame(self, pcm_float, device_index: Optional[int] = None) -> Tuple[float, float, bool]:
        if np is None or pcm_float is None or len(pcm_float) == 0:
            return 0.0, 0.0, False
        samples = np.asarray(pcm_float, dtype=np.float32).flatten()
        samples = samples - np.mean(samples)
        rms = float(np.sqrt(np.mean(np.square(samples)) + 1e-12))
        with self._lock:
            mic = self._mics.get(device_index) if device_index is not None else None
            noise_floor = mic.noise_floor if mic else 0.002
            if rms < noise_floor * 1.6:
                noise_floor = 0.92 * noise_floor + 0.08 * max(rms, 0.0005)
            else:
                noise_floor = 0.995 * noise_floor + 0.005 * max(rms, 0.0005)
            snr_db = float(20.0 * math.log10(max(rms, 1e-6) / max(noise_floor, 1e-6)))
            vad_active = (rms >= self.vad_rms_min) and (snr_db >= self.vad_snr_threshold_db)
            if mic is not None:
                mic.last_rms = rms
                mic.noise_floor = noise_floor
                mic.snr_db = max(-10.0, min(60.0, 0.7 * mic.snr_db + 0.3 * snr_db))
                mic.vad_active = vad_active
            self._current_level = 0.6 * self._current_level + 0.4 * min(1.0, max(0.0, rms / 0.15))
        return rms, snr_db, vad_active

    def normalize_voice_audio(self, pcm_float):
        if np is None or pcm_float is None or len(pcm_float) == 0:
            return pcm_float
        audio = np.asarray(pcm_float, dtype=np.float32).flatten()
        audio = audio - np.mean(audio)
        rms = float(np.sqrt(np.mean(np.square(audio)) + 1e-12))
        if rms > 1e-5:
            gain = min(18.0, self.target_rms / rms)
            audio = np.clip(audio * gain, -0.98, 0.98)
        return audio

    def record_best_utterance(self, duration_sec: float = 3.2):
        if np is None:
            return None, None
        self.refresh_devices()
        with self._lock:
            if self._mode == "manual" and self._selected_index in self._mics:
                candidates = [self._mics[self._selected_index]] + [
                    m for m in self._mics.values() if m.index != self._selected_index and m.healthy
                ]
            else:
                candidates = sorted(
                    [m for m in self._mics.values() if m.healthy],
                    key=lambda m: (self._is_preferred_hardware_mic(m.name), m.snr_db, m.is_default),
                    reverse=True,
                )
        if not candidates:
            return None, None

        if self.multi_mic_enabled and len(candidates) >= 2 and self._mode == "multi":
            active_set = candidates[:3]
            results = []
            lock = threading.Lock()

            def _worker(m: MicrophoneInfo) -> None:
                data = self._capture_from_device(m, duration_sec)
                if data is not None and len(data) > 0:
                    _, snr_db, vad = self.analyze_frame(data, m.index)
                    score = snr_db + (8.0 if vad else 0.0) + (4.0 if self._is_preferred_hardware_mic(m.name) else 0.0)
                    with lock:
                        results.append((score, data, m))
                else:
                    with self._lock:
                        m.healthy = False

            threads = [threading.Thread(target=_worker, args=(m,), daemon=True) for m in active_set]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=duration_sec + 1.5)
            if results:
                results.sort(key=lambda x: x[0], reverse=True)
                _, best_audio, best_mic = results[0]
                with self._lock:
                    self._selected_index = best_mic.index
                    self._last_active_mic_name = best_mic.name
                return self.normalize_voice_audio(best_audio), best_mic

        for m in candidates:
            data = self._capture_from_device(m, duration_sec)
            if data is not None and len(data) > 0:
                self.analyze_frame(data, m.index)
                with self._lock:
                    self._selected_index = m.index
                    self._last_active_mic_name = m.name
                return self.normalize_voice_audio(data), m
            with self._lock:
                m.healthy = False
        return None, None

    def _capture_from_device(self, mic_info: MicrophoneInfo, duration_sec: float):
        total_samples = int(self.sample_rate * duration_sec)
        if sd is not None and mic_info.backend == "sounddevice":
            try:
                rec = sd.rec(
                    frames=total_samples,
                    samplerate=self.sample_rate,
                    channels=1,
                    dtype="float32",
                    device=mic_info.index,
                    blocking=True,
                )
                return np.asarray(rec, dtype=np.float32).flatten()
            except Exception:
                return None
        return None


GLOBAL_AUDIO_MANAGER = AudioManager()
'@

[System.IO.File]::WriteAllText("$jarvisModDir\audio_manager.py", $audioManagerPy, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "  -> C:\JARVIS\jarvis\audio_manager.py instalado com sucesso!" -ForegroundColor Green

# ------------------------------------------------------------------------------
Write-Host "`n[4/5] Gravando contexto permanente em C:\JARVIS\GEMINI.md..." -ForegroundColor Cyan
$geminiMd = @'
# Regras Permanentes do Projeto JARVIS (Gabriel)

- **DiretÃ³rio Oficial:** `C:\JARVIS`
- **InicializaÃ§Ã£o PÃ³s-Login:** Abertura imediata (0sâ€“2s), sem delays artificiais de 25s.
- **Desbloqueio e Ãudio (`jarvis/audio_manager.py`):**
  - Detectar todos os microfones disponÃ­veis no Windows e medir SNR/VAD.
  - Permitir migrar de microfone pela interface (`bloqueio.html`) e via API (`/api/microfones`, `/api/microfones/selecionar`), com failover automÃ¡tico (hot-swap).
  - Suportar modo Multi-Microfone (`mode="multi"`), escolhendo o canal com melhor SNR sem misturar Ã¡udios fora de sincronia.
  - Normalizar o Ã¡udio capturado (`normalize_voice_audio`) e calibrar o limiar de verificaÃ§Ã£o de voz e STT para que a voz cadastrada de Gabriel seja reconhecida de primeira na tela de bloqueio.
- **Testes:** Manter todos os testes automatizados passando apÃ³s qualquer alteraÃ§Ã£o.
'@
[System.IO.File]::WriteAllText("C:\JARVIS\GEMINI.md", $geminiMd, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "  -> C:\JARVIS\GEMINI.md atualizado!" -ForegroundColor Green

# ------------------------------------------------------------------------------
Write-Host "`n[5/5] Executando o Gemini CLI em modo autÃ´nomo (--yolo) para integrar servidor.py, bloqueio.html e validar testes..." -ForegroundColor Cyan
Set-Location "C:\JARVIS"

$prompt = "O modulo jarvis/audio_manager.py ja foi criado em C:\JARVIS\jarvis\audio_manager.py. Agora faca tudo automaticamente sem pedir confirmacao: 1) Inspecione jarvis/servidor.py, jarvis/__main__.py, os arquivos de voz/bloqueio e jarvis/interface/bloqueio.html. 2) Integre o GLOBAL_AUDIO_MANAGER de jarvis.audio_manager nas rotas do servidor.py (adicione GET /api/microfones e POST /api/microfones/selecionar para alternar entre microfone especifico ou modo multi-microfone) e conecte um seletor visual de microfone + modo Multi-Mic no HUD de bloqueio.html. 3) Corrija o fluxo de desbloqueio por voz para usar a normalizacao de audio (normalize_voice_audio), ajuste a tolerancia/threshold de comparacao de voz/frase para reconhecer a voz cadastrada sem falsos negativos e mostre feedback em tempo real na tela. 4) Verifique scripts de inicializacao para garantir atraso zero (0s) no pos-login. 5) Rode pytest / testes automatizados para validar que tudo passa."

gemini -p $prompt --yolo
#>
