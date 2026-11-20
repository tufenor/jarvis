# Revisão estática — jarvis_os_v4_rom_suite

Data: 20/11/2026  
Escopo: inspeção somente leitura do ZIP em `C:\Users\tufen\Downloads\jarvis_os_v4_rom_suite.zip`, dos arquivos de integração do MoneyIA e da disponibilidade ADB do Tab 3. Nenhum script do pacote foi executado; nada foi instalado ou enviado à placa.

## Parecer

**Não instalar nem flashear este ZIP no Tab 3.** O arquivo não é um pacote de atualização Android pronto para recovery. A estrutura está sob uma pasta `rom/`, não contém `META-INF/com/google/android/update-binary`, não traz o APK `JarvisOS` e o instalador procura diretórios na raiz que não existem no ZIP. Além disso, o `updater-script` apaga aplicativos Samsung antes de extrair os arquivos. Um recovery compatível pode, portanto, começar a apagar o sistema e depois falhar na instalação. O script não restringe o modelo do dispositivo.

O formato convencional do recovery precisa encontrar o instalador no local esperado pelo recovery; veja a implementação do [TeamWin](https://github.com/TeamWin/Team-Win-Recovery-Project/blob/android-9.0/install.cpp). A estrutura examinada não cumpre isso.

## Falhas e riscos encontrados

1. **Pacote incompleto/inconsistente:** conteúdo em `rom/META-INF/...` e `rom/system/...`, enquanto o instalador extrai `system/` da raiz; ausência de `update-binary` e de APK compilado. As fontes Java e o HTML solto não substituem um APK instalável.
2. **Risco de boot:** o instalador remove launcher e outros componentes Samsung antes da extração, sem validar modelo, versão Android ou partição de destino. Se a extração falhar, pode deixar o sistema sem componentes essenciais.
3. **A ponte de PC viola os limites do JARVIS:** `pc/pc_shell_bridge.py` escuta em todas as interfaces por padrão, aceita token padrão, permite CORS amplo e expõe execução arbitrária de CMD/PowerShell, inclusive elevação administrativa. Isso contradiz a lista fechada de ferramentas do projeto; não executar nem integrar essa ponte.
4. **Áudio sem proteção adequada:** o receptor TCP em `0.0.0.0:8766` não autentica nem cifra o áudio. O serviço Java tenta manter o microfone aberto e transmitir PCM. Não instalar como serviço privilegiado nem expor na rede.
5. **Painel não é uma barreira de segurança:** há credencial/PIN estático de demonstração, armazenamento no `localStorage`, comandos enviados ao endpoint arbitrário e inserção de conteúdo sem escape. O bloqueio visual não autentica o usuário.
6. **Sincronização externa não aprovada:** `pc/drive_sync.py` move dados para Google Drive/rclone. Não executar nem habilitar upload sem escopo e consentimento específicos.
7. **IR depende do hardware:** o código usa `ConsumerIrManager` (API 19+) e deve verificar `hasIrEmitter()` antes de qualquer transmissão. A documentação Android descreve esse requisito e limita cada padrão transmitido a menos de dois segundos: [ConsumerIrManager](https://developer.android.com/reference/android/hardware/ConsumerIrManager?authuser=661122158). Não há prova de que o Tab 3 tenha emissor IR funcional.

## O que pode ser reaproveitado

O HTML pode servir apenas como referência visual/protótipo depois de remover PINs demonstrativos, execução de comandos, sincronização externa e qualquer coleta/transmissão de áudio. A eventual aplicação deve ser construída como painel local limitado, com autenticação real e APIs específicas. O shell deve permanecer sob o conjunto fechado de ações do JARVIS. O áudio deve exigir autenticação, proteção de transporte e consentimento explícito.

## Dependências para retomar

- **Aurora:** os documentos MoneyIA a identificam como COO/Chefe de Gabinete, mas não há conversa/canal acessível com ela neste ambiente. A interface aberta do DeepSeek estava na página de recarga, não em um chat; nenhuma mensagem foi enviada e nenhuma resposta foi atribuída a Aurora. O alinhamento dela permanece pendente até o usuário abrir ou fornecer o canal correto.
- **Dispositivo:** a verificação ADB deste turno não listou dispositivo conectado. O histórico de memória menciona um SM-T211 e instalação anterior de LineageOS 14.1, mas o boot normal não tinha sido confirmado naquele registro; modelo/ROM atuais precisam ser lidos do dispositivo antes de preparar qualquer artefato.
- **Próxima revisão técnica:** reconstruir um APK separado para o modelo/versão confirmados, sem substituir componentes do sistema; validar permissões, assinatura, compatibilidade, recuperação/backup e instalar primeiro como APK comum. Só considerar uma ROM depois de corrigir o instalador, validar hashes e testar recuperação em cópia/ambiente recuperável.

## Atualização do diagnóstico do Tab 3 — 20/11/2026

- ADB no recovery identificou o hardware como **SM-T210 / lt02**. O sistema instalado reporta **LineageOS 14.1 / lt023g / SM-T211**; essa divergência explica por que não se deve tentar a imagem T211 no equipamento. Um reboot normal voltou ao TWRP e não iniciou Android.
- PIT foi lido sem escrita e confirma KERNEL (ID 9), RECOVERY (ID 10), NVM (ID 12), SYSTEM (ID 14) e USER (ID 17). Cópias locais das partições KERNEL, SYSTEM e RECOVERY e do PIT estão em `C:\Users\tufen\Downloads\SM-T210-restore-20261120`. USER e NVM não foram alterados.
- O firmware Samsung T210XXBNI1 para SM-T210 foi baixado do FUS para a região TPA. O ZIP passou teste de integridade e o TAR AP passou verificação MD5. Imagens extraídas: `boot.img` SHA-256 `81ed82cc22acc0dfa7f0e62f8ff50d7b0826a9903da2a15f70cf6fe88f88a9fe`; `system.img` SHA-256 `ebbb80df5b7dfe9ba6b7cbbbedba2d2d5cf2e5e38734bb738d5df162a927938dc`. A imagem system é Android sparse e expande para 1.507.852.288 bytes, igual ao tamanho de SYSTEM no PIT; boot.img cabe em KERNEL. **Compatibilidade de tamanho não prova compatibilidade de flash.**
- Samloader detectou o modo Download, mas a abertura da sessão Odin falhou antes de enviar imagens; a tentativa somente leitura de reler PIT também falhou. Heimdall 1.4.0 detectou o USB, mas `print-pit` falhou ao enviar a consulta `ODIN`. Nenhuma imagem foi gravada. Não trocar o driver USB nem repetir flash às cegas.
- A orientação da Aurora, COO/Chefe de Gabinete do projeto MoneyIA, após atualização: parar tentativas cegas, não tocar em USER/NVM, priorizar caminho confiável específico ao SM-T210 e declarar recuperação apenas após boot normal, ADB estável e reinicialização validada. Para integração posterior, preparar APK/PWA comum para Android 4.4.2, sem root/shell, com APIs MoneyIA fechadas, autenticação e confirmação auditada; não portar o ZIP da ROM.
- O tablet terminou esta rodada em **Download Mode**. Como o protocolo não concluiu handshake, a próxima recuperação deve usar ferramenta/driver verificados para o bootloader T210; se não houver caminho confiável, interromper e encaminhar à assistência com PIT, hashes e firmware.

## Evidências e limites

- ZIP listado e inspecionado sem extração para execução. Nenhum código foi rodado.
- Foram feitas leituras ADB/recovery, reboot normal, leitura PIT e backups de KERNEL/SYSTEM/RECOVERY; também foram tentados Samloader e Heimdall, sem envio de imagem. A tentativa de inicialização normal retornou ao recovery.
- O modo Download foi detectado no USB; operações de gravação falharam antes do primeiro bloco. Nenhuma instalação Jarvis, decisão MoneyIA, transferência de áudio, execução de comando ou upload foi realizado.
- O checkout JARVIS já tinha várias alterações e arquivos não rastreados antes desta revisão; não foi feito commit nem limpeza.

## Requisito atualizado pelo usuário — 20/11/2026

- O resultado pedido é uma **ROM JarvisOS completa e flashável para o SM-T210**. Um APK instalado separadamente não atende ao pedido. Um APK ou serviço Android pode existir apenas como componente integrado à ROM, com a interface Jarvis iniciando como parte do sistema.
- O pacote de saída precisa conter uma base Android compatível com `SM-T210/lt02wifi`, a integração JarvisOS no sistema, instalador de recovery com validação explícita do modelo e instruções/validação de recuperação. Não usar build `lt023g`/SM-T211.
- O usuário autorizou prosseguir mesmo se a tentativa de ROM causar problemas no tablet; isso não muda os limites de segurança para não gravar uma imagem de modelo incompatível ou pacote não verificado.
- Pesquisa atual encontrou uma ROM comunitária `cm-11-20171214-UNOFFICIAL-lt02wifi.zip` (AndroidFileHost, 205,3 MB, 14/12/2017, MD5 publicado `5a95476c790ad708c47c6bb2cb01eeff`). Ainda não foi baixada nem inspecionada; fonte secundária recente relata abandono do CM11 e variante de painel com faixas, então não é base aprovada para gravação.
- A prioridade de base continua sendo o firmware oficial SM-T210/TPA já baixado, com JarvisOS integrado como camada de sistema. A compilação local de uma ROM completa está bloqueada no momento por espaço livre insuficiente: ~585 MB em C: e ~556 MB em G:, frente a imagens do sistema acima de 1,5 GB descompactadas.
- A investigação do handshake encontrou um relato técnico recente do próprio SM-T210: o Heimdall faz reset USB antes de enviar `ODIN`, e em certos bootloaders antigos isso pode interromper o canal de dados. É uma hipótese forte para o erro observado, ainda sem reprodução/validação neste tablet. Próximo passo técnico é um handshake somente de leitura sem reset USB; só depois avaliar qualquer gravação.
- O handshake sem reset foi tentado neste tablet com PyUSB/libusb. Interface 1 abriu; DTR/RTS e limpeza de endpoints 0x02/0x81 passaram; `ODIN` foi enviado com 4 bytes; nenhuma resposta `LOKE` chegou em 3 s. O endpoint permanece sem resposta nesta sessão. O relato [The ROM That Was Not LineageOS](https://raulcasado.com/en/blog/samsung-tab3-custom-rom/) diz que, no caso descrito, foi necessário cortar a alimentação do tablet para recuperar o canal de dados antes de repetir sem reset; isso ainda não foi possível aqui.
- A página [AndroidFileHost para o CM11 lt02wifi](https://androidfilehost.com/?fid=817906626617952588) publica tamanho 205,3 MB, data de 14/12/2017 e MD5 `5a95476c790ad708c47c6bb2cb01eeff`. A ROM continua sem download/análise. O mesmo relato técnico descreve linhas na tela em uma variante de painel e classifica o desenvolvimento CM11 como abandonado; não é uma base escolhida para a JarvisOS.
- Estado observado agora: USB `04E8:685D` aparece como `SAMSUNG USB` em Download Mode; ADB vazio. Nenhuma imagem foi escrita. O pacote JarvisOS v4 continua recusado como instalador incompleto e inseguro.
