# Matriz de capacidades da equipe — JARVIS

**Versão:** 2026-11-15 (America/Manaus)  
**Estado:** equipe de diagnóstico em execução; nenhum agente pode declarar o sistema resolvido sem evidência reproduzível.

## Regras operacionais

Cada área trabalha apenas no seu módulo e entrega: observações, comandos/checagens, resultados, arquivos alterados, testes, limitações, bloqueios e próxima ação. Nenhuma área solicita ou imprime senha, token, cookie, chave, certificado ou dado pessoal. Mudanças críticas precisam de revisão independente pelo coordenador.

O diagnóstico começa em modo somente leitura. Alterações só entram depois de uma causa reproduzível e devem ser pequenas, reversíveis e acompanhadas de teste. Não há deploy, exclusão de dados ou alteração de firmware nesta fase.

## Papéis

| Papel | Responsabilidade | Entrega mínima |
| --- | --- | --- |
| J-J00 | Coordenação e integração | checkpoint, dependências, decisão, gate e consolidação; não aprova a própria correção crítica |
| J-J01 | Runtime e backend | entrypoint, dependências, FastAPI, configuração, processos, logs sanitizados e reprodução do erro |
| J-J02 | Voz, automação e hardware | microfone, VAD/Whisper, TTS, eco, automação, ESP32/PIR e conectividade |
| J-J03 | Qualidade, segurança e integração | testes, permissões, processos duplicados, riscos, critérios de aceite e revisão independente |

## Critério de aceite

O JARVIS só pode ser marcado como funcional quando houver:

1. causa do defeito documentada;
2. correção aplicada ou bloqueio externo claramente identificado;
3. teste reproduzível antes/depois;
4. inicialização limpa e ausência de processos duplicados;
5. voz, painel, ferramenta e sensores verificados separadamente;
6. nenhum segredo exposto e nenhuma ação destrutiva sem confirmação.

“Agente iniciado”, “prompt enviado” ou “janela abriu” não equivalem a funcionamento completo.
