# AGENTS.md — contexto para o Codex (e qualquer agente) continuar o JARVIS

Leia isto inteiro antes de mexer. Depois leia `docs/BRIEFING.md` (o pedido
original do usuário) e o fim de `PROJECT_STATUS.md` (histórico, mais recente
no fim). Responda e escreva **sempre em português do Brasil**.

## O que é

Assistente pessoal de voz que roda no Windows do usuário e opera o PC e uma
placa ESP32-S3. Fluxo: o usuário diz **"Jarvis"** → o microfone (sempre aberto)
reconhece → transcreve → o cérebro (Claude Haiku 5.5 pela API) escolhe uma
ferramenta → executa → responde falando. Uma janela de aplicativo (o "centro
de comando") mostra o sistema vivo, com um núcleo animado que muda de forma
conforme o estado.

## Como rodar

```bat
INICIAR_JARVIS.bat                 :: aplicativo completo (janela + microfone + voz)
.venv\Scripts\python.exe -m jarvis --servidor   :: só o painel em http://localhost:8080
.venv\Scripts\python.exe -m unittest discover -s tests   :: testes (153, todos verdes)
```

- Python 3.12 em `C:\JARVIS\.venv`. Dependências em `jarvis/requirements.txt`.
- Não existe pytest no venv; use `unittest`.
- Só um JARVIS por vez (porta 8080). Para derrubar: feche a janela (Alt+F4),
  ou mate o processo que escuta na 8080.
- Quedas ficam em `C:\JARVIS\jarvis.log` (fora do git).
- `GET /api/diagnostico` mostra o estado do microfone e do Whisper.

## Mapa do código (`jarvis/`)

| Arquivo | Papel |
|---|---|
| `__main__.py` | Sobe servidor (thread) + janela pywebview (thread principal) + voz |
| `servidor.py` | FastAPI: interface estática, WebSocket `/ws`, `/api/comando`, `/api/acao/*`, vigias da placa/sistema/janela |
| `estado.py` | `Painel`: estado central; manda o retrato inteiro por WebSocket a cada mudança. Alertas são derivados, não guardados |
| `agente.py` | Laço pedido → cérebro → ferramentas → resposta; confirmação de ação perigosa; "não entendi"; chamado por voz; comandos de tela por regex |
| `cerebro.py` | `CerebroAnthropic` e `CerebroOllama` atrás da mesma interface (`falar`, `devolver`, `marcar`, `desfazer`) |
| `ferramentas.py` | Ferramentas permitidas (lista fechada) + validação de argumentos |
| `ouvinte.py` | Microfone sempre aberto: Silero VAD → faster-whisper (GPU) → só reage se ouvir "Jarvis"; `DetectorEco` decide quando alguém interrompe a fala do JARVIS |
| `ambiente.py` | Captura o som que SAI do PC (loopback) e descarta o que o microfone ouviu dele |
| `locutores.py` | Quem está falando (impressão de voz, sherpa-onnx); cadastro em `dados/vozes.json` |
| `fala.py` | Voz: Piper pt-BR + tratamento leve "de IA" |
| `janela.py` | Janela sem moldura; troca de monitor |
| `placa.py` | Cliente HTTP da ESP32 (192.168.0.7) |
| `skills.py` | Carrega `skills/*/skill.py`; liga/desliga por voz; permissão por voz |
| `narrador.py` | Fala frase a frase enquanto o modelo ainda gera o resto |
| `simulador.py` | Agente simulado (base do `Agente`; modo `cerebro.tipo = "simulado"`) |
| `interface/` | `index.html`, `estilo.css`, `app.js`, `nucleo.js` (canvas) |
| `config.json` | Tudo que é ajustável: cérebro, voz, microfone, telas, programas permitidos |

Fora de `jarvis/`: `scripts/pc_agent.py` (agente de energia, porta 8765, sobe
com o Windows via `agente/`), `firmware/micropython/` (código da ESP32),
`tests/`, `docs/`. `_lixeira/` é o esboço antigo, aguardando o usuário apagar.

## Regras que NÃO podem ser quebradas

1. Ferramentas são específicas e limitadas: programas só da lista
   `config.json → programas`; sites só http/https (`normalizar_site`); arquivos
   só nas pastas pessoais; apagar só para a Lixeira.
   **EXCEÇÃO ÚNICA, decidida pelo usuário em 21/10/2026:** `skills/comando` roda
   comando livre, mas SEMPRE com confirmação falada, sem shell (shlex), com lista
   de recusa para destrutivos e tempo máximo. Não afrouxar esses freios sem ele mandar.
2. Ação que muda o estado da máquina (suspender, desligar) só roda depois de
   "sim" explícito do usuário (`Ferramenta.perigosa=True`).
3. Resposta do modelo fora do formato → JARVIS diz que não entendeu. Nunca chutar.
4. Histórico do cérebro: só **cortar o fim** (`desfazer`), nunca editar o meio —
   a API da Anthropic exige o histórico exatamente como veio (inclusive blocos
   de raciocínio).
5. Segredos: chave da API em `C:\JARVIS\.env` (`ANTHROPIC_API_KEY=`), token do
   agente em `agente/TOKEN.txt`. Ambos fora do git. Nunca imprimir, logar ou
   commitar. **Atenção:** `firmware/micropython/main_network.py` tem o token
   escrito e está no git local — não fazer push para repositório remoto antes
   de tirar o token de lá.
6. Voz: **não clonar a voz de pessoa real** (o usuário quer o estilo do JARVIS
   dublado por Eduardo Borgerth; só estilo, com vozes de licença aberta).
7. O usuário prefere ferramentas **gratuitas/open source do GitHub, rodando
   local**. Não encaminhar para serviço pago sem dizer claramente.
8. Teste antes de dizer que funciona; se não testou, diga. Mantenha os testes verdes.

## Armadilhas já descobertas (custaram horas)

- **.bat:** nunca use blocos entre parênteses (`if ... ( ... )`); use `goto` e
  rótulos. Salve com CRLF.
- **GPU (GTX 1060 6 GB, Pascal):** sem float16 eficiente → Whisper com
  `compute_type="int8"`. O ctranslate2 não acha `cublas64_12.dll` dos pacotes
  pip `nvidia-*` → `ouvinte.preparar_cuda()` põe as pastas no PATH. Sem isso,
  cai para CPU (3,8 s por frase em vez de 0,3 s).
- **Microfone Realtek:** voz chega com pico ~0,05; sem normalizar o trecho o
  Whisper transcreve outra coisa. Use o dispositivo MME (hostapi 0), que
  converte para 16 kHz.
- **Teste por alto-falante não serve:** voz sintética tocada no alto-falante
  chega abafada ao microfone e o Whisper erra. Com voz humana funciona.
- **pywebview:** mover a janela antes do evento `shown` não tem efeito.
- **ESP32-S3:** some do USB ao resetar (espere a COM voltar); I2C do LCD só com
  `SoftI2C` a 100 kHz; não varrer GPIO em massa; pino 5V da placa não entrega
  corrente. O servidor HTTP da placa às vezes para de aceitar conexão
  (pendência aberta, causa não investigada).
- **API Anthropic:** modelo `claude-haiku-5-5`, `output_config.effort="low"`;
  não use `tool_choice` forçado nem `thinking: disabled` (erro 400 nesse modelo).
  Com `strict: true` a API **recusa `minimum`/`maximum`** e aceita **no máximo 20
  ferramentas strict** — as duas coisas derrubam TODO pedido com 400. Quem decide
  onde pôr strict é `cerebro.montar_ferramentas_da_api()`; `tests/test_skills.py`
  pega isso localmente. A garantia de argumento válido é `ferramentas.validar()`,
  que roda em toda chamada — strict é só otimização.
  Quando as ferramentas passarem de ~40, migrar para tool search (`defer_loading`).
- Escrever regex por heredoc/script: cuidado com `\b` virando caractere de
  backspace (aconteceu em `agente.py`).

- **Loopback:** `sounddevice` 0.5.6 NÃO faz loopback no Windows; use `soundcard`.
  Nunca use `sd.play()` junto com `sd.rec()` — brigam pelo estado global e a gravação
  sai corrompida (pico 2000 em vez de 0,2). Use OutputStream/InputStream.
- **Comparar áudios:** compare o ENVELOPE em dB, não a forma de onda, e ache o atraso
  por correlação. E não basta correlação alta: meça quanto do microfone é EXPLICADO
  pela fonte, senão uma pessoa falando por cima passa como se fosse a fonte.
- **Interrupção:** impressão de voz NÃO distingue o eco do JARVIS de outra pessoa
  (medido: 0,71–0,81 vs 0,59–0,81). Use energia vs. referência (`DetectorEco`).
  Teste com eco gravado de verdade, nunca só com síntese digital.
- **Conversa:** depois do primeiro "Jarvis" o microfone segue valendo até 30 s
  de silêncio; "obrigado/tchau" encerra.

## Estado atual (21/10/2026)

- Etapas 1, 2 e 3 do briefing prontas e aprovadas (painel, cérebro +
  ferramentas, voz + aplicativo). Commits no git local (`git log`).
- Placa: só DHT11 (GPIO6) e PIR (GPIO7) ligados; luz desligada por config.
- Voz atual: `pt_BR-faber-medium` (amostras em `amostras_voz/`, fora do git);
  usuário ainda vai escolher entre faber, cadu e jeff.

## Próximo trabalho (etapa 4 — combinado com o usuário)

1. **Login no painel** antes de qualquer acesso externo (hoje qualquer um no
   Wi-Fi abre o painel e manda comandos).
2. **Acesso de fora de casa** via Tailscale (o usuário instala e cria a conta;
   agente não cria contas). Com HTTPS (`tailscale serve`) dá para usar o
   microfone do celular pelo navegador.
3. **Subir com o Windows** e reconectar sozinho (placa, rede, cérebro).
4. **Suspensão:** o usuário precisa rodar `powercfg -h off` como admin.
5. **Senha ao acordar:** nenhum programa digita na tela de bloqueio. Opções ao
   usuário: "exigir entrada após ausência: Nunca" ou Windows Hello. Decisão dele.
6. Investigar a ESP32 que alterna online/offline.
7. Stream Deck: perguntar ao usuário se ele tem um.

## Como registrar o que fizer

Acrescente uma seção datada no fim de `PROJECT_STATUS.md` (o que mudou, o que
foi testado, o que ficou pendente) e faça commit com mensagem em português.
