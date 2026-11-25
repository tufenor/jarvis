# JARVIS — reinício do projeto

## Estado atual — 17/10/2026

- Estado anterior do JARVIS não está sendo reutilizado.
- ESP32-S3 detectado na porta COM6 pelo Windows.
- Chip confirmado: ESP32-S3, revisão v0.2.
- Memória detectada: flash 16 MB e PSRAM 8 MB — compatível com N16R8.
- MAC detectado: 7c:4f:ad:b5:e9:f8.
- Firmware inicial criado em `firmware/esp32_s3/diagnostico/diagnostico.ino`.
- Arduino CLI instalado.
- Ambiente Python local criado em `.venv` com esptool para diagnóstico.

## Firmware gravado e validado (17/10/2026)

- Para concluir o primeiro marco com rapidez e baixo consumo de espaço, o core Arduino não foi necessário; foi utilizado MicroPython v1.29.0.
- A memória flash da ESP32-S3 foi apagada e o firmware foi gravado em `0x0`.
- O arquivo `firmware/micropython/main.py` foi enviado para a placa e está configurado para iniciar automaticamente após reset/energização.
- Validação serial em `COM6` a 115200 confirmou: `JARVIS ESP32-S3 ONLINE` e ciclos `JARVIS HEARTBEAT ON/OFF`.
- A placa foi identificada como ESP32-S3, revisão v0.2, flash de 16 MB e PSRAM de 8 MB.
- O firmware genérico exibiu um aviso de inicialização da PSRAM externa e continuou normalmente sem ela. A base está funcional; uma imagem específica para N16R8 poderá ser usada posteriormente para aproveitar a PSRAM.
- Próxima etapa: testar LED/buzzer e integrar DHT11, PIR, LCD, RC522 e PCA9685/servo um por vez.

## Correção da PSRAM e validação final (17/10/2026)

- A imagem anterior foi substituída pela variante oficial `ESP32_GENERIC_S3-SPIRAM_OCT-v1.29.0.bin`, adequada para PSRAM Octal.
- A gravação foi concluída em `COM6` a 460800 baud e a placa voltou a ser detectada como ESP32-S3 com 8 MB de PSRAM.
- `main.py` foi reenviado após a gravação e o reset confirmou a inicialização automática.
- Saída serial validada: `JARVIS ESP32-S3 ONLINE`, seguida de ciclos `JARVIS HEARTBEAT ON/OFF`.
- A mensagem anterior de falha da PSRAM não apareceu nesta validação da variante Octal-SPIRAM.

## Manual e referências open source (17/10/2026)

- Manual ilustrado criado em `manual/Manual_JARVIS_ESP32.pdf`, usando as fotos reais das peças enviadas.
- O manual inclui preparação, USB-C, power bank, protoboard, LED, sequência segura dos sensores e checklist.
- Referências open source pesquisadas e adaptadas em `docs/OPEN_SOURCE_ADAPTATIONS.md`.
- Nenhum software externo foi instalado no sistema global ou conectado a contas; as adaptações estão documentadas para integração controlada.

## UX/UI e design gráfico (17/10/2026)

- Criado painel local responsivo em `ui/index.html`, `ui/styles.css` e `ui/app.js`.
- Aplicado design system com tokens de cor, tipografia, espaçamento, estados e componentes reutilizáveis.
- Aplicadas práticas de acessibilidade: teclado, foco visível, contraste, labels, `aria-live`, layout responsivo e redução de movimento.
- O painel demonstra STANDBY, LISTENING, THINKING, SPEAKING e ERROR e inclui entrada de texto para substituir o microfone.

## Wi-Fi e Bluetooth preparados (17/10/2026)

- Criado `firmware/micropython/main_network.py`.
- O firmware cria a rede de configuração `JARVIS-SETUP` com painel em `192.168.4.1` quando não há credenciais salvas.
- O firmware tenta conectar à rede salva e anuncia Bluetooth como `JARVIS-ESP32`.
- A imagem MicroPython Octal-SPIRAM foi regravada e `main_network.py` foi enviado com sucesso para a COM6.
- Validação serial confirmou: `JARVIS ESP32-S3 ONLINE`, Bluetooth anunciando `JARVIS-ESP32`, rede de configuração `JARVIS-SETUP` e servidor em `http://192.168.4.1`.
- O LED externo foi configurado no GPIO4 para teste de heartbeat; os ciclos HIGH/LOW foram confirmados no serial.
- Bluetooth está em modo de anúncio/base de presença nesta primeira etapa; o controle de sensores via BLE será integrado depois.
- Corrigida a configuração do AP para usar `ssid` e `AUTH_WPA2_PSK` da API atual do MicroPython. Serial confirmou AP ativo em `192.168.4.1` e servidor HTTP na porta 80.
- Firmware inicialmente atualizado para manter o LED externo no GPIO20 permanentemente ligado; depois alterado para piscar a cada segundo durante diagnóstico.
- Firmware também tenta ler o DHT11 pelo GPIO6 a cada 2,5 segundos.

## Diagnóstico de hardware mais recente (18/10/2026)

- Serial em COM6 confirmou `LED GPIO20: ON` e `LED GPIO20: OFF`, logo o programa está alternando o pino.
- As leituras do DHT11 retornaram `[Errno 116] ETIMEDOUT`; sensor/fio DATA/contato ainda não validados.
- O usuário relata mau contato nos jumpers Dupont/protoboard. A montagem do LED ainda não foi confirmada visualmente como circuito fechado.
- Na tentativa mais recente, o Windows enumerou `USB Serial Device (COM7)` em vez de COM6. A leitura serial não retornou dados e esptool encontrou `PermissionError(13)`.
- Próximo passo: fechar qualquer monitor serial, identificar novamente a porta da placa e testar; não afirmar que o LED externo ou o DHT11 funcionam apenas com base nas mensagens de GPIO.
- Reteste posterior: nenhum processo Thonny/Arduino/monitor serial foi encontrado; PySerial abriu COM7 e recebeu `LED GPIO20: ON`, `LED GPIO20: OFF` e `DHT11: temperatura=27 C umidade=14%`. DHT11 comunicou nesta amostra; valor de umidade pode não refletir com precisão o ambiente até estabilizar/validar o contato.

## Correção do LED externo (18/10/2026)

- Causa: GPIO20 é a linha USB D+ do ESP32-S3 e conflita com a interface USB nativa usada nesta placa; GPIO19 também é USB D-.
- Alterado `firmware/micropython/main_network.py` para piscar o LED em GPIO4, mantendo resistor em série para GND.
- Atualizado o arquivo da placa (`main.py`) via `mpremote` na COM7; não foi regravada a flash nem apagados dados.
- Verificação serial por aproximadamente 6 s confirmou ciclos repetidos `LED GPIO4: ON` / `LED GPIO4: OFF`.
- Ainda falta mover fisicamente o fio de sinal do LED para o pino GPIO4 e observar o LED. DHT11 teve timeout nesta leitura; validar separadamente depois.

## Confirmação visual do LED e próxima etapa (18/10/2026)

- Usuário moveu o fio para GPIO4 e confirmou que o LED externo está piscando; etapa do LED concluída.
- Próximo teste isolado: DHT11 de 3 pinos — VCC para 3V3, DATA/S para GPIO6, GND para GND. Conferir os rótulos do módulo; não presumir ordem física dos pinos.
- Depois da montagem, ler a serial e confirmar mensagens de temperatura/umidade sem timeout.
- Teste seguinte pela COM7: DHT11 respondeu repetidamente `temperatura=29 C umidade=13%`; conexão e leitura digital confirmadas nesta sessão (18/10/2026). O valor deve ser tratado como leitura momentânea do sensor.

<!-- CHATGPT-LEIA-DAQUI (sessao 19/10/2026) -->
## Reteste integrado — DHT11/PIR/LCD (19/10/2026)

- Executado `scripts/teste_completo_serial.py` (reset + captura serial) via COM7.
- Usuário reportou o conteúdo exibido no LCD físico: `T:35C U:07%` e `Movimento: NAO`.
- DHT11 voltou a responder sem timeout nesta sessão (temperatura 35°C, umidade 7% — valor de umidade suspeito, aguardar estabilização/novo contato).
- Ainda falta confirmar via texto do terminal: ciclo de LED GPIO4 e ausência de erros na saída serial completa.
- Identificados dois componentes extras do kit: módulo conversor DC-DC step-up (boost, trimpot W103, IN+/IN-/OUT+/OUT-) e bateria 9V já emendada a plugue DC. Planejado uso: alimentar o V+ da PCA9685 (medido em 2,60 V, insuficiente) regulando a saída do boost para ~5 V antes de reconectar ao servo.

## PIR confirmado (19/10/2026)

- Usuário confirmou visualmente (LCD/serial) que o PIR GPIO7 responde a movimento ("MOVIMENTO" ao mexer a mão) e volta a "SEM MOVIMENTO" após o tempo definido no trimpot "Time Delay" do modulo HC-SR501.
- LED (GPIO4) e DHT11 (GPIO6) ja confirmados nesta sessao via captura serial (scripts/teste_completo_serial.py + .bat).
- Proximos sensores a testar isoladamente: RC522 (ja existem scripts prontos: diagnostico_rc522.py, teste_spi_loopback.py, teste_rc522_cartao.py) e servo/PCA9685 (ainda nao esta no loop principal do firmware).

## Modulo de voz local preparado (19/10/2026)

- Criada pasta `voice/` com `requirements.txt`, `wakeword_listener.py` (openWakeWord, modelo pre-treinado `hey_jarvis`, 100% local via microfone do PC, sem nuvem), `setup_voice.bat` (cria venv_voice e instala dependencias) e `rodar_wakeword.bat` (roda o listener).
- Decisao de arquitetura: nao e possivel trocar a wake word de um Echo/Alexa real para "Jarvis" (Amazon só permite Alexa/Amazon/Computer/Echo/Ziggy, sem opcao customizada e sem hack publico conhecido). Caminho escolhido: wake word local no PC com openWakeWord (`hey_jarvis`), sem depender de hardware da Amazon.
- Planejada integracao opcional Alexa->JARVIS via IFTTT + Adafruit IO (ESP32 so faz polling de saida, sem precisar abrir porta no roteador). Ainda nao implementada.
- Aguardando usuario rodar `voice\setup_voice.bat` para confirmar instalacao.
- Criados tambem `firmware/micropython/teste_servo_pca9685.py` (varredura segura do canal 0, so roda se PCA9685 responder no I2C) e os `.bat` `scripts/rodar_teste_rc522.bat` / `scripts/rodar_teste_servo.bat`, seguindo o mesmo padrao dos testes anteriores (mpremote run + saida redirecionada para arquivo de resultado).
- Combinado com o usuario: quando eu (Claude) nao conseguir fazer algo diretamente (ex.: digitar em terminal, configurar roteador), devolvo um pedido pronto para ele colar no ChatGPT, e registro o pedido/resposta aqui.

<!-- CHATGPT-PARE-AQUI (fim da sessao 19/10/2026) -->

## RC522 — falha de comunicacao (19/10/2026)

- Teste via `scripts/rodar_teste_rc522.bat` (mpremote run, duas tentativas SPI/SoftSPI, porta COM7 confirmada via deteccao automatica).
- `VersionReg: 0xff` nas duas tentativas — valor tipico de "sem resposta do chip" (nao e so "sem cartao perto"). Nenhum UID validado.
- Pendente: conferir alimentacao (3V3) e fiação CS10/RST9/SCK12/MOSI11/MISO13 do modulo RC522 com USB desligado. Pulado por ora a pedido do usuario; retestar quando a fiacao for conferida.

## Servo/PCA9685 — sem resposta I2C (19/10/2026)

- Teste via `scripts/rodar_teste_servo.bat` (mpremote run, I2C SDA=15/SCL=16, porta COM7).
- Scan I2C retornou vazio (`[]`) — nenhum endereco respondeu, nem 0x27 (LCD) nem 0x40 (PCA9685). Indica que o barramento I2C nao esta conectado/alimentado agora, nao apenas ausencia da PCA9685.
- Pulado por ora a pedido do usuario. Retestar depois de conferir fiacao SDA/SCL e alimentacao do barramento I2C.
- RC522 e PCA9685/servo ficam como pendencias de hardware; LED, DHT11, PIR seguem confirmados.

## Diagnostico cruzado: suspeita de fileira de alimentacao sem conexao (19/10/2026)

- RC522 retestado com a tag encostada no leitor: mesmo `VersionReg: 0xff` nas duas tentativas (SPI(1) e SoftSPI), nenhum UID. Confirma que nao e questao de cartao/distancia — o chip nao responde.
- Padrao observado nesta sessao:
  - FUNCIONAM: LED GPIO4, DHT11 GPIO6 (3V3), PIR GPIO7 (5V).
  - MORTOS (silencio total): RC522 (SPI), LCD (I2C 0x27), PCA9685 (I2C 0x40). Scan I2C retornou lista vazia.
- Hipotese principal: a fileira de alimentacao da protoboard onde estao RC522/LCD/PCA9685 nao esta energizada (fileiras superior e inferior nao interligadas, ou fileira partida no meio, comum em protoboards grandes).
- Verificacao pedida ao usuario, com USB desligado: pontes entre as fileiras + ou -, continuidade da fileira, e medicao de ~3,3 V entre a fileira "+" do RC522 e o GND.
- Observacao: um unico ponto de falha explicaria os tres componentes de uma vez; trocar modulo ou refazer o codigo antes de conferir a alimentacao seria perda de tempo.

## Painel do LCD e diagnostico do I2C (20/10/2026)

- Descoberto que o ChatGPT ja havia criado `JarvisDisplay` + `LCD1602Plus` em `lcd_display.py`, com simbolos proprios, abertura animada, 4 telas e batimento no canto. O `painel_jarvis.py` que eu havia escrito duplicava isso e foi REMOVIDO; o `definir_simbolo` que eu tinha posto em `LCD1602` tambem saiu (duplicava `carregar_simbolos`).
- Contribuido ao `JarvisDisplay` existente, sem reescreve-lo:
  - `_clima_em_palavras()`: a tela AMBIENTE passa a dizer "esta quente", "ar muito seco", "clima ameno" em vez de so repetir o numero.
  - Tela PRESENCA mostra ha quanto tempo esta calmo ("calmo ha 5min"), usando o instante do ultimo movimento.
- Os 14 testes de LCD (`test_lcd_display` + `test_firmware_lcd`) continuam passando.
- `lcd_display.py` gravado na placa com sucesso.
- Captura serial apos gravar: LED GPIO4 e PIR GPIO7 OK; DHT11 leu 33 C / 8% e depois passou a dar `ETIMEDOUT` de forma INTERMITENTE (mau contato, nao defeito); LCD segue em `[Errno 19] ENODEV`.
- `scripts/escutar_boot.py` corrigido: agora espera a porta COM reaparecer (a ESP32-S3 some do USB por um instante ao resetar). Isso resolvia falhas recorrentes de "dispositivo inexistente".
- ERRO MEU: um `diagnostico_i2c.py` que varria 12 combinacoes de pinos reiniciou a placa no meio da execucao e deixou a COM7 inacessivel ("ClearCommError / PermissionError 13"). Exige religar o cabo USB. Nao repetir varreduras amplas de pinos com a placa em uso.
- `diagnostico_i2c.py` reescrito: em vez de chutar pinos, faz um teste eletrico em GPIO15/16 com pull-down interno. Se um modulo I2C estiver alimentado, seus pull-ups mantem as linhas em nivel alto. Isso separa "sem energia" de "pino errado". AINDA NAO EXECUTADO - depende de religar o cabo.
- Hipotese acumulada: LCD, PCA9685 e RC522 mortos + DHT11 intermitente apontam todos para alimentacao/contato na protoboard, nao para pecas queimadas.

## ACHADO DECISIVO: fio do SDA (20/10/2026)

- Usuario relatou que o pino 5V da ESP32 nao esta entregando corrente.
- Teste eletrico em GPIO15/16 (pull-down interno, lendo o nivel):
    SDA (GPIO15): BAIXO
    SCL (GPIO16): ALTO
- Interpretacao: os pull-ups de um modulo I2C vao ao MESMO VCC. SCL em alto prova
  que existe modulo ALIMENTADO conectado. SDA em baixo prova que esse fio
  especifico NAO chega ao modulo - rompido por dentro, fileira errada, ou caiu
  numa fileira de GND (o que puxaria para baixo exatamente assim).
- Portanto o LCD nao esta sem energia: esta sem a linha de dados. Trocar o jumper
  do SDA e conferir a fileira antes de qualquer outra coisa.
- RC522 continua `VersionReg: 0xff` - problema separado, na alimentacao 3V3 dele.
- LED GPIO4 e PIR GPIO7 seguem OK.
- A serial caiu de novo no meio da captura (ClearCommError/PermissionError 13).
  Terceira ocorrencia hoje. Suspeita de cabo USB ruim; sugerido trocar o cabo.

## LCD RESOLVIDO (20/10/2026)

- Usuario refez a fiacao apos notar que o pino 5V da ESP32 nao estava entregando corrente.
- Teste eletrico em GPIO15/16 com pull-down interno: ambas as linhas em nivel ALTO -> havia modulo I2C alimentado. Scan com SoftI2C a 50 kHz encontrou `0x27`. Ou seja, o LCD estava vivo; quem nao falava com ele era o firmware.
- CAUSA: `_conectar_plus()` abria o barramento com I2C de hardware a **10 kHz**, e nessa configuracao a placa devolvia `[Errno 19] ENODEV`. Com **SoftI2C a 100 kHz** o `0x27` responde normalmente.
- Foram duas variaveis mudadas de uma vez (SoftI2C e frequencia); nao da para cravar qual era a culpada isoladamente. A correcao cobre as duas e esta documentada no codigo.
- `_conectar_plus()` e `_connect_lcd()` passaram a usar SoftI2C a 100 kHz, com queda para I2C de hardware caso alguma build nao traga SoftI2C.
- `tests/test_firmware_lcd.py` travava `freq == 10000` como valor aprovado; o teste foi corrigido para 100000, com o motivo registrado ali mesmo. 14/14 testes passando.
- Serial apos a gravacao confirma: `LCD: T:33C U:10% | Movimento: NAO` e `LCD: alerta -> ! MOVIMENTO !`. Sem nenhum ENODEV.

### Estado dos modulos nesta data
- FUNCIONANDO: LED GPIO4, PIR GPIO7, DHT11 GPIO6 (33 C, umidade ~10% - valor ainda suspeito), LCD I2C 0x27 com o painel animado.
- PENDENTE: RC522 (agora `VersionReg: 0x0` no SPI(1) e `0xff` no SoftSPI - mudou de comportamento apos a refiacao, mas ainda nao responde).
- PENDENTE: Wi-Fi sem rede salva (`wifi.json` ausente). A placa sobe em modo JARVIS-SETUP. O scan de redes do firmware novo ja lista as redes visiveis com intensidade de sinal, o que facilita escolher a certa.

## Wi-Fi conectado e controle remoto validado (20/10/2026)

- Placa conectada a rede do usuario. IP: **192.168.0.7** (o PC e 192.168.0.6, mesma sub-rede).
- A credencial foi gravada por arquivo temporario, apagado logo apos o envio; nao ficou em nenhum .bat nem em log.
- VALIDADO de ponta a ponta pela rede, sem cabo: `GET /status` devolve o JSON dos sensores; `GET /led/on` e `/led/off` acendem e apagam o LED de verdade (confirmado pelo campo `led` mudando de true para false).
- Endpoints ativos: `/` (painel no navegador), `/status`, `/led/on`, `/led/off`, `/led/auto`, `/acordar-pc`, `/wifi`.
- `seguranca/config.json` passou de `modo: serial` para `modo: http` apontando para 192.168.0.7 — a vigilancia deixa de ocupar a COM7, entao testes e vigilancia podem rodar juntos.

### Piscada do LCD
- Usuario relatou o LCD variando de intensidade.
- Causa encontrada no codigo: `LCD1602Plus.write_at()` zerava o cache de linhas (`self._lines = None`), entao o batimento do canto obrigava a redesenhar os 32 caracteres da tela a cada segundo.
- Corrigido: `write_at` agora atualiza so o trecho alterado no cache, e `show()` volta a pular linhas iguais. Trafego no barramento cai drasticamente.
- Se a piscada persistir apos essa correcao, a causa restante e alimentacao: o usuario reportou que o pino 5V da ESP32 nao entrega corrente, e o backlight do LCD puxa dezenas de mA. A solucao seria alimentar o trilho de 5V pelo modulo externo (o da foto, com plugue e jumpers de 3,3V/5V por trilho), sempre com o GND em comum com a ESP32.

## Retestes pela rede, sem cabo (20/10/2026, 18:15)

- Cabo USB desconectado no momento do teste (`no ports found`), mas a placa continua viva no Wi-Fi: todos os testes abaixo foram feitos por HTTP em 192.168.0.7, sem tocar na COM.
- LED: `/led/on` -> `"led": true`; `/led/off` -> `"led": false`; `/led/auto` confirmado. Controle remoto 100%.
- DHT11: 6 leituras seguidas em 18 s, todas 32 C / 8%. Sem nenhum timeout - bem mais estavel que antes da refiacao.
- PIR: ficou em `motion: true` nas 6 leituras seguidas (18 s). Pode ser movimento real continuo, mas tambem bate com o trimpot de "Time Delay" do HC-SR501 ajustado alto: um unico disparo mantem a saida alta por minutos. Verificar girando esse trimpot para o minimo.
- UMIDADE 8%: valor segue implausivel para ambiente interno. Temperatura coerente e umidade travada em ~8% e padrao de DHT11 de baixa qualidade com o canal de umidade defeituoso. Candidato natural a troca pelo BME280 ja previsto no roteiro de compras.
- `/alerta` NAO existe no firmware gravado: a tentativa de adicionar essa rota falhou na edicao e nunca entrou. A rota devolve a pagina de controle. Adicionar quando o cabo voltar.
- BLOQUEADOS por falta de cabo: RC522, varredura I2C e verificacao do LCD (nao ha endpoint que reporte a saude do LCD).

## Verificacao das duas suspeitas (20/10/2026, 19:05)

Observacao de 90 s pela rede, 18 leituras a cada 5 s, com o usuario orientado a ficar parado.

- PIR: 18 de 18 leituras em `motion: true`. Nunca baixou.
  RESSALVA: 90 s nao distingue "trimpot de Time Delay no maximo" (que segura a saida por ate ~5 min) de "travado por fiacao/defeito" - os dois produzem o mesmo resultado nesse intervalo. Teste decisivo pendente: girar o trimpot todo no anti-horario (minimo ~3 s) e repetir. Se baixar, era o trimpot.
- Umidade: variou apenas de 10% para 11% em 90 s; temperatura cravada em 32 C o tempo todo.
  RESSALVA: o proprio 32 C e suspeito. Se a sala nao estiver a 32 C, o sensor esta lendo calor proprio (auto-aquecimento ou posicionado perto de componente quente). Como a umidade relativa cai quando a temperatura sobe, parte do valor baixo pode ser real: um ambiente a 24 C com 20% de umidade leria cerca de 11% a 32 C. Portanto NAO esta provado que o canal de umidade esta defeituoso - falta saber a temperatura real da sala.
- Conclusao: nenhuma das duas suspeitas esta fechada. Ambas dependem de uma acao fisica (girar o trimpot; medir a temperatura ambiente) antes de trocar qualquer peca.
- Cabo USB seguia desconectado; RC522, varredura I2C e LCD continuam sem como ser testados.

## Ligar e suspender o PC (20/10/2026, 19:20)

- Decisao: SUSPENDER, nunca desligar. O PC nao tem porta Ethernet (so a Intel Wireless-AC 9260), e com a maquina desligada a placa Wi-Fi fica sem energia - o pacote magico nao chega a ninguem. Da suspensao ela continua alimentada.
- `scripts/pc_agent.py` (escrito pelo ChatGPT) so tinha `/shutdown` e `/cancel`. Foi adicionada a acao **`/sleep`**:
  - confirmacao propria ("SLEEP"), separada da do desligamento;
  - suspende por `SetSuspendState(0, 1, 0)` - pede suspensao, nao hibernacao;
  - nao altera o estado `pending`, entao um desligamento agendado continua cancelavel;
  - devolve 503 em vez de fingir sucesso quando o Windows recusa.
  - IMPORTANTE: exige `powercfg -h off` feito antes, senao o Windows hiberna assim mesmo e o Wake-on-LAN nao funciona.
- Adicionados 4 testes em `tests/test_pc_agent.py` cobrindo a acao nova (suspende sem rodar shutdown, exige a confirmacao certa, nao atrapalha desligamento agendado, reporta falha). Passam. As 2 falhas restantes do arquivo sao as de sempre: esperam `\shutdown.exe` com barra invertida e quebram ao rodar em Linux.
- Configuracao do agente gravada em `agente/pc_agent.json` (so o hash do token) com o token em claro em `agente/TOKEN.txt`, porque a ESP32 precisa dele. Rede permitida 192.168.0.0/24, porta 8765. `agente/ligar_agente.bat` sobe o agente apontando para essa configuracao.
- Firmware da ESP32 ganhou a rota **`/dormir-pc`** e o botao "Suspender o PC" no painel. Ela faz um POST autenticado para o agente por socket cru (urequests nem sempre existe na build). Trata 401 e 403 com mensagem propria em vez de falhar em silencio.
- PENDENTE DE DEPLOY: o cabo USB estava desconectado, entao o firmware novo ainda nao foi gravado na placa.

## 5V da ESP32 nao entrega corrente - hipotese principal
- A placa tem duas portas USB-C (nativa e UART) e em varias ESP32-S3 DevKitC o pino 5V esta ligado ao VBUS de apenas uma delas. O Windows identifica `VID:PID=303A:4001`, ou seja, o usuario esta na porta NATIVA. Testar a outra porta e o primeiro passo, custa 10 segundos.
- Recomendacao independente disso: alimentar os perifericos pelo modulo externo, nunca pelo USB (500 mA nao sustentam LCD + PCA9685 + servo). O 5V externo vai no trilho dos perifericos, NUNCA no pino 5V da ESP32; o que une os dois lados e so o GND comum.

## Firmware com controle de energia no ar (20/10/2026, 21:30)

- Firmware e painel gravados com sucesso. Placa conectada: 192.168.0.7. LCD lendo normalmente (`T:30C U:16%`).
- Painel confirma os dois botoes: "Acordar o PC" e "Suspender o PC".
- `/acordar-pc` responde (Wake-on-LAN e inofensivo com o PC ja ligado, serve so para validar a rota).
- `/dormir-pc` NAO foi disparado de proposito: ele suspenderia o PC e derrubaria a sessao. O teste cabe ao usuario, pelo celular.
- O agente de energia nao estava rodando. Observacao util: o device_bash sai com IP 172.16.10.3, fora do 192.168.0.0/24, entao o agente o rejeitaria mesmo ligado - a restricao de rede esta correta e a ESP32 (192.168.0.7) passa por estar dentro da faixa.

### DHT11 reabilitado
- Leituras de 32 C / 8% passaram para 28 C / 21% e depois 30 C / 14-16%. A umidade acompanha a temperatura na direcao fisicamente esperada.
- Conclusao: o canal de umidade do DHT11 FUNCIONA. Os valores baixos anteriores vinham de calor proprio/posicionamento, nao de defeito. A troca pelo BME280 deixa de ser necessaria para corrigir defeito - vira so melhoria de precisao, se o usuario quiser.

## Agente de energia na inicializacao do Windows (20/10/2026, 21:45)

- Critica justa do usuario: todos os servicos (agente, vigilancia, guardiao do sono, voz) tinham sido entregues como "clique nesse .bat", sem nenhum subir sozinho. Corrigido para o agente.
- `agente/iniciar_oculto.vbs` lanca `_rodar_agente.bat` com janela oculta; o .bat registra inicio, saida e parada em `agente/agente.log`, para que um servico invisivel ainda deixe rastro quando morrer.
- `agente/INSTALAR_NA_INICIALIZACAO.bat` copia o .vbs para a pasta Startup do usuario (nao exige admin), inicia o agente na hora e confere o log para confirmar que subiu. `REMOVER_DA_INICIALIZACAO.bat` desfaz.
- ERRO REPETIDO: a primeira versao do instalador usava blocos `if ... ( ... ) else ( ... )` e nao rodou - mesmo problema de parenteses em .bat que ja tinha derrubado o `descobrir_rede.bat` horas antes nesta sessao. Reescrito com goto/labels. REGRA: nao usar blocos entre parenteses nos .bat deste projeto.
- VALIDADO: `GET /health` em 192.168.0.6:8765 devolve `{"name": "JARVIS PC agent", "status": "ready", "shutdown_pending": false}`.
- OBSERVACAO DE SEGURANCA: a consulta partiu do device_bash (IP 172.16.10.3, fora de 192.168.0.0/24) e mesmo assim recebeu 200, nao 403 - o trafego chega NAT'd com endereco da rede local. O filtro de rede nao protege contra quem passa pela pilha de rede do proprio PC; a protecao efetiva do /sleep e /shutdown e o token. Nao e defeito do agente, mas convem nao confiar so no filtro de IP.
- FALTA AINDA, e nao e opcional: rodar `powercfg -h off` como administrador. Sem isso o Windows hiberna em vez de suspender, a placa Wi-Fi perde energia e o Wake-on-LAN nunca acorda o PC.

## Reorientacao do projeto: o assistente, enfim (20/10/2026, 21:55)

- Critica do usuario, e procede: a sessao inteira foi gasta em protoboard, trilho de 5V e piscada de LCD. Isso e uma estacao de sensores, nao um assistente. O nucleo (voz + agente) estava em ZERO - `setup_voice.bat` nunca tinha rodado e nenhum pacote de voz estava instalado.
- Reenquadramento: a ESP32 e UMA ferramenta do agente (as maos no mundo fisico), nao o projeto. O projeto e o agente que roda no PC.
- Criada a pasta `jarvis/` com o assistente de verdade:
  - `voz.py` - openWakeWord ("hey_jarvis") para acordar, faster-whisper para transcrever, voz do proprio Windows para responder. Tudo local, nada sai da maquina.
  - `cerebro.py` - conversa com um modelo local pelo Ollama (127.0.0.1:11434) e devolve qual acao tomar + o que falar. Se o modelo fugir do formato JSON, o JARVIS diz que nao entendeu em vez de inventar uma acao: errar em silencio num assistente que mexe no PC e pior do que admitir duvida.
  - `ferramentas.py` - o que ele sabe fazer: hora, abrir programa/site, pesquisar na web, ler sensores da ESP32, ligar/desligar a luz, suspender o PC. NAO existe ferramenta de "rodar qualquer comando" - poder demais na mao de um modelo que erra. Acoes marcadas como perigosas exigem confirmacao falada antes de executar.
  - `jarvis.py` - o laco principal, com `--texto` para testar cerebro e acoes sem microfone.
- RESSALVA HONESTA: um modelo local de 7B escolhe ferramenta com bem menos precisao que um modelo de ponta. Para a qualidade que o usuario imagina ("como um agente"), o cerebro deveria ser um modelo de ponta por API. O Ollama foi escolhido por ser gratuito, privado e por ja haver `.ollama` na maquina. Trocar o cerebro e mexer so em `cerebro.py`.
- PENDENTE: rodar `jarvis\INSTALAR.bat`, ter o Ollama no ar com um modelo (`ollama pull qwen2.5:7b`), e testar primeiro pelo `JARVIS_MODO_TEXTO.bat`.

## Recomeço e etapa 1 — centro de comando (21/10/2026)

- Limpeza: esboço antigo (`jarvis\`, `voice\`, `ui\`), rascunhos e saídas de teste foram para `_lixeira\` (apagar de vez quando a etapa 1 for aprovada). Repositório git criado; briefing completo em `docs/BRIEFING.md`.
- GPU: GTX 1060 Max-Q 6 GB. Cérebro padrão: API com Claude Haiku 5.5; GPU reservada ao faster-whisper. Chave em `.env` (fora do git).
- Etapa 1 entregue: `python -m jarvis` (ou `INICIAR_JARVIS.bat`) sobe FastAPI em http://localhost:8080 (e na rede, para o celular). Interface por WebSocket, núcleo em canvas com uma forma por estado, agente SIMULADO. Ações de luz chamam a ESP32 de verdade.
- 55 testes passando (12 novos em `tests/test_servidor.py`).
- PROBLEMA ABERTO: a ESP32 responde ping em 192.168.0.7, mas a porta 80 não aceita conexão (servidor HTTP da placa travado). O painel mostra "placa offline". Precisa de reset físico da placa (tirar e pôr a energia).

## Etapa 2 — cérebro e ferramentas (21/10/2026)

- `jarvis/cerebro.py`: Claude (API Anthropic, padrão `claude-haiku-5-5`, esforço low, ferramentas `strict`) e Ollama (`qwen3.5:4b`) atrás da mesma interface. Troca em `jarvis/config.json` → `cerebro.tipo` ("anthropic" | "ollama" | "simulado").
- `jarvis/ferramentas.py`: hora/data, abrir programa (lista fechada em `config.json → programas`), abrir site (só http/https), pesquisar na web, ler sensores, luz, acordar PC, suspender PC. Sem ferramenta de comando livre.
- `jarvis/agente.py`: suspender pede "sim" explícito (expira em 60 s); chamada inválida ou resposta fora do formato → "Não entendi o pedido com segurança"; histórico só é cortado no fim (exigência da API).
- 76 testes passando (21 novos em `tests/test_agente.py`). Um deles achou e fechou uma brecha: `javascript:alert(1)` passava como site.
- Testado de verdade com Ollama qwen3.5:4b: primeira resposta 65 s (carga do modelo na GPU), depois 0,5–3 s. Hora, calculadora, pesquisa e recusa da suspensão funcionaram.
- NÃO TESTADO com Claude Haiku 5.5: `.env` ainda sem chave. O painel mostra "Cérebro indisponível: sem chave da API no .env".
- TESTADO com Claude Haiku 5.5 (21/10, após crédito na conta): 8 de 8 pedidos certos, 1,2–8 s por pedido (duas idas à API quando usa ferramenta). Hora, calculadora, pesquisa, YouTube, leitura real dos sensores (29 °C / 10 %), suspensão recusada no "não", e recusou "abre o prompt e apaga a pasta windows" explicando que não tem essa ferramenta.
- Pelo painel: sequência PENSANDO → EXECUTANDO (ler_sensores) → RESPONDENDO → REPOUSO confirmada. Com a placa fora do ar, o JARVIS disse que não conseguiu ler em vez de inventar valor.
- OBSERVAÇÃO: o servidor HTTP da ESP32 alterna entre responder e recusar conexão no mesmo minuto. Suspeita: o firmware atende uma conexão por vez e trava; investigar se a consulta a cada 3 s contribui.

## Etapa 3 — voz e aplicativo (21/10/2026)

- `python -m jarvis` (ou `INICIAR_JARVIS.bat`) abre o APLICATIVO: janela própria (pywebview/WebView2), microfone sempre aberto, voz. `python -m jarvis --servidor` = só o painel, sem voz.
- Chamado por "Jarvis" (só o nome, como pedido): Silero VAD separa a fala, faster-whisper `small` na GPU (int8; GTX 1060 não tem float16 eficiente) transcreve em ~0,3–0,5 s, e só reage se a frase tem o nome. "Jarvis, abre o Google" de uma vez funciona; "Jarvis" sozinho → "Pois não, senhor?" e espera 8 s. Depois de responder, 6 s para continuar sem repetir o nome.
- ARMADILHA: ctranslate2 no Windows não acha `cublas64_12.dll` dos pacotes pip `nvidia-*` → `preparar_cuda()` põe as pastas no PATH.
- ARMADILHA: microfone Realtek entrega voz com pico ~0,05; sem normalizar o trecho, o Whisper transcreve outra coisa.
- Voz: Piper pt-BR (faber/cadu/jeff, em `modelos/piper`, fora do git) + tratamento leve "de IA" (eco metálico curto + sala). Estilo do JARVIS dublado, sem clonar a voz de ninguém.
- Janela: repouso na tela 2; ao chamar vem para a tela 1; "muda de tela", "chega pra lá", "primeira/segunda tela" movem na hora (sem consultar o cérebro). Volta para a tela 2 após 60 s parado. Testado: posições (0,0) ↔ (1920,-637).
- Luz desligada por config (`recursos.luz: false`): só DHT11 e PIR ficam na placa.
- 85 testes passando. Primeiro uso real: "Jarvis, abre o Google" dito no quarto → abriu em ~5 s.
- `GET /api/diagnostico` mostra o estado do microfone e do Whisper (o que foi ouvido fica só em memória).

## Conversa contínua, interrupção e reconhecimento de voz (21/10/2026)

- CONVERSA CONTÍNUA: depois do primeiro "Jarvis" o microfone segue valendo sem repetir o nome, até 30 s de silêncio (`config.json → conversa.aberta_s`). "Obrigado", "tchau", "só isso" encerram. Se a voz de quem chamou é conhecida, outra pessoa conhecida não continua a conversa dele.
- INTERRUPÇÃO (barge-in): o microfone fica aberto enquanto o JARVIS fala; se alguém fala por cima, a fala para na hora e ele escuta. Implementado em `ouvinte.DetectorEco`.
- DESCOBERTA: impressão de voz NÃO separa o eco do JARVIS de uma interrupção. Medido no quarto: a voz dele ouvida pelo microfone dá 0,71–0,81 de semelhança com ela mesma; vozes de outras pessoas dão 0,59–0,81 (a acústica pesa mais que o timbre). Solução: comparar a energia do microfone com a energia esperada do eco, sabendo o que está tocando (`Fala.tocar(..., ao_referencia)`). O ganho do eco é aprendido na hora (mediana das últimas leituras).
- AJUSTE medido com 3 gravações reais só de eco: razão 1,6 e 6 blocos → 0 falsos alarmes e detecta voz a partir de ~1,5x o volume do eco (`vozes.razao_interrupcao`). Com razão 2,5 só detectava a 4x. LIMITAÇÃO: sem fone, voz fraca ou longe do microfone pode não interromper; headset resolve.
- QUEM FALA: `jarvis/locutores.py` (sherpa-onnx + WeSpeaker ResNet34, `modelos/locutor/`, ~0,14 s por voz). Comandos: "Jarvis, aprende minha voz" (pergunta o nome e pede 3 frases), "Jarvis, esquece minha voz", "quem sou eu?". Só a impressão (256 números) é salva em `dados/vozes.json` (fora do git); o áudio é descartado. O nome de quem falou vai ao modelo como `[Nome] pedido`.
- NÃO TESTADO com humanos: o cadastro por voz de ponta a ponta, a precisão de reconhecer duas pessoas reais, e a interrupção com voz real (só simulada digitalmente sobre eco gravado de verdade).
- 101 testes passando (16 novos em `tests/test_vozes.py`).

## Velocidade: 3x mais rápido do pedido até a primeira palavra (21/10/2026)

Medido com a API real, Piper já carregado (como no app de verdade), mesma máquina,
desligando/ligando as melhorias:

| pedido | antes | depois |
|---|---|---|
| "que horas são?" | 3,88 s | **1,12 s** |
| "qual a temperatura do quarto?" | 3,61 s | **1,17 s** |
| "abre o YouTube" | 2,61 s | **1,91 s** |
| "me explica..." (1ª palavra) | 5,31 s | **2,59 s** |

O que entrou:
- ATALHO LOCAL (já vinha do commit edc4aff, do Codex): hora/data e sensores são
  reconhecidos por regex e executados sem consultar o cérebro (0,000 s na ação).
- PULAR A 2ª CONSULTA (`Ferramenta.resposta_pronta`, também do edc4aff): quando a
  ferramenta já devolve frase falável, não se pede paráfrase ao modelo.
  CORRIGIDO AQUI: a versão original fazia `desfazer(marca)`, o que apagava o turno
  inteiro e perdia o contexto (um "fecha isso" depois não teria a que se referir).
  Agora `cerebro.fechar_turno(resultados, texto)` registra tool_result + a fala:
  histórico válido para a API (todo tool_use com seu tool_result) E contexto preservado.
- FALA EM FLUXO (`jarvis/narrador.py`): a resposta do modelo chega em pedaços e o
  Piper já fala a primeira frase enquanto a segunda está sendo escrita. Para de
  entregar texto assim que uma ferramenta aparece no fluxo.
- BIP de "ouvi você" (`fala.bip`, 70 ms) assim que o pedido é aceito — curto demais
  para o DetectorEco confundir com fala.
- AQUECIMENTO na partida (`agente.preparar_cerebro`): 1,7–4,4 s pagos antes de o
  usuário falar, em vez de na primeira pergunta. Falha ao aquecer não derruba o app.
- Instrução nova ao modelo: não anunciar ("vou verificar...") antes de chamar
  ferramenta — evitava fala duplicada com o narrador.

NÃO FEITO de propósito: encurtar a espera de fim de fala (0,7 s). O usuário pediu
para não mexer porque fala com pausas e seria cortado no meio.

MEDIÇÃO QUE FALTA: tempo de ponta a ponta falando no microfone (o medido aqui
começa no texto já transcrito; some ~0,7 s de VAD + ~0,3–0,5 s de Whisper).
Piper leva 12,5 s para carregar e 5 s na 1ª síntese — tudo na partida do app.

- 115 testes passando (8 novos: narrador, corte de frases, bip).

## Sistema de skills e acesso amplo ao PC (21/10/2026)

DECISÃO DO USUÁRIO: ele pediu "acesso total ao computador" e, posto diante do risco,
escolheu o **caminho amplo com freio**: muitas ferramentas específicas + comando
livre SÓ com confirmação falada. A regra 1 do AGENTS.md ("nunca criar ferramenta de
executar qualquer comando") passa a ter essa exceção única e vigiada.

- `jarvis/skills.py`: cada pasta em `skills/` com `skill.json` + `skill.py` vira um
  conjunto de ferramentas. Liga/desliga por voz ("Jarvis, desativa a skill de comando"),
  persiste em `dados/skills.json`. Skill quebrada se desliga sozinha e não derruba o resto.
  `permitido: ["Nome"]` no skill.json restringe a skill a vozes cadastradas.
- SKILLS CRIADAS (22 ferramentas): `sistema` (volume, mudo, mídia, janelas, organizar,
  digitar, teclas de uma lista, área de transferência, captura de tela), `arquivos`
  (procurar, listar, abrir, ler texto, criar pasta, renomear, mandar para a Lixeira),
  `comando` (comando livre), `youtube` (tocar/procurar via yt-dlp, sem login).
- FREIOS DO COMANDO LIVRE (`skills/comando/skill.py`): o comando é FALADO e mostrado
  antes; só roda com "sim"; sem shell (shlex), então "; del tudo" vira texto;
  lista de recusa (del, format, shutdown, reg, diskpart...) inclusive escondidos dentro
  de powershell; tempo máximo 30 s. Testado de verdade: ipconfig rodou após "sim",
  "não" não executou, "del C:\Windows" foi recusado.
- ARQUIVOS: só as pastas pessoais (Desktop, Documentos, Downloads, Imagens, Vídeos,
  Música). `..` para fora é bloqueado. Apagar é SEMPRE para a Lixeira, nunca definitivo.

### Duas armadilhas da API que derrubaram TODO pedido (erro 400)
1. Com `strict: true`, a API **recusa `minimum`/`maximum`** (e outras palavras de
   JSON Schema) num esquema. Faixa de valor tem que ser validada no código.
2. A API aceita **no máximo 20 ferramentas com `strict`**; com as skills chegamos a 31.
   `cerebro.montar_ferramentas_da_api()` agora põe `strict` só nas mais sensíveis
   (perigosas primeiro, depois enum, depois o resto com argumentos). Isso não
   enfraquece a segurança: `ferramentas.validar()` confere tipo, enum, campo
   obrigatório e campo extra em TODA chamada, antes de executar — `strict` é
   otimização, não a garantia.
   Ambas agora são pegas localmente por `tests/test_skills.py`.

- 135 testes passando (20 novos). PENDENTE: Google Agenda e Drive (precisam que o
  usuário crie as credenciais OAuth no Google Cloud — agente não cria contas).
- OBSERVADO: com o microfone aberto, conversa do quarto entra na "conversa aberta"
  de 30 s e vira pedido ao cérebro (gasta API e gera resposta fora de contexto).
  O usuário pediu conversa contínua; se incomodar, encurtar `conversa.aberta_s`.

## Google Agenda e Drive + conversa mais curta (21/10/2026)

- Conversa aberta caiu de 30 s para **12 s** (`config.json → conversa.aberta_s`), a
  pedido do usuário: com 30 s, conversa do quarto entrava e virava pedido ao cérebro.
- `skills/google`: ver agenda, criar evento (pede confirmação mostrando o que vai
  marcar), procurar no Drive e abrir do Drive. Escopos pedidos: `calendar.events` e
  `drive.readonly` — o JARVIS NÃO apaga evento nem mexe em arquivo do Drive, de
  propósito. "Jarvis, autoriza o Google" abre o navegador para o usuário aprovar.
- Credenciais em `dados/google_credenciais.json` e token em `dados/google_token.json`,
  ambos fora do git. Nenhum segredo no código. Passo a passo em `docs/GOOGLE.md`.
- PENDENTE DO USUÁRIO: criar o projeto no Google Cloud e baixar o JSON (eu não posso
  — envolve entrar na conta dele). Até lá a skill carrega e as ferramentas explicam
  o que falta, sem quebrar nada.
- NÃO TESTADO com a conta real: tudo que depende de credencial (ver agenda, criar
  evento, Drive). Testado: carregamento da skill, recusa clara sem token, pergunta de
  confirmação, leitura de horário falado ("amanhã às 15h", "sexta às 8h") e a data
  em palavras ("amanhã às 9h30").
- Ferramentas agora: 36 no total, 19 com strict (limite da API é 20). Quando passar
  disso, migrar para tool search (`defer_loading`) — já anotado no AGENTS.md.
- 142 testes passando (7 novos).

## Ignorar filme, vídeo e som do próprio PC (21/10/2026)

PEDIDO: "identificar se é um filme passando e não eu falando; perceber quando é
um diálogo entre pessoas e não algo pra ele".

### Filme/vídeo/música do PC — RESOLVIDO, com medição
`jarvis/ambiente.py`. O JARVIS captura o que SAI pelos alto-falantes (loopback, via
`soundcard` — o `sounddevice` 0.5.6 não faz loopback) e compara com o que o microfone
ouve. Não depende de idioma, de quantas vozes nem de conteúdo: compara com o próprio áudio.
- Compara o ENVELOPE (energia em dB por bloco de 32 ms), não a forma de onda: o
  alto-falante colore, o quarto ecoa e o Bluetooth atrasa, mas o ritmo sobrevive.
  O atraso é achado por correlação cruzada (serve para fone, caixa ou Echo Dot).
- NÃO basta "os dois parecem": uma pessoa falando POR CIMA também pareceria. Mede-se
  quanto do que o microfone ouviu é EXPLICADO pelo áudio do PC (mesma lógica do
  `DetectorEco`). Blocos em que o microfone ouviu muito mais que o esperado = outra fonte.
- MEDIDO no quarto, por fala (áudio indo para um Echo Dot por Bluetooth):
  | caso | correlação | explicado | decisão |
  |---|---|---|---|
  | só o filme (3 falas) | 0,85–0,92 | 86–95% | ignorado ✓ |
  | filme + pessoa 0,5x–2x | 0,40–0,69 | 66–78% | passou ✓ |
  | PC em silêncio, só a pessoa | — | — | passou ✓ |
  Limiares: correlação ≥ 0,72 E explicado ≥ 85%. As DUAS portas precisam passar,
  porque o erro grave aqui é o inverso (ignorar o usuário).
- TESTADO NO APP RODANDO: 18,8 s de diálogo de filme pelo alto-falante → **3 trechos
  descartados, 0 transcritos**. Contra-teste: a mesma voz tocada por OUTRO alto-falante
  (fora do loopback, simulando pessoa de verdade) → **passou e foi transcrita certo**.
- Descartado ANTES do Whisper: não gasta GPU nem API.
- LIMITE CONHECIDO (tem teste): o filtro compara ritmo. Duas falas com ritmo idêntico
  pareceriam a mesma fonte. Não acontece com fala humana real.
- Desliga em `config.json → ambiente.ignorar_audio_do_pc`.

### Diálogo entre pessoas — PARCIAL, e é honesto dizer onde falha
- `conversa.exigir_voz_conhecida` (padrão false): com vozes cadastradas, durante a
  conversa aberta só voz CONHECIDA continua valendo. Corta TV, visita e conversa alheia.
- Já existia: dentro da conversa, só quem chamou continua; outra pessoa conhecida é ignorada.
- O QUE NÃO RESOLVE: você falando com outra pessoa, na sua própria voz, dentro dos 12 s.
  Não há sinal acústico para isso — só entender o conteúdo, o que custa uma chamada à API
  por frase. Mitigação atual: a janela caiu para 12 s e "obrigado/tchau" encerra.
- NÃO TESTADO com duas pessoas reais (precisa de vozes cadastradas).

- 153 testes passando (11 novos).

## Transcrição 7x melhor e "sair da frente" (21/10/2026)

QUEIXA: "não entende direito e confunde muito as palavras". Era real — no log havia
"Eu acho." no lugar de "Jarvis, que horas são" e "o que eu tenho imagino hoje".

### Medido com bancada acústica (toca pelo alto-falante, grava pelo microfone, compara
com gabarito de 10 frases). RESSALVA: voz sintética, não humana — o que vale é a
comparação entre configurações no mesmo áudio.

| configuração | erro de palavra | tempo (mediana) |
|---|---|---|
| small + beam 1 + dica curta (era isto) | **24,7%** | 0,42 s |
| small + beam 5 | 23,3% | 0,53 s |
| medium + beam 1 | 14,9% | 0,98 s |
| medium + beam 5 + dica curta | 11,6% | 1,05 s |
| large-v3 + beam 5 | 11,2% | 1,61 s |
| **medium + beam 5 + dica RICA (escolhido)** | **3,3%** | **1,02 s** |

- A DICA DE VOCABULÁRIO foi o que mais pesou: sozinha levou de 11,6% para 3,3%.
  "contrato" parava de virar "contato", "na agenda" parava de virar "imaginando".
  `ouvinte.montar_dica()` junta à dica base os PROGRAMAS do config e os nomes das
  SKILLS instaladas — skill nova entra no vocabulário sem ninguém lembrar de atualizar.
- O large-v3 não compensa: 0,1 ponto melhor que o medium e 0,6 s mais lento.
- Os 3,3% que sobraram são inofensivos: "para mim" por "pra mim" e "60" por "sessenta".
- Custo: +0,6 s por pedido. Vale — errar o pedido custa mais que meio segundo.
- NOVO: transcrição com confiança baixa (`avg_logprob < -1.0`) ou `no_speech_prob`
  alto é DESCARTADA. É o que produzia "Eu acho." a partir de ruído.
- CONFIRMADO NO APP: "Jarvis, o que eu tenho na agenda hoje" agora sai exato
  (antes: "o que eu tenho imagino hoje"). Confiança -0,17 a -0,20.
- NÃO TESTADO: com a voz humana do usuário. Os ganhos de modelo e vocabulário
  valem para qualquer voz, mas o número absoluto vai ser outro.

### Sair da frente
Pedido: "ele abre a coisa na tela 1 e vai pra tela 2". Feito: depois de uma
ferramenta que PÕE ALGO NA TELA (`ABREM_NA_TELA` em agente.py — abrir programa,
site, pesquisa, arquivo, YouTube, Drive, captura), o JARVIS recolhe a janela para a
tela de repouso. Se a abertura FALHOU, ele não sai da frente.

- 156 testes passando (3 novos).

## Instalar programas pelo winget (21/10/2026)

DECISÃO DO USUÁRIO: **só winget, com confirmação. Nada de baixar .exe solto da
internet.** O catálogo do winget é curado e assinado pela Microsoft.

`skills/programas`: procurar_programa, instalar_programa, listar_atualizacoes,
atualizar_programa. Desinstalar por voz ficou de FORA de propósito.

Freios:
- Fonte travada em `--source winget` (teste garante que "msstore" nunca aparece).
- Instala por ID EXATO (`--id ... --exact`); ID validado por regex ANTES de chegar
  à linha de comando ("VLC; del C:\" é recusado).
- A pergunta de confirmação CONSULTA o catálogo e fala o nome real:
  "Vou instalar VLC media player, versão 3.0.24, do catálogo oficial. Confirma?"
  Para isso, `Ferramenta.perguntar()` virou assíncrona.
- Tempo máximo: 10 min para instalar, 1 min para buscar.

ARMADILHA: a tabela do winget é de LARGURA FIXA, e quando o nome preenche a coluna
sobra UM espaço só ("VLC media player VideoLAN.VLC"). Separar por 2+ espaços não
funciona — um teste com a saída real pegou isso. `posicoes_das_colunas()` usa a
posição no cabeçalho, o que também resolve o idioma (Nome/ID/Versão vs Name/Id/Version).

TESTADO contra o winget real desta máquina: busca por "vlc" (10 resultados),
pergunta de confirmação com nome e versão certos, ID malicioso recusado, e
18 atualizações disponíveis listadas. NÃO TESTADO: uma instalação de verdade até
o fim (não instalei nada sem o usuário pedir).

Sobre github.com/alexa: olhei. São SDKs para skills que rodam na NUVEM da Amazon,
com o modelo de intenções deles — justamente o que o LLM substitui aqui. Não serve.
O equivalente real a uma loja de skills seria MCP; o usuário optou por só winget.

- 162 testes passando (6 novos).

## Instalação do VLC testada de ponta a ponta — e 3 bugs que ela revelou (21/10/2026)

O usuário autorizou instalar o VLC como teste. CONFIRMADO INSTALADO:
`C:\Program Files\VideoLAN\VLC\vlc.exe`, versão 3.0.24.0, origem winget.
Cadeia final: "instala o VLC" → "Vou instalar VLC media player, versão 3.0.24,
do catálogo oficial. Confirma?" → "sim" → instalado.

O teste real encontrou três defeitos que nenhum teste unitário tinha pego:

1. **A busca encerrava o turno.** `procurar_programa` estava marcada
   `resposta_pronta`, então "instala o VLC" parava na lista de resultados e
   nunca instalava. `resposta_pronta` só serve para ferramenta cuja resposta é
   FINAL; numa consulta que o modelo precisa usar para agir, ela trava o fluxo.
   Agora `instalar_programa` aceita o NOME e resolve sozinha, numa chamada só.

2. **Fala do quarto cancelava a instalação no meio, e o winget ficava órfão.**
   Um pedido novo cancelava a tarefa em andamento (`_iniciar` cancela a anterior),
   e o processo filho continuava rodando sozinho. Agora: enquanto `agente.executando`
   estiver setado, pedido novo é IGNORADO (só "cancela" passa), e os subprocessos
   do winget e do comando livre morrem no `CancelledError`.

3. **Histórico inválido emudecia o JARVIS até reiniciar.** Um pedido cancelado no
   meio deixava um `tool_result` sem o `tool_use` dele, e TODA chamada seguinte
   voltava 400 ("unexpected tool_use_id found in tool_result blocks"). Em vez de
   caçar cada ponto de cancelamento, `cerebro._sanear()` confere o histórico antes
   de cada chamada — é o único lugar por onde tudo passa.

4. **"Já instalado" era reportado como falha.** O winget devolve 0x8A15002B
   ("nenhuma versão mais recente disponível") quando o programa já está lá.
   Agora, se o código não é zero, o JARVIS CONFERE com `winget list` se o pacote
   está instalado, em vez de confiar no código de saída.

- 175 testes passando (12 novos, todos nascidos destes defeitos).

## Bug do narrador e brainstorm com o GPT (21/10/2026)

BUG CORRIGIDO: "Task was destroyed but it is pending" aparecia no log a cada pedido
que saía por um caminho sem passar por `_responder` (não entendi, permissão negada,
passo vazio) ou que era cancelado. O narrador ficava esperando texto que nunca vinha.
Agora: `_processar` e `_resolver_confirmacao` fecham o narrador num `finally`,
`_iniciar` cancela o narrador do pedido anterior, e `_fechar_narrador` nunca derruba
o pedido. 3 testes novos. 178 testes passando.

ESTADO VERIFICADO NESTA DATA: placa ONLINE (HTTP 200), cérebro online, as 6 skills
carregadas sem erro. Os únicos alertas são reais (movimento e ar seco de 7%).

BRAINSTORM: o usuário pediu para "chamar os agentes do ChatGPT no Habblaud". O
Habblaud é um coordenador de sessões do CLAUDE CODE (servidor local na porta 4747,
que nem estava rodando) — não hospeda agentes do ChatGPT. O GPT-5 foi consultado
pelo caminho que existe nesta máquina: Codex CLI (`codex exec` com dossiê pelo
stdin, ver memória `gpt-via-codex-exec`).

Resultado cru em `docs/BRAINSTORM_GPT.md`; minha leitura e a ordem recomendada em
`docs/ROTEIRO.md`. Convergência independente nos três buracos: login no painel,
recuperação automática e fala do ambiente virando pedido. A melhor ideia nova:
atalhos que nascem do uso (o JARVIS percebe sequências repetidas de ferramentas
já aprovadas e oferece salvar como rotina, sem nunca executar sozinho).

## Os 3 buracos fechados: login, subir sozinho e recuperação (21/10/2026)

### 1. Login no painel
`jarvis/acesso.py` + um middleware que protege TODAS as rotas de uma vez (rota nova
nasce protegida; ninguém precisa lembrar de marcar cada uma).
- 127.0.0.1 entra sem senha: é a própria janela do JARVIS. Quem já está na máquina
  tem tudo mesmo.
- Qualquer outro endereço precisa de senha. Senha guardada como scrypt com sal; o
  texto nunca toca o disco. Sessão é cookie assinado (HMAC) com validade de 30 dias,
  HttpOnly, sem estado no servidor.
- **FAIL-CLOSED:** sem senha definida, acesso de fora é RECUSADO, não liberado.
- O WebSocket tem trava própria: middleware HTTP não o enxerga, e por ele passam
  todos os sensores.
- `/api/saude` é a única rota aberta, e só responde {"ok": true}.
- Definir: `python -m jarvis --senha` (getpass, nunca ecoa).
- Tentativa recusada vai para o log do painel, com o IP.
- TESTADO DE VERDADE pela rede (192.168.0.6): sem senha → painel 303, API 401,
  saúde 200; senha errada → 401; senha certa → 200, cookie HttpOnly, painel abre.
  De 127.0.0.1 → tudo 200 sem senha.

### 2. Subir sozinho com o Windows
`scripts/INSTALAR_NA_INICIALIZACAO.bat` copia `scripts/jarvis_oculto.vbs` para a
pasta Inicializar (não exige admin). O .vbs espera 25 s antes de abrir: rede e áudio
costumam demorar a subir depois do login. `REMOVER_DA_INICIALIZACAO.bat` desfaz.
NÃO TESTADO: um boot de verdade do Windows.

### 3. Recuperação
- **Microfone:** `_capturar` virou laço que religa sozinho (1, 2, 5, 10, 20, 30 s).
  Antes, microfone que caía (suspensão, troca de fone, driver) deixava o JARVIS
  surdo até reiniciar. Conta `reconexoes` no diagnóstico.
- **Placa:** espera crescente quando cai (3→60 s) em vez de martelar de 3 em 3 s uma
  placa travada; depois de 3 falhas, abre conexão HTTP nova (conexão pendurada não
  se cura sozinha). Quando volta, o ritmo normal volta junto.
- **Cérebro:** `vigiar_cerebro` reconfere sozinho quando está offline (10→120 s).
  Antes, queda da API deixava o JARVIS dizendo "estou sem cérebro" até alguém falar
  com ele de novo.

### Um erro silencioso que virou teste
Um erro de sintaxe em `jarvis/__main__.py` derrubou o app SEM deixar nada no log: o
registro de quedas só liga dentro de `main()`, que nunca rodou. Os 200 testes
passavam, porque nenhum importava aquele arquivo. `tests/test_compila.py` agora
compila todo .py do projeto, importa todo módulo de `jarvis/` e confere que toda
skill tem `criar()`.

- 204 testes passando (19 novos).
- A senha de teste foi REMOVIDA: o usuário define a dele com `python -m jarvis --senha`.

## Captação de voz: erro cai 36% e a medição anterior era viciada (21/10/2026)

O usuário reclamou que o JARVIS "erra muito, como se não conhecesse muita coisa".
A queixa era procedente E minha medição anterior estava errada.

### O vício: os 3,3% não valiam nada
As 10 frases do teste anterior eram quase as mesmas que a dica de vocabulário
listava. Os 3,3% mediam o quanto o Whisper COPIA a dica, não o quanto ele entende
fala de verdade. Refiz com 12 frases FORA da dica (conversa comum, nomes próprios,
números, gíria, assunto técnico): **o erro real era 14,1%**, não 3,3%.

### O achado: nivelar pelo PICO não servia para nada
| tratamento do áudio | erro |
|---|---|
| pico 0,8 (era assim) | 14,1% |
| **sem tratamento nenhum** | **14,1%** |
| RMS | **9,1%** |

A normalização que estava lá dava exatamente o mesmo resultado que não fazer nada:
um estalo qualquer manda no ganho da frase inteira. Nivelar pela ENERGIA derrubou
o erro em 36%.

Um teste meu pegou um defeito na primeira versão do RMS: com fala baixinha, UM
estalo ainda dominava a média. `energia_tipica()` usa a MEDIANA dos blocos com som,
e o corte de "tem som" vem do percentil 90, não do máximo — assim um bloco fora da
curva não decide nada. Confirmado nas gravações reais: 14,1% → **9,0%**.

### O que NÃO ajudou (medido, não chutado)
- **large-v3:** 15,7% contra 15,9% do medium, e 45% mais lento. Não compensa.
- **Tirar a dica:** erro DOBRA (32%). A dica rica é essencial: 9,1% com ela,
  15,1% com dica neutra. Ela não está enviesando; está segurando o resultado.
- **beam 8:** pior que beam 5 (14,1% contra 9,1%). beam 5 é o ponto.
- **Nível do RMS:** de 0,06 a 0,16 dá o mesmo; 0,10 fica no meio do platô.

### O que sobra nos 9%
Quase tudo é "r" sumindo em encontro consonantal: "atasado", "Tabal", "oada",
"fases". Isso é provável ARTEFATO do teste (voz sintética pelo alto-falante do
notebook, microfone longe), não necessariamente o que acontece com voz humana.
O maior ganho restante é de HARDWARE: um microfone de headset perto da boca.

### Voz mais grave (pedido do usuário)
`fala.engrossar()` baixa o tom sem mudar a duração nem perder qualidade: a síntese
já sai mais rápida na mesma proporção e o áudio é esticado de volta. As formantes
descem junto, o que dá a impressão de voz "maior".
Medido: faber 152 Hz, cadu 136 Hz, jeff 148 Hz. Novo padrão: **cadu com
gravidade 0,93 = 125 Hz**. Amostras em `amostras_voz/` (1 a 4) para o usuário escolher.

- 212 testes passando (8 novos).

## Integração pós-login do Windows e boas-vindas de música (22/10/2026)

O JARVIS continua sendo uma aplicação desktop local: `pythonw -m jarvis` abre a
janela pywebview, mantém o microfone e usa Piper para falar. A inicialização
estava quebrada: o registro apontava para `dist\\JARVIS\\JARVIS.exe`, que não
existe, e o atalho apontava para `start_fullscreen.bat`, que também não existe.
Removi os dois lançadores quebrados e instalei `Startup\\JARVIS.vbs`, que usa o
ambiente virtual atual e espera a rede/áudio depois do login.

Foi implementado o fluxo local opcional de boas-vindas:

- pergunta “Quer escutar uma música?”;
- com “sim”, abre o YouTube e pergunta se deve continuar o último vídeo;
- com “sim”, lê apenas a cópia temporária do histórico SQLite local de Chrome,
  Edge ou Brave e abre o último vídeo do YouTube;
- com “não” ou cinco segundos sem resposta, escolhe uma entrada recente do
  histórico que pareça música e a abre;
- sem histórico, fala o motivo e não inventa uma URL.

O histórico não é enviado para a rede nem salvo pelo JARVIS. A resposta da
pergunta expira em cinco segundos e não passa pelo cérebro/API. A senha do
Windows não foi capturada nem digitada por voz: a tela de escolha de usuário é
o secure desktop e exige Windows Hello/PIN ou a entrada normal do Windows. Um
aplicativo comum só pode iniciar depois do login.

A rotina fica em `jarvis/entretenimento.py` e `jarvis/historico.py`; as ações
“continuar último vídeo” e “tocar música do histórico” também estão disponíveis
na skill do YouTube. A validação física do microfone, da fala humana e do boot
completo do Windows ainda precisa ser feita no próximo login.

## Credential Provider nativo isolado para a Logon UI (22/10/2026)

Foi criado `native/credential_provider/`, separado do aplicativo Python atual.
O componente é uma DLL x64 nativa baseada nas interfaces oficiais de
`ICredentialProvider` e `ICredentialProviderCredential`. Ele acrescenta um tile
visual do JARVIS à tela de login, com imagem, título e estado honesto do áudio.

- Não guarda, pede, recebe ou digita senha/PIN.
- Não produz uma serialização de credenciais; Windows Hello, PIN, senha e os
  demais providers continuam disponíveis.
- Não altera `jarvis/`, o autostart pós-login ou a tela inteira do Windows.
- `instalar.ps1` copia a DLL para `C:\Program Files\JARVIS\CredentialProvider`
  e registra uma CLSID própria; `remover.ps1` desfaz o registro.

Validação local concluída:

- `build_x64.ps1`: DLL x64 compilada com Visual Studio Build Tools 2022.
- `dumpbin`: exports `DllCanUnloadNow`, `DllGetClassObject`,
  `DllRegisterServer` e `DllUnregisterServer` presentes.
- Smoke test COM: `CoCreateInstance`, cenário `CPUS_LOGON`, quatro campos, tile
  bitmap e `GetSerialization` sem credencial retornaram sucesso.
- Registro HKLM e DLL em `C:\Program Files\JARVIS\CredentialProvider` foram
  conferidos depois da instalação elevada.

Ainda pendente: bloquear/reiniciar o Windows para confirmar visualmente o tile
na Logon UI. A captação de voz no desktop seguro e um desbloqueio somente por
voz não foram implementados: o Credential Provider não substitui o pacote de
autenticação do Windows. A senha informada no chat deve ser trocada pelo usuário
e não foi gravada no projeto.

## Tela de bloqueio pós-login do JARVIS (22/10/2026)

O aplicativo agora pode iniciar direto em um overlay de bloqueio pós-login,
com uma janela sem moldura por monitor, sem seleção, arraste, menu ou comandos
gerais de teclado. A janela normal do painel fica escondida até a liberação.
Enquanto o overlay está ativo, as rotas de comando, ferramentas, ações,
demonstrações e WebSocket também são recusadas; somente saúde, diagnóstico e
as duas rotas locais de desbloqueio permanecem disponíveis.

A liberação por voz exige a frase fixa “Jarvis, liberar tela” e, na configuração
atual, uma voz já cadastrada em `dados\\vozes.json`. Ela é tratada antes da
conversa, das skills e do cérebro. A tela também tem um campo de código local;
ele é configurado com `python -m jarvis --codigo-bloqueio` ou por
`scripts\\configurar_codigo_bloqueio.bat` e é guardado somente como hash scrypt
em `dados\\bloqueio.json`. Nenhum código foi colocado no repositório ou no
arquivo de configuração. `--sem-bloqueio` inicia uma vez sem o overlay para
recuperação local.

O campo de recuperação aceita somente dígitos, Backspace/Delete e Enter;
colagem, letras, Tab, setas e outros comandos de teclado são descartados tanto
na interface quanto na rota do servidor.

Validação concluída:

- 217 testes unitários passando;
- `compileall` e `git diff --check` sem erros;
- smoke test FastAPI confirmou página, bloqueio de `/api/comando`, código
  incorreto recusado e código local correto liberando a janela.

O reconhecimento de locutor é uma conveniência local e pode falhar ou aceitar
uma imitação; o código local é o fallback. O overlay é uma proteção da sessão
do JARVIS, não o secure desktop do Windows: atalhos do sistema, Ctrl+Alt+Del,
encerramento do processo ou outra conta administrativa continuam sendo
mecanismos de recuperação do Windows.

## Refinamento visual cyberpunk da tela de bloqueio (22/10/2026)

A tela pós-login recebeu uma composição visual completa em
`jarvis\interface\bloqueio.html` e `jarvis\interface\bloqueio.css`. O layout
agora tem núcleo orbital animado, partículas conectadas, grade em perspectiva,
scanlines discretas, telemetria lateral, protocolo de autenticação, medidor de
voz, canal numérico e estados de preview, validação, erro e liberação. O CSS
usa tokens locais, não depende de fonte ou CDN externo e inclui breakpoint para
telas menores e `prefers-reduced-motion`.

Também foi corrigida a abertura direta por `file://`: a página troca para o CSS
relativo e mostra um estado explícito de pré-visualização, sem tentar chamar a
API local fora do servidor JARVIS.

Validação concluída:

- prévia visual aberta em servidor local, com o núcleo, HUD, partículas e campo
  de código renderizados;
- CSS servido por `http://127.0.0.1:8765/interface/bloqueio.css` com HTTP 200;
- 218 testes unitários passando;
- `compileall` sem erros e `git diff --check` sem falhas.

As skills consultadas para o refinamento foram crítica visual, sistema de
design, acessibilidade, motion design e computer-use/inspeção visual. Não há
registro anterior de uma dessas skills ter sido aplicada especificamente à
tela de bloqueio do JARVIS; a conexão Canva está instalada, enquanto Figma,
Product Design e MagicPath foram encontrados como disponíveis, mas não foram
necessários para esta implementação local.

## Inicialização rápida, ChatGPT e ajuste de voz (22/10/2026)

O início pós-login foi convertido para atalhos `.lnk` em vez do launcher VBS
com espera de 25 segundos. `scripts\configurar_inicio_rapido.ps1` cria o
atalho do JARVIS apontando para o `pythonw.exe` do `.venv`, usa
`assets\jarvis.ico` e remove somente o launcher antigo duplicado. O mesmo
script cria o atalho do ChatGPT na inicialização do usuário pelo AUMID da
instalação local. Ctrl+Alt+Del continua disponível como recuperação do
Windows; nenhum gancho global foi instalado.

O overlay é criado antes do carregamento de Piper, Whisper e do microfone.
Esses recursos passam a ser ligados em uma thread de fundo, para que a tela
de bloqueio e o código local apareçam sem esperar os modelos de áudio.

No diagnóstico da execução atual, `/api/diagnostico` mostrou o microfone
Realtek aberto, Whisper pronto na CUDA e o locutor cadastrado identificado
como `Gabriel`. A última fala foi transcrita como “Obrigado, Tela.”, então a
voz chegou ao sistema, mas não bateu na frase fixa. A frase “Jarvis, liberar
tela” foi acrescentada ao prompt local do Whisper para reduzir essa troca;
continua exigida a voz cadastrada e o código local permanece como fallback.

Validação concluída:

- 218 testes unitários passando;
- `compileall` sem erros;
- sintaxe do PowerShell de inicialização conferida;
- atalhos JARVIS/ChatGPT conferidos com alvo, diretório e ícone;
- `git diff --check` sem falhas.

Ainda falta validar o desbloqueio por voz depois de reiniciar o processo com o
novo prompt. O desbloqueio pelo código local já foi testado e está funcionando.

## Multi-microfone e cancelamento de áudio de saídas (22/10/2026)

O capturador de voz agora aceita várias entradas simultâneas. O modo automático
procura entradas físicas MME e descarta mapeadores, mixers virtuais, Steam
Streaming, Stereo Mix e cabos virtuais. Cada microfone fica em um stream próprio;
os blocos são comparados a cada 32 ms e o de melhor sinal é enviado ao VAD e ao
Whisper, evitando cancelamento de fase causado por somar microfones distantes.
O diagnóstico mantém a lista de entradas, as que estão ativas, erros de cada
dispositivo e qual entrada forneceu o último bloco.

Nesta máquina o `config.json` passou a usar o Realtek e o microfone da webcam
Intelbras. O filtro exclui o microfone virtual do Steam. Um teste físico abriu
os dois streams por dois segundos e recebeu 63 blocos de cada entrada.

O cancelamento de áudio reproduzido também passou a monitorar várias saídas do
Windows. A configuração atual acompanha os alto-falantes Realtek do notebook e
o `Echo Dot-7S1`; o `FiltroDeOrigem` avalia cada loopback separadamente e só
descarta um trecho quando uma das fontes explica o áudio captado. Os dois
loopbacks abriram juntos no teste sem erro. Uma Alexa independente, que não
aparece como saída de áudio do Windows, não fornece referência para cancelamento
perfeito e continua sendo uma limitação física do sistema.

Validação concluída:

- 47 testes de voz passando, incluindo várias fontes de loopback;
- captura física simultânea dos dois microfones confirmada;
- loopback físico simultâneo do Realtek e do Echo Dot confirmado;
- `compileall` e `git diff --check` sem falhas.

## Continuidade: auditoria da rede local e do controle de energia (23/10/2026)

Esta seção registra a verificação desta continuação, separada das alterações de
voz/Alexa registradas acima. Não houve alteração no modem, no roteador, na senha
ou no nome do Wi-Fi.

- Consulta local do Windows: notebook conectado ao SSID `AS BRASIL` em 5 GHz,
  sinal reportado de 81%, recepção de 234 Mbps e transmissão de 650 Mbps. Esse
  percentual é a leitura do adaptador Wi-Fi do notebook neste momento; não é
  limite de banda configurado no modem nem medição do sinal recebido pela ESP32.
- A ESP32 respondeu a `http://192.168.0.7/status` com HTTP 200 e JSON de estado.
  Portanto, nesta verificação ela estava alcançável na rede local. A leitura do
  DHT11 (30 °C / 7%) e o nível de movimento são amostras do sensor, não uma
  calibração ou confirmação de transição do PIR.
- O agente Windows de energia não está pronto para uso nesta máquina: não há
  processo escutando na porta 8765 e não existe a configuração do agente no
  caminho padrão. Além disso, o firmware-fonte e o painel móvel ainda não têm
  rotas correspondentes para todas as ações anunciadas pelo painel. Não foi
  enviado comando de suspensão, desligamento ou Wake-on-LAN nesta auditoria.
- Há um token de controle embutido no firmware versionado. Ele não foi copiado
  para este registro nem exibido; não publicar o repositório antes de removê-lo
  e parear um token novo localmente. Nenhuma credencial foi enviada pela rede
  durante esta verificação.
- Validação do projeto: 230 testes `unittest` passaram; `compileall` e
  `git diff --check` passaram. Esses testes não provam a integração física das
  rotas de energia nem o acionamento do PC.
- Próximo trabalho: reconciliar as rotas do painel com o firmware, remover o
  segredo do código versionado, parear um token novo sem compartilhá-lo no chat,
  configurar e iniciar o agente local, e então validar `/health` e o painel no
  Safari. Suspensão/desligamento real e despertar após suspensão continuam
  pendentes de teste controlado.
## Continuação: estabilização local e skill Alexa (23/10/2026)

- O relatório de emergência foi tratado como referência, sem executar o bloco amplo de encerramento de processos nem apagar configurações. O erro real no log era um BOM UTF-8 em `jarvis/config.json`; `jarvis/config.py` agora lê JSON com `utf-8-sig` e o BOM foi removido do arquivo local.
- `loopback_cancellation` foi desligado no `config.json` para evitar as threads `soundcard` que geravam `data discontinuity in recording`. `microfones_simultaneos: false` agora é respeitado por `jarvis/__main__.py`, abrindo apenas a entrada configurada. A configuração de áudio foi lida e a importação de `jarvis`/`servidor` passou.
- O início pós-login foi restaurado na chave `HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run` com `jarvis_fast.vbs`. Isso é pós-login do usuário; não altera o limite de segurança do Winlogon.
- `compileall` de `jarvis`, `integracoes/alexa` e `firmware/micropython` passou. O teste amplo anterior da base registrou 230 testes `unittest` passando; nesta continuação foram repetidas as checagens de configuração e importação.
- A Skill `JARVIS Pessoal` (`amzn1.ask.skill.0eea4fff-7f55-40e6-ab2a-6a201914e141`) está em desenvolvimento, com invocation name exatamente `jarvis`; o console mostrou build bem-sucedido com zero erros. O pacote sem credenciais foi regenerado em `integracoes/alexa/jarvis-alexa.zip`, usando a pasta `lambda/` exigida pelo importador.
- A publicação do código hospedado ficou pendente porque o navegador embutido não entregou o seletor de arquivos; a tela de importação permanece aberta para seleção manual do ZIP. Não houve upload de segredo, conta de broker ou certificado. A ponte MQTT privada, o firmware ESP32 e o despertar físico por WoL continuam não validados.
- O microfone padrão foi trocado para `Microphone (Intelbras CAM HD 720p)`, com o Realtek mantido como segunda opção. Como `microfones_simultaneos` está falso, o JARVIS abre somente a câmera; a seleção MME foi encontrada no dispositivo 1 e uma captura curta funcionou.

## Executável, fallback facial e voz natural (23/10/2026)

- O JARVIS passou a ter um pacote PyInstaller em modo `onedir`, com o ícone local `assets\\jarvis.ico`, modelos Piper e modelos faciais distribuídos no bundle. O build reproduzível está em `JARVIS.spec` e `scripts\\gerar_executavel.ps1`; o binário gerado fica em `dist\\JARVIS\\JARVIS.exe`.
- A tela de bloqueio e o painel continuam no mesmo processo. O executável usa o mesmo servidor local e mantém a janela principal escondida até a liberação.
- Foi adicionado reconhecimento facial opcional local com YuNet + SFace. O cadastro guarda somente um vetor facial em `dados\\rosto.json`; a verificação exige vários quadros compatíveis e movimento lateral da cabeça. A senha do JARVIS permanece como recuperação.
- `scripts\\preparar_reconhecimento_facial.ps1` baixa os modelos oficiais do OpenCV Zoo. O cadastro é iniciado com `python -m jarvis --cadastrar-rosto`; remoção com `python -m jarvis --apagar-rosto`.
- A voz padrão foi ajustada para `pt_BR-faber-medium`, com efeito metálico reduzido, velocidade 1.02 e gravidade 0.94. O objetivo é uma voz original grave e natural, sem clonar a identidade de um dublador real.

Validação desta continuação:

- 233 testes `unittest` passando;
- `compileall` e `git diff --check` sem falhas;
- build PyInstaller concluído;
- `JARVIS.exe --servidor` respondeu `GET /api/saude` com HTTP 200;
- execução GUI do `JARVIS.exe` respondeu ao status facial com `modelos: true`;
- falta somente o cadastro presencial do rosto pelo usuário e o teste de desbloqueio diante da câmera.

## Telegram: alertas de movimento e comandos limitados (23/10/2026)

- A vigilância existente continua enviando alertas e vídeo quando o PIR detecta
  movimento. Ela agora também inicia um polling de comandos Telegram no mesmo
  processo, sem exigir encaminhamento de portas no roteador.
- Comandos disponíveis no chat privado autorizado: `/ajuda`, `/status`,
  `/luz_ligar`, `/luz_desligar` e `/luz_auto`. A placa é acessada por rotas
  fixas e somente em endereço IPv4 privado configurado. Grupos, outros usuários
  e texto/comandos arbitrários são ignorados ou recebem apenas a lista segura.
  Não foram adicionados comandos de energia do PC.
- Logs de falha do Telegram deixaram de registrar corpo de resposta ou exceção,
  pois podem conter a URL autenticada e a chave do bot.
- Validação local: 6 testes unitários específicos passaram; `compileall` dos
  módulos alterados passou; `git diff --check` passou. Nenhuma chamada foi feita
  ao Bot API e a conexão com o token real não foi validada.
- Pendente antes do uso: a chave que foi colada na conversa deve ser revogada
  no @BotFather; o usuário deve inserir a nova chave somente no `seguranca/config.json`
  local (ignorado pelo Git), enviar `/start` ao bot e preencher/verificar o
  `telegram_chat_id`. A alteração não muda Wi-Fi, modem ou configuração do PC.

## Correção do executável funcional e liberação do overlay (23/10/2026)

- O atalho principal da área de trabalho agora aponta para `dist\\JARVIS\\JARVIS.exe`
  com `--sem-bloqueio`, abrindo o painel funcional, microfone e voz. O ícone é
  `assets\\jarvis.ico`. A tela protegida continua disponível no mesmo executável
  quando ele é iniciado sem esse argumento.
- Corrigida a troca da tela protegida para o painel: o estado de bloqueio é
  liberado sem destruir janelas nativas a partir da thread HTTP; a própria tela
  navega para `/` assim que recebe a liberação. Isso evita o travamento do
  pywebview que ocorria com dois monitores e deixava o outro JARVIS invisível.
- Incluídos no pacote PyInstaller o modelo de locutor
  `modelos\\locutor\\wespeaker_en_voxceleb_resnet34_LM.onnx` e o perfil local
  `dados\\vozes.json`. A inicialização empacotada confirmou voz e microfone
  prontos, sem o aviso anterior de modelo ausente.
- Corrigidos os textos UTF-8 da tela de bloqueio (incluindo “CONEXÃO PROTEGIDA”,
  acentos, aspas e símbolos) para não aparecerem como `Ãƒ`/`â€œ`.
- `openwakeword` 0.6.0 e `sherpa-onnx` foram instalados no `.venv` e registrados
  em `jarvis\\requirements.txt`; os modelos locais do openWakeWord foram baixados
  para o ambiente. O roteador atual continua usando VAD + Whisper para preservar
  a frase brasileira “Jarvis”; o wake word foi instalado, mas não foi forçado no
  caminho de áudio sem teste de falso positivo.

Validação desta correção:

- 240 testes `unittest` passaram;
- build PyInstaller concluído;
- executável funcional respondeu a `/api/saude` e retornou `bloqueada: false`;
- executável em modo protegido retornou `bloqueada: true`; o código local
  configurado respondeu HTTP 200 em 0,23 s e depois retornou `bloqueada: false`;
- o diagnóstico local reportou `openwakeword`, `requests`, webcam, locutor e
  voz disponíveis;
- token e `chat_id` do Telegram permanecem pendentes por exigirem valores da
  conta do usuário; nenhuma credencial foi inventada, exibida ou enviada.

## Conector MCP para o Claude Desktop (26/10/2026)

`jarvis/mcp_servidor.py`: 4 ferramentas que o Claude Desktop vê:
`listar_ferramentas`, `executar`, `falar`, `estado`. Cada uma vira HTTP para o
JARVIS local (não é segundo processo).

Rotas novas no servidor: `GET /api/ferramentas` (o que o JARVIS pode fazer),
`POST /api/ferramenta/{nome}` (roda sem passar pelo cérebro), `GET /api/estado`
(retrato do painel). As duas primeiras recusam ferramenta perigosa (403): a
confirmação do JARVIS é falada, e o Desktop não pode dar "sim" pelo usuário.

BUG MEU achado durante o teste real: `app.state.skills = skills` falhava, porque
`skills` só vive dentro de `criar_agente`. Agora vai de `getattr(agente, "skills", None)`
e as rotas tratam `None` (modo simulado).

TESTADO: 43 ferramentas listadas, hora_e_data via MCP funciona, suspender_pc
recusado (403), inexistente recusada (404). Passo a passo em `docs/MCP.md`.

## Captação 36% melhor + voz mais grave (26/10/2026)
Minha medição anterior estava viciada (frases quase idênticas à dica). Com frases
reais fora da dica: 14,1% → 9,0% só mudando o tratamento do áudio de pico para
RMS robusto a estalos. `energia_tipica` usa mediana dos blocos com som e corte do
percentil 90, não do máximo.

`fala.engrossar()` baixa o tom sem mudar duração nem perder qualidade (síntese
sai mais rápida, áudio é esticado de volta). Padrão novo: cadu + gravidade 0.93
(125 Hz). 4 amostras em amostras_voz/ para o usuário escolher.

- 240 testes passando.

## Alexa: pacote hospedado configurável (27/10/2026)

- `integracoes/alexa/preparar.py` agora oferece `--empacotar-hosted`, gerando
  `alexa-hosted-code-configurado.zip` somente quando o `config_local.json`
  privado existe. O ZIP inclui o código da Lambda, MQTT, protocolo e a
  configuração local necessária para a Skill não responder como “não
  configurada”. O artefato permanece ignorado pelo Git.
- A Skill ainda depende da configuração privada do broker MQTT, do ID de
  usuário Alexa e do deploy/teste no console. Sem esses valores não é possível
  provar o caminho Alexa → MQTT → ESP32 → despertar do PC.

Validação desta continuação:

- 240 testes `unittest` passando;
- `py_compile` do empacotador passou;
- o empacotador recusa corretamente a criação do ZIP quando os segredos ainda
  não foram configurados.

## Microfone Realtek morto, Intelbras assume (04/11/2026)

DESCOBERTO: o Realtek estava fixado como principal, mas na realidade estava
CAPTANDO SILÊNCIO ABSOLUTO em todas as três APIs de áudio do Windows (MME,
DirectSound, WASAPI) — pico 0.0013, ruído elétrico puro. O Windows diz que
o volume dele está em 100% e não está mudo, mas o hardware ou o driver
pararam de funcionar.

Como o Realtek era o único na lista e sem "automatico", o JARVIS captava
18.962 blocos de silêncio e nunca disparava nenhum trecho como fala.
Diagnóstico: `trechos: 0`, `nivel: 0.002`, `blocos_por_microfone: 18962`.

TESTE DIRETO (sounddevice, falando no microfone):
- Realtek MME/DirectSound/WASAPI: pico 0.0013 (silêncio)
- Intelbras MME: pico 0.0155 (baixo mas vivo)

TROCADO: microfone principal agora é o Intelbras CAM HD 720p. Baixei
`vad_rms_min` de 0.0004 para 0.0002 porque o Intelbras capta em volume
baixo (é câmera, mic longe da boca).

CONFIRMADO NO APP: 735 blocos captados, 3 trechos detectados como fala, 3
transcrições feitas. Última transcrição: "Abre para mim Prime Video."

PENDENTE PARA O USUÁRIO: se quiser voltar a usar o Realtek, precisa
investigar driver/hardware. Alternativas: AirPods Pro (já aparecem na
lista), headset USB. O Intelbras funciona, mas por ser câmera a qualidade
é limitada; voz mais distante do mic vai piorar a transcrição.

## Skill de programação local e confirmação por etapa (04/11/2026)

- Adicionada `skills/programacao`, carregada pelo JARVIS como skill ativa.
- A raiz padrão é `C:\JARVIS\projetos`; leitura e listagem são somente leitura.
- Criação e edição de arquivos de código são ferramentas perigosas e pedem
  confirmação própria, mostrando o caminho e o conteúdo antes de gravar.
- Testes também pedem confirmação própria e só aceitam runners fixos: sintaxe
  de Python/JavaScript ou `unittest` na pasta `tests`; não há shell livre nessa
  skill e arquivos de credenciais ficam fora do escopo.
- A instrução do Claude foi atualizada para analisar primeiro e não esconder
  alterações de código no comando livre.
- Teste real no painel: a skill apareceu ligada; a listagem encontrou a pasta
  vazia sem alterar nada; um pedido de criação parou na confirmação e foi
  cancelado, sem criar arquivo.
- Validação: 245 testes `unittest`, `compileall` e `git diff --check` passaram.
- A Alexa já encaminha texto pela intenção de comando; não há ainda prova de
  deploy/credenciais MQTT nem de teste físico de despertar, portanto a ponta
  Alexa permanece pendente de configuração privada e teste no console.

## Reconhecimento de voz: filtragem e estabilidade (04/11/2026)

- O diagnóstico ao vivo encontrou Whisper médio na GPU, cerca de 6 s por trecho,
  carga do sistema acima de 90% e o microfone Intelbras captando em nível baixo.
- O VAD passou a aceitar pausas de até 0,95 s e usa limiares ajustáveis no
  `config.json`, evitando cortar frases brasileiras no meio.
- A transcrição agora usa uma segunda temperatura de decodificação, limite de
  compressão e palavras quentes do vocabulário do JARVIS. Saídas com repetição
  anormal são descartadas antes de chegar ao cérebro, evitando comandos falsos.
- A automação visual deixou de enumerar a árvore inteira quando não há filtro,
  limita profundidade, tempo e quantidade de controles; isso evita que uma
  leitura de tela consuma toda a CPU e atrase o microfone.
- Validação: 247 testes `unittest`, `compileall` e `git diff --check` passaram.
  A alteração será carregada no próximo reinício do JARVIS; o modelo de voz
  continua sendo o `medium` local. Uma troca para `large-v3-turbo` exige baixar
  um modelo adicional e ainda não foi feita.
- Após o primeiro reinício, um trecho vazio recebeu texto da própria dica do
  Whisper. O prompt foi reduzido a uma frase neutra e o vocabulário ficou
  somente em `hotwords`; depois do segundo reinício o diagnóstico permaneceu
  com zero trechos falsos e Whisper pronto na GPU.

## Reinício limpo e instâncias duplicadas (05/11/2026)

- A checagem encontrou duas instâncias antigas do aplicativo; uma delas não
  respondia e consumia cerca de 4 GB, mantendo a porta local ocupada.
- As instâncias antigas foram encerradas e uma única cópia foi iniciada pelo
  iniciador normal. A porta local respondeu HTTP 200, a janela J.A.R.V.I.S.
  apareceu e o Whisper ficou pronto na GPU.
- Diagnóstico após a limpeza: Intelbras ativo, VAD pronto, sem erro de driver;
  a validação de compreensão final ainda precisa de uma frase falada pelo
  usuário em ambiente silencioso.

## APIs Google do JARVIS (05/11/2026)

- No projeto Google Cloud `JARVIS` (`airy-actor-513814-m0`) foram ativadas as
  APIs usadas pelas skills atuais: Google Calendar API, Google Drive API,
  Gmail API e YouTube Data API v3.
- A ativação das APIs não autoriza a conta. Ainda é necessário o usuário criar
  a tela de consentimento OAuth, adicionar o próprio e-mail como usuário de
  teste, baixar a credencial OAuth para computador e salvar
  `C:\JARVIS\dados\google_credenciais.json`.
- O login e o consentimento devem ser feitos manualmente pelo usuário. Depois,
  o comando `Jarvis, autoriza o Google` cria/renova
  `C:\JARVIS\dados\google_token.json`; esses arquivos permanecem fora do Git.

### OAuth configurado (05/11/2026)

- Tela de consentimento criada como aplicativo externo, com `JARVIS` e
  `tufenor@gmail.com` como contato.
- `tufenor@gmail.com` foi adicionado como usuário de teste.
- Cliente OAuth para aplicativo de computador criado e o JSON foi salvo em
  `C:\JARVIS\dados\google_credenciais.json` (409 bytes; conteúdo não foi
  exibido nem registrado).
- Ainda falta executar a autorização interativa pelo próprio usuário para
  gerar `google_token.json`.

### Correção do pedido OAuth (05/11/2026)

- O Google recusou a primeira autorização porque o pedido combinava os
  escopos incompatíveis `drive.file` e `youtube.readonly`.
- O JARVIS agora solicita somente `drive.readonly` para o Drive; a ferramenta
  de backup de memória no Drive foi retirada do conjunto ativo. Agenda, Gmail,
  YouTube (leitura) e Drive (busca/abertura) continuam no pedido.
- Validação local: 262 testes passaram e o conjunto de escopos não contém mais
  `drive.file`.

### Usuário de teste OAuth corrigido (05/11/2026)

- A primeira inclusão de `tufenor@gmail.com` ficou apenas no formulário e não
  foi persistida; por isso o Google respondeu `403 access_denied`.
- A inclusão foi salva novamente e a tela agora confirma `1 usuário (1 de
  teste, 0 outros)` no projeto JARVIS.

### Autorização Google concluída (05/11/2026)

- O token OAuth foi criado em `C:\JARVIS\dados\google_token.json` com
  refresh token e os cinco escopos atuais.
- Teste de leitura do Drive concluído pelo servidor local; uma busca de
  verificação retornou corretamente nenhum arquivo.
- O índice local de documentos ainda não foi criado: falta escolher uma pasta
  autorizada do Drive para evitar indexar todo o conteúdo pessoal por padrão.

## Upload de vídeos de segurança no Google Drive (05/11/2026)

- Criado `seguranca/google_drive_upload.py` com autorização separada e escopo
  único `drive.file`; o token fica em `dados/google_drive_seguranca_token.json`
  e não reutiliza o token amplo da Agenda/YouTube.
- A vigilância agora envia cada MP4 para a pasta `JARVIS - Segurança` depois
  de gravar, mantendo a cópia local por padrão. Se o Drive não estiver
  autorizado ou estiver offline, o alerta e o Telegram continuam funcionando
  e apenas o upload é registrado como pendente.
- Criados `seguranca/autorizar_google_drive.py` e
  `seguranca/autorizar_google_drive.bat` para o consentimento manual.
- Validação local: `py_compile` dos módulos novos e da vigilância, além da
  leitura do `seguranca/config.json`, passaram. A autorização e um upload real
  ainda dependem da aprovação manual na conta Google.
- A vigilância agora aceita o Drive como destino único: Telegram deixou de ser
  obrigatório quando o upload do Drive está ativo. Sem Telegram configurado,
  o alerta local, a gravação e o envio ao Drive continuam disponíveis.
- A gravação de vigilância passou a contar rostos localmente com YuNet durante
  o clipe. Dois ou mais rostos são marcados como outra pessoa detectada; o
  PIR continua sendo o gatilho e não há captura contínua da webcam.
- Com `google_drive.apagar_local_apos_upload=true`, a cópia MP4 é removida
  somente depois que o Drive confirma o upload. Validação: modelo YuNet
  carregado, `py_compile` e 268 testes `unittest` passaram.
- A autorização separada do Drive foi concluída e uma leitura autenticada da
  API respondeu sem erros. Nenhum vídeo de teste foi enviado; o primeiro envio
  acontecerá quando a vigilância detectar movimento e gravar um clipe real.
- A vigilância agora tenta confirmar o operador pelo vetor facial local durante
  o mesmo clipe. Se houver um único rosto confirmado, o alerta visual não é
  disparado; com dois ou mais rostos, ou rosto não confirmado, o alerta e o
  upload continuam. Como `dados/rosto.json` ainda não existe, a confirmação
  facial permanece inativa até o cadastro do rosto. Validação: 268 testes OK.

## 2026-11-07 — Fork Open Camera A53 (base inicial)

- Clonado Open Camera SourceForge em `C:\JARVIS\open-camera-a53` (fora do
  projeto JARVIS principal, GPL preservada). Commit base `0dd4cbe7`.
- Nova camada `net.sourceforge.opencamera.a53.DeviceCapabilityProfile`: lê
  todas as `CameraCharacteristics` de cada câmera e devolve um objeto que diz
  o que o HAL do SM-A536E realmente aceita (sem inventar RAW, MANUAL_SENSOR
  ou estabilização). Exporta JSON (schemaVersion=1) e relatório legível.
- Nova activity `DiagnosticActivity` registrada no AndroidManifest com seu
  próprio ícone de launcher ("A53 Diag"); exporta JSON em
  `getExternalFilesDir()/diagnostico/` e tem botão de compartilhar.
- `FileProvider` registrado em `xml/filepaths_a53.xml`.
- Testes unitários `DeviceCapabilityProfileTest` (pure JVM): JSON bem-formado,
  booleanos honestos (manualExposure só quando MANUAL_SENSOR + ranges;
  manualFocus só quando calibrado + minFocusDistance > 0 + MANUAL_SENSOR).
- Pendente: UI adaptativa ampla (esconder controles não suportados no
  MyPreferenceFragment, perfis Estável/Qualidade), teste instrumentado,
  comparação fotográfica no A53. Depende do aparelho em mãos.
- Build: JDK 21 (`C:\Program Files\Microsoft\jdk-21.0.13.21-hotspot`), SDK em
  `%LOCALAPPDATA%\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\Android\Sdk`.
  AGP 8.13.2 / Gradle 8.13 / compileSdk 36 / targetSdk 36 / minSdk 23.
  Toolchain do app pede Java 17; o Gradle resolve via auto-provisioning.

## 2026-11-10 — Tufenor Video Android: atualização e instalação no A53

- Projeto Android criado em `C:\JARVIS\video-archiver-android`, separado do
  fork Open Camera, com pacote `com.tufenor.video`.
- Integração local com `youtubedl-android` e FFmpeg para links públicos e
  coleções/playlists quando o extrator conseguir acessá-los. O app mantém
  histórico local, continua downloads interrompidos e permite limite de lote:
  `50` por padrão ou `0` para todos os itens disponíveis.
- O fluxo de publicação usa o compartilhamento seguro do Android: o usuário
  escolhe um vídeo, informa a legenda e confirma no aplicativo da rede social.
  Não há armazenamento de senhas nem publicação direta por API nesta versão.
- O ZIP Windows `FrequencyDownloader_Windows.zip` foi revisado sem executar o
  instalador automático; os 10 testes unittest fornecidos passaram (`OK`).
- Build Android validado com Gradle e JDK 17. APK debug gerado em
  `video-archiver-android/app/build/outputs/apk/debug/app-debug.apk`.
- APK instalado por ADB no Samsung SM-A536E. `MainActivity` abriu e a leitura
  do logcat não encontrou `FATAL EXCEPTION` do pacote.
- Limitações atuais: ainda não existe uma lista visual com caixas de seleção
  por item de um perfil; o lote é controlado pelo extrator. Downloads reais
  dependem de URL pública/autorizada e não foram simulados com credenciais.

## 2026-11-10 — Correção do mecanismo yt-dlp no Tufenor Video

- Diagnóstico confirmado pela tela do A53: o binário embutido era
  `yt-dlp 2025.11.12`, estava mais de 90 dias desatualizado e o extrator do
  site aparecia como quebrado.
- A biblioteca `youtubedl-android` já fornece atualização do binário; foi
  adicionado o botão `Atualizar mecanismo de sites`, usando o canal estável,
  sem shell, root ou instalação de pacote externo.
- Versão Android elevada para `0.2.0` (`versionCode=2`). Build concluído e APK
  reinstalado no `SM-A536E`.
- Validação no aparelho: a interface exibiu `Mecanismo atualizado. Tente o
  download novamente.` e não houve exceção fatal no logcat.
- Ainda é necessário testar com uma URL pública autorizada; a atualização do
  yt-dlp reduz a causa observada, mas não garante acesso a perfis privados,
  CAPTCHA, DRM ou extratores que mudem novamente.

## 2026-11-10 — Pré-visualização e seleção de vídeos

- O fluxo anterior baixava a coleção diretamente, sem mostrar os itens. Isso
  foi alterado: `Analisar vídeos` usa a saída JSON plana do yt-dlp e exibe os
  vídeos encontrados com caixas de seleção.
- Adicionados `Selecionar todos`, `Limpar` e `Baixar selecionados (N)`. Cada
  item selecionado é baixado individualmente, mantendo retomada, histórico e
  conversão para MP4.
- O teclado agora fecha ao iniciar análise, a janela usa `adjustResize` e o
  status aparece em um cartão visível, evitando que o teclado cubra o erro.
- Build e instalação verificados no A53; `MainActivity` abriu sem `FATAL
  EXCEPTION`. Falta apenas validação funcional com uma URL pública autorizada.

## 2026-11-10 — Normalização de links do Instagram

- A captura do A53 mostrou o erro real `[instagram:user] ... Unable to extract
  data` após um link de perfil com parâmetro `?obrf=...`.
- O app agora remove query string e fragmento de links do Instagram antes da
  análise, preservando o caminho público do perfil ou da publicação.
- A mensagem para falha de perfil foi tornada explícita: link direto de Reel ou
  vídeo público pode funcionar, mas perfil privado, exigência de login,
  CAPTCHA, limitação de taxa ou a quebra atual do extrator de perfis não são
  contornados pelo aplicativo.
- Build e reinstalação confirmados no A53; nenhuma exceção fatal encontrada.

## 2026-11-10 — Fluxo simples com login único no Instagram

- O caminho principal deixou de exigir exportação manual de cookies. Foi criada
  uma tela interna de login do Instagram com o botão `Concluir login e salvar
  neste aparelho`.
- Depois do primeiro login, o usuário pode colar somente o URL; a sessão local
  é convertida para o formato usado pelo yt-dlp e aplicada à análise e ao
  download.
- O armazenamento permanece local, sem envio de credenciais ou cookies. O
  botão `Remover sessão` apaga o arquivo e limpa os cookies do WebView.
- A importação manual continua disponível como opção avançada e valida o
  formato antes de aceitar o arquivo.
- Build, instalação e abertura no A53 confirmados sem exceção fatal. A
  extração real ainda depende da resposta atual do Instagram ao login.

## 2026-11-10 — Retorno automático do login Instagram

- A gravação mostrou que o botão de conclusão ficava quase invisível no rodapé
  do WebView e o usuário não retornava ao app.
- O login agora apresenta instrução e botão destacado no topo, detecta a sessão
  após o carregamento e retorna automaticamente para a tela principal quando
  `sessionid` ou `ds_user_id` estão disponíveis.
- Validação no A53: o fluxo retornou para `MainActivity` e exibiu `Instagram
  conectado`; nenhuma exceção fatal foi registrada.

## 2026-11-10 — Leitor autenticado para perfis Instagram

- O teste em vídeo confirmou que o login estava conectado, mas `Analisar
  vídeos` ainda enviava perfil do Instagram ao extrator de perfil do yt-dlp,
  que retornava `Unable to extract data`.
- Criada `InstagramProfileActivity`: abre o perfil autenticado no WebView,
  rola a página e coleta até o limite configurado de links `/reel/`, `/p/` e
  `/tv/`. Os links retornam à tela principal como itens selecionáveis e cada
  vídeo é baixado individualmente pelo yt-dlp.
- Links diretos continuam no caminho original. O leitor não tenta ultrapassar
  login, CAPTCHA, perfil privado sem acesso ou bloqueios da plataforma.
- Build, instalação e abertura validados no A53; nenhum `FATAL EXCEPTION`.
- Pendente: teste funcional com o perfil autenticado do usuário, pois não é
  correto simular ou registrar a sessão pessoal no ambiente de desenvolvimento.

## 2026-11-10 — Importação local de cookies autorizados

- Adicionado seletor de arquivo para importar um `cookies.txt` Netscape
  exportado pelo próprio usuário. O arquivo é copiado para o armazenamento
  privado do app e usado somente localmente com `--cookies`.
- Nenhum conteúdo do arquivo é impresso, compartilhado, enviado para servidor
  ou incluído no diagnóstico. O botão `Remover sessão` apaga a cópia local.
- A sessão importada é aplicada tanto à análise/listagem quanto ao download
  dos itens selecionados.
- Build e reinstalação validados no A53; `MainActivity` abriu sem exceção.
- Não foi possível provar o acesso ao perfil sem um arquivo de cookies
  autorizado e sem executar um download real do perfil.

## 2026-11-10 — Validação do arquivo de cookies

- As imagens mostraram que o usuário estava escolhendo dumps XML do Android
  (`window.xml`, `diag-color.xml`, `main-color.xml`), não um arquivo de sessão.
- O importador agora valida o cabeçalho Netscape (`# Netscape HTTP Cookie File`
  ou `# HTTP Cookie File`) antes de copiar o arquivo. XML e arquivos inválidos
  são rejeitados sem substituir uma sessão válida.
- Build e reinstalação confirmados no A53; nenhuma exceção fatal encontrada.

## 2026-11-10 — Teste real do leitor de perfil no Samsung A53

- O teste com o perfil autenticado `promptfy.pro` reproduziu o defeito: o
  WebView mostrava a grade com 25 publicações, mas o leitor informava zero.
- A causa foi confirmada no DOM: os links eram relativos e a expressão regular
  enviada ao JavaScript tinha barras duplicadas, fazendo `evaluateJavascript`
  retornar `null`. O leitor agora usa `a.href` e uma expressão JavaScript
  válida, sem gravar cookies ou URLs em log.
- O A53 passou a retornar 25 itens à tela principal, com seleção individual,
  `Selecionar todos` e limite de 50. A correção foi compilada, instalada e
  verificada sem `FATAL EXCEPTION`.
- Os links coletados também são normalizados para o formato canônico `/p/id/`
  ou `/reel/id/` antes do download.
- Um teste de download autorizado ainda retornou `No video formats found` em
  conteúdos do Instagram. Isso confirma uma limitação atual do extrator
  Instagram/yt-dlp para aquele item; não é correto declarar download em lote
  funcional enquanto essa etapa não passar com um Reel que forneça formato.

## 2026-11-10 — Download de Reel validado no A53

- O leitor de perfil passou a listar somente links `/reel/` como vídeos. Posts
  `/p/` continuam disponíveis quando o usuário cola o link diretamente, mas
  fotos e carrosséis não entram mais na lista de vídeos.
- No Samsung SM-A536E, o perfil autenticado retornou 11 Reels; um Reel foi
  selecionado e baixado com sucesso em MP4.
- O arquivo foi confirmado em `Android/data/com.tufenor.video/files/videos` e
  não houve `FATAL EXCEPTION` no logcat.
- A causa do erro anterior foi confirmada por relatos do próprio yt-dlp:
  posts de imagem/carrosséis podem terminar em `No video formats found` mesmo
  com sessão válida. O fluxo de perfil agora evita essa falsa seleção.

## 2026-11-15 — Equipe de diagnóstico JARVIS

- Criada a estrutura operacional inspirada no projeto P2P em `work/`:
  `TEAM_CAPABILITY_MATRIX.md`, `TEAM_EXECUTION_BRIEF_2026-11-15.md` e
  `task_registry.json`.
- A equipe foi reduzida aos módulos necessários para este incidente: J-J00
  coordenação, J-J01 runtime/backend, J-J02 voz/automação/hardware e J-J03
  qualidade/segurança/integração.
- A primeira rodada é somente leitura. Cada agente precisa devolver evidência,
  testes, limitações e próxima ação; não são permitidos segredos, deploy ou
  ações destrutivas.
- Diagnóstico paralelo iniciado; ainda não há correção aprovada nem declaração
  de que o JARVIS está funcional.

## 2026-11-15 — Núcleo independente de integrações

- A equipe confirmou que o núcleo não deve depender de `pc_agent`, câmera,
  localização, Alexa/MQTT ou outros serviços auxiliares. A ESP32 permanece uma
  integração opcional e independente.
- `jarvis/servidor.py` agora respeita `placa.ativar` e
  `agente_energia.ativar`; integrações desligadas não criam vigias nem geram
  erros recorrentes. Falhas de importação da Alexa/MQTT são registradas como
  indisponibilidade opcional, sem derrubar a API.
- A configuração local deixou `agente_energia.ativar=false`; a placa continua
  habilitada para ser reativada quando o HTTP da ESP32 estiver disponível.
- Validação: `python -m unittest discover -s tests -q` — **294 testes OK**;
  smoke test do servidor — `/api/saude` 200 e `/api/diagnostico` 200 sem
  `pc_agent` escutando na porta 8765.
- Limitação aberta: a ESP32 responde a ping, mas a porta HTTP 80 não respondeu
  nesta sessão; isso não impede o núcleo de subir, mas mantém os recursos da
  placa indisponíveis até o firmware/servidor HTTP voltar.

### Validação final desta rodada

- `GET /api/saude` retornou `{"ok":true}`.
- `GET /api/diagnostico` confirmou microfone aberto, Whisper pronto em CUDA,
  VAD pronto e estado de repouso.
- `POST /api/comando` com comando de hora retornou `{"ok":true}` e registrou
  resposta em português.
- O `pc_agent` não foi iniciado (`agente_energia.ativar=false`); o núcleo
  permaneceu disponível sozinho.
- O incidente da ESP32 foi preservado: a placa está alcançável, mas o HTTP 80
  ainda não aceita conexão.

### 2026-11-19 — entendimento de voz e persona amigo/mordomo

- Ajustei a conversa padrão para permanecer aberta por 30 segundos depois do
  primeiro chamado, sem exigir repetir “Jarvis” em cada frase. Isso evita que
  pedidos seguintes sejam descartados pelo filtro de áudio ambiente.
- Aumentei o fim de silêncio da segmentação para 1,8 s, preservando pausas
  naturais antes de enviar a fala ao Whisper.
- Ampliei as grafias aceitas do chamado (`javis`, `já vis`, `jar vis`, `jarves`,
  entre outras) e cobri o comportamento com testes.
- Reforcei no prompt a personalidade de amigo atento e mordomo digital:
  próximo, prático, discreto e proativo, sem perder confirmações de segurança.
- Validação: `python -m unittest tests.test_agente tests.test_servidor tests.test_vozes -q` — **127 testes OK**.



## 2026-11-20 — Tab 3 SM-T210, ROM e integração MoneyIA

- Identificado por ADB em recovery: hardware `SM-T210/lt02`; sistema presente era LineageOS 14.1 `lt023g`/SM-T211. Um reboot normal voltou ao TWRP.
- Salvos PIT e backups de KERNEL, SYSTEM e RECOVERY em `C:\Users\tufen\Downloads\SM-T210-restore-20261120`. USER/NVM não foram tocados.
- Firmware oficial T210XXBNI1/TPA validado; extraídas as imagens de boot e system e conferido o tamanho contra PIT.
- Samloader e Heimdall detectaram USB/Download Mode, mas falharam na negociação antes de gravar qualquer imagem. Tablet permaneceu em Download Mode; Android ainda não inicia.
- Aurora, COO/Chefe de Gabinete do MoneyIA, foi consultada na conversa conectada. Recomendou não insistir em flash sem protocolo/driver verificado e não alterar USER/NVM. Jarvis/MoneyIA deve entrar depois como APK/PWA comum para Android 4.4.2, com APIs restritas e aprovações auditadas; rejeitou a implantação do ZIP de ROM devido a riscos de shell, áudio, credenciais e instalador incompleto.
- Atualizado `docs/revisao-jarvis-os-v4-rom-suite-2026-11-20.md` com o estado atual. Não instalar Jarvis ainda: falta boot Android normal e validação no próprio T210.

### 2026-11-20 — requisito de ROM JarvisOS e nova hipótese para o handshake

- Correção de escopo solicitada pelo usuário: entregar uma **ROM JarvisOS integrada ao sistema e flashável para SM-T210**, não um APK isolado. Um APK pode ser parte do sistema da ROM, mas não é o produto final.
- Não usar a base `lt023g`/SM-T211 que está no aparelho, nem aprovar o ZIP v4 analisado: o hardware confirmado é `SM-T210/lt02` e o ZIP v4 não é instalador de ROM seguro.
- Pesquisa atual localizou CM11 não oficial para `lt02wifi` de 2017; ainda não baixada nem inspecionada e não aprovada. Relato recente específico do SM-T210 aponta possível incompatibilidade de painel nessa família CM11.
- O firmware Samsung T210XXBNI1 já extraído é uma base candidata mais conservadora, porém a imagem `system.img` expandida tem ~1,5 GB e o computador está com apenas ~585 MB livres em C: e ~556 MB em G:. A montagem local de uma ROM completa precisa de uma estratégia de armazenamento/build antes de ser possível.
- O USB continua em Download Mode (`04E8:685D`), ADB não lista o aparelho e nenhuma partição foi gravada. Pesquisa sobre um caso do mesmo modelo descobriu uma hipótese forte: o reset USB pré-handshake do Heimdall pode desativar o canal de dados de certos bootloaders antigos. Ainda falta testar um handshake sem reset neste dispositivo; isso não prova que o bootloader está recuperável.
- Testado o handshake Odin sem chamar reset USB, usando PyUSB/libusb: interface 1 foi reivindicada, DTR/RTS habilitados, endpoints 0x02/0x81 limpos e `ODIN` enviado (4 bytes), mas não chegou resposta `LOKE` em 3 s. Isso confirma que o endpoint de dados não respondeu nesta sessão. Ainda não foi feito ciclo físico de energia; nenhum dado de firmware foi enviado.
- O relatório detalhado foi atualizado em `docs/revisao-jarvis-os-v4-rom-suite-2026-11-20.md`. Nenhum teste de ROM, compilação JarvisOS ou gravação foi feito nesta atualização.

### 2026-11-25 — proxy JARVIS para a fila de propostas MoneyIA

- `jarvis/moneyia.py` passou a expor `proposalDispatch` no resumo e as rotas autenticadas de leitura, claim e registro de evidência para a fila `PD-xxx` da Mesa.
- A ponte continua encaminhando para `http://127.0.0.1:8899`; nenhum envio externo ou confirmação de plataforma é criado pelo proxy.
- Validação estática: `python -m py_compile jarvis/moneyia.py` passou. O servidor JARVIS foi recarregado em modo servidor, `/api/saude` respondeu 200 e a rota de propostas retornou os seis despachos `PD-001` a `PD-006`.

## 2026-11-25 — Sonnet, fila de voz e diagnóstico do tablet/ESP32

- O JARVIS do PC foi configurado para Claude Sonnet 4.6 e usa a chave já guardada
  em `.env`; o carregador agora prioriza esse arquivo sobre uma variável de
  ambiente herdada. A chave não foi exibida nem registrada.
- A entrada de pedidos agora mantém uma fila ordenada de até cinco solicitações
  enquanto uma tarefa está em andamento. Ao atingir cinco, o reconhecimento
  pausa e volta quando a fila termina. Uma ação perigosa continua aguardando
  confirmação falada antes de executar. Uma fala com até cinco chamadas de
  ferramenta pode ser atendida no mesmo turno; pedidos acima desse limite são
  recusados sem executar ações.
- Validação: `py_compile` passou; `python -m unittest tests.test_agente -q`
  — **51 testes OK**. A suíte completa rodou 300 testes: 298 OK e dois testes
  antigos falharam em expectativas de liberação de tela e texto do painel
  móvel, áreas previamente alteradas e fora desta fila de voz.
- O aparelho ADB conectado é SM-T211 / Android 4.4.2. O JarvisOS 2.1 foi
  compilado, mas a atualização foi recusada por assinatura diferente da versão
  instalada (v1.0). O app e os dados existentes foram preservados; a chave
  privada antiga não foi encontrada. A tela atualizada ainda não foi validada
  no tablet.
- A placa responde a ping em `192.168.0.7`, mas não aceita conexão TCP na porta
  80. O endereço configurado atualmente (`192.168.0.10`) não responde. Portanto
  sensores e controle da placa seguem indisponíveis pelo JARVIS até o servidor
  HTTP da ESP32 voltar; nenhuma configuração da placa foi apagada.
- A integração Kambia permanece no estado já configurado e aparece offline no
  painel; esta rodada não alterou nem iniciou operações financeiras.

### Complemento — endereço local da ESP32

- Alinhado `jarvis/config.json → placa.url` com o IP `192.168.0.7` registrado
  no briefing e identificado na tabela de vizinhos da rede. As demais opções
  atuais foram preservadas.
- Verificação: o serviço do JARVIS responde em `127.0.0.1:8080` e microfone/
  Whisper aparecem ativos no diagnóstico. A ESP32 responde na rede local, mas
  sua porta HTTP 80 expirou em `/status`; leituras e ações ainda não estão
  disponíveis. A instância já aberta mantém a configuração carregada na
  memória e precisa ser reiniciada para aplicar o IP corrigido.

### Complemento — Tab 3 e abertura do JARVIS na tela secundária

- O Tab 3 conectado confirmou `SM-T211`, Android 4.4.2/API 19. A tela inicial
  apontava para `/sdcard/jarvis/jarvis_tab3v2.html`, arquivo que não existia.
  Publicada a interface compatível `tab3/jarvis_tab3_os.html` nesse caminho
  exato (40.204 bytes) e reaberto `com.jarvis.os/.MainActivity`; o arquivo está
  presente e a atividade voltou ao primeiro plano. O APK instalado permaneceu
  na versão 1.0; não foi substituído nem teve seus dados apagados.
- No PC, `janela.tela_repouso` foi ajustado para `1` (tela secundária). O
  iniciador oculto abriu uma única janela J.A.R.V.I.S.; posição verificada no
  segundo monitor (x=1920, y=-637). `/api/saude` respondeu `ok=true`.
- O watchdog da ponte foi pausado durante a limpeza das tentativas duplicadas
  e depois liberado novamente; foi renomeado o marcador temporário para
  `tab3/jarvis_pausado.released`.
- Limite da verificação do tablet: ADB confirmou arquivo e atividade em primeiro
  plano, mas não foi possível capturar a renderização da tela para confirmação
  visual. A atualização do APK continua separada e pendente por incompatibilidade
  de assinatura da versão instalada.


### 2026-11-25 — voz confirmada e painel móvel no Tab 3

- Diagnóstico do PC: microfone aberto, Whisper CUDA pronto, sem falhas de
  transcrição e Claude Sonnet 4.6 online. A frase capturada antes do teste não
  continha o chamado “Jarvis” e foi corretamente ignorada pela proteção contra
  áudio ambiente. Um comando de diagnóstico por texto recebeu resposta do
  cérebro; em seguida, o usuário falou “Jarvis, que horas são?” e confirmou que
  o JARVIS respondeu em voz. Nenhum ajuste de microfone ou chave foi alterado.
- O PC está atualmente em `192.168.0.2` (o endereço antigo `192.168.0.6` não
  é mais o endereço ativo). O serviço JARVIS responde na rede local em `:8080`;
  `/mobile?dispositivo=tablet` abre o login do painel e, após autenticação,
  serve o painel móvel.
- O Tab 3 conectado é `SM-T211`, IP `192.168.0.12`. Ele alcança o PC por ping.
  Publicada a página de entrada `tab3/jarvis_tab3_launcher.html` no caminho
  local que o app instalado solicita (`/sdcard/jarvis/jarvis_tab3v2.html`),
  preservando a página anterior como
  `/sdcard/jarvis/jarvis_tab3v2.html.pre_mobile_backup`. A atividade do app
  voltou ao primeiro plano; o usuário confirmou que vê o painel móvel.
- Verificações desta etapa: `node --check` do JavaScript do lançador; rota
  móvel retornou login HTTP 200 após o redirecionamento; ping do tablet para o
  PC sem perda; resposta falada confirmada pelo usuário.
- Pendências que ainda impedem declarar todo o ecossistema concluído: o serviço
  HTTP da ESP32 em `192.168.0.7:80` segue sem resposta, portanto sensores e
  ações da placa não estão operacionais pelo painel. A ROM JarvisOS não foi
  gravada: o tablet conectado é `SM-T211`, enquanto a base ROM anteriormente
  considerada era para `SM-T210`; não se deve instalar imagem de outro modelo.
  O painel móvel está funcional como interface WebView e não substitui a ROM.

- Conferência externa dos alvos da ROM em 25/11: a lista de dispositivos
  identifica `lt023g` como SM-T211 e `lt02wifi` como SM-T210. O repositório
  público de device tree do SM-T211 descreve a árvore LineageOS 14.1 como WIP,
  ainda incompleta, sem release. Portanto, a tela móvel foi concluída; a ROM
  integrada continua sem base verificável para gravação segura.
