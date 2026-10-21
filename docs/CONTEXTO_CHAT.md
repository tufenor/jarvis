Estou construindo o JARVIS, um assistente de voz em português que roda no meu
Windows (C:\JARVIS) e opera o PC e uma placa ESP32-S3. Quem escreve o código é
o Claude Code (ou o Codex) direto na minha máquina; você não vê os arquivos,
então trabalhe só com o que está aqui e me peça o conteúdo de um arquivo quando
precisar.

O QUE JÁ FUNCIONA (testado em 21/10/2026)
- Aplicativo de janela (pywebview) com "centro de comando": painel industrial
  escuro, um acento ciano, núcleo animado que muda de FORMA por estado
  (repouso = anel; ouvindo = anel + feixe; pensando = esfera de partículas;
  executando = raios; respondendo = anel ondulando; erro = anel partido vermelho).
- Microfone sempre aberto: Silero VAD + faster-whisper "small" na GPU
  (GTX 1060, int8, ~0,3–0,5 s por frase). Só reage quando ouve "Jarvis".
  "Jarvis, abre o Google" numa frase só funciona.
- Cérebro: Claude Haiku 5.5 pela API (alternativa local: Ollama qwen3.5:4b).
- Ferramentas (lista fechada, sem "executar comando livre"): hora/data, abrir
  programa da lista, abrir site, pesquisar no Google, ler sensores da placa,
  acordar PC, suspender PC (só com "sim" falado), mudar a janela de monitor.
- Conversa contínua: depois do primeiro "Jarvis" o microfone segue valendo (30 s de silêncio
  fecham); se eu falo por cima, ele para de falar. Reconhece quem fala (cadastro por voz:
  "Jarvis, aprende minha voz"); só a impressão é guardada, nunca o áudio.
- Janela fica no monitor 2 em repouso, vem pro 1 quando chamo; "muda de tela"
  e "chega pra lá" trocam na hora.
- Voz: Piper pt-BR (faber) com leve efeito "de IA". Quero o estilo do JARVIS
  dublado pelo Eduardo Borgerth, mas SEM clonar a voz dele (direito de
  personalidade) — só vozes de licença aberta.
- ESP32 no Wi-Fi (192.168.0.7) com só DHT11 (temperatura/umidade) e PIR
  (movimento). Às vezes o servidor HTTP dela para de responder (não investigado).
- Agente de energia no PC (porta 8765, token) para suspender; Wake-on-LAN pela placa.

REGRAS DO PROJETO
- Ferramentas gratuitas/open source do GitHub, rodando local; nada pago sem avisar.
- Nada de ferramenta que roda comando arbitrário; ações que mudam a máquina
  pedem confirmação; resposta fora do formato = "não entendi", nunca chute.
- Segredos (chave da API, token) nunca em código, chat ou git.

O QUE FALTA (etapa 4)
1. Login no painel (hoje qualquer um no Wi-Fi abre).
2. Acesso de fora de casa pelo celular via Tailscale (com microfone do celular).
3. Subir sozinho com o Windows e reconectar se cair.
4. Suspensão: preciso rodar "powercfg -h off" como administrador.
5. Entrar no PC sem digitar senha depois de acordar (Windows Hello ou
   "exigir entrada após ausência: Nunca") — decisão minha.
6. Investigar a ESP32 instável. 7. Talvez Stream Deck.

O que eu quero de você agora: [ESCREVA AQUI]
