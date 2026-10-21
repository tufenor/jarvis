const stateText = {
  STANDBY: 'Aguardando a palavra de ativação “Jarvis”.',
  LISTENING: 'Microfone ativo: diga o comando agora.',
  THINKING: 'Interpretando o pedido com segurança.',
  SPEAKING: 'Resposta pronta para ser reproduzida.',
  ERROR: 'Verifique o módulo indicado no log.'
};
const label = document.querySelector('[data-state-label]');
const help = document.querySelector('[data-state-help]');
const interactions = document.querySelector('#interaction-list');
function setState(state) { label.textContent = state; help.textContent = stateText[state] || stateText.STANDBY; document.body.dataset.state = state; }
document.querySelectorAll('[data-state]').forEach(button => button.addEventListener('click', () => setState(button.dataset.state)));
document.querySelector('#send-command').addEventListener('click', () => {
  const input = document.querySelector('#command-input'); const value = input.value.trim();
  if (!value) return;
  const empty = interactions.querySelector('li'); if (empty && empty.textContent.startsWith('Nenhuma')) empty.remove();
  const item = document.createElement('li'); item.textContent = `Você: ${value}`; interactions.prepend(item); input.value = ''; setState('THINKING');
  document.querySelector('#command-feedback').textContent = 'Comando registrado. A integração com a API local será conectada na próxima etapa.';
  window.setTimeout(() => setState('STANDBY'), 900);
});
document.querySelector('#command-input').addEventListener('keydown', event => { if (event.key === 'Enter') document.querySelector('#send-command').click(); });
function updateDemoMetrics() { document.querySelector('[data-metric="cpu"]').textContent = `${Math.floor(12 + Math.random() * 8)}%`; document.querySelector('[data-metric="ram"]').textContent = `${Math.floor(42 + Math.random() * 10)}%`; document.querySelector('[data-metric="ip"]').textContent = '127.0.0.1'; }
updateDemoMetrics();
