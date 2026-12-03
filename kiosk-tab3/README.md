# JARVIS Kiosk — Tab 3 (SM-T211)

APK Android para o Samsung Galaxy Tab 3 7" (SM-T211, Android 4.2, API 17).  
Abre o painel JARVIS OS em tela cheia como **tela inicial do sistema** (launcher/kiosk).

## Funcionalidades

| Recurso | Detalhe |
|---|---|
| **Splash HUD** | Animação de entrada estilo arco reator (3 s) |
| **WebView full-screen** | Sem barra de status, sem zoom, sem barra de navegação |
| **Launcher** | Registrado como tela inicial do Android (substitui launcher padrão) |
| **Autostart** | Liga automaticamente após reboot via `BOOT_COMPLETED` |
| **Tela de erro** | Exibe botão "Tentar novamente" quando o PC não responde |
| **Configurações** | 5 toques no canto superior direito → tela para alterar a URL |
| **HTTP local** | Cleartext permitido para redes Wi-Fi locais |

## Requisitos

- Android **4.2+** (API 17) — testado no SM-T211
- PC com JARVIS rodando na porta **8080** na mesma rede Wi-Fi

## Build

```bash
cd kiosk-tab3
./gradlew assembleDebug
# APK gerado em: app/build/outputs/apk/debug/app-debug.apk
```

Para release assine com seu keystore:

```bash
./gradlew assembleRelease
```

## Instalação no Tab 3

1. Ative **Fontes desconhecidas** em Ajustes → Segurança.
2. Transfira o APK via USB ou Wi-Fi e instale.
3. Pressione Home → selecione **JARVIS** → "Sempre".
4. Na primeira abertura, configure a URL do painel (IP do seu PC).

## Configuração da URL

- Padrão: `http://192.168.0.100:8080`
- Para alterar: toque **5 vezes** no **canto superior direito** da tela principal.

## Estrutura

```
kiosk-tab3/
├── app/src/main/java/com/jarvis/kiosk/
│   ├── SplashActivity.kt    # Animação de entrada
│   ├── JarvisHudView.kt     # View customizada com HUD Canvas
│   ├── KioskActivity.kt     # WebView principal (modo kiosk)
│   ├── BootReceiver.kt      # Autostart no boot
│   └── SettingsActivity.kt  # Configuração da URL
└── app/src/main/res/
    └── xml/network_security_config.xml  # Permite HTTP local
```
