# Painel visual JARVIS

Wireframe estático do assistente no computador. Foi criado sem framework ou CDN, mas ainda não está conectado a uma API: estados e métricas exibidos nele são de demonstração e não devem ser tratados como telemetria real.

O painel operacional do hardware está em `firmware/micropython/mobile_panel.py` e é servido pela ESP32 na própria rede local. Ele abre no Safari do iPhone e em navegadores de computador pelo mesmo endereço/IP da placa. Não requer instalação de app nem assinatura.

## Decisões de UX/UI aplicadas

- Estados visíveis: STANDBY, LISTENING, THINKING, SPEAKING e ERROR.
- Hierarquia: estado principal primeiro, telemetria depois, comando manual e log por último.
- Contraste alto, foco visível, navegação por teclado e alvos de toque grandes.
- Campo de texto como alternativa ao microfone.
- `aria-live` para feedback de comando.
- Respeito a `prefers-reduced-motion`.
- Layout responsivo para monitor, notebook, tablet e celular.

## Próxima conexão

O wireframe do PC ainda precisará de um serviço local Windows para se tornar um chat real. Não enviar comandos a `POST /command` até existir um backend com autenticação, allowlist de ações e testes.
