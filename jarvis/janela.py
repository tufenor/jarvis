"""Janela de aplicativo do JARVIS (pywebview / Edge WebView2), com troca de monitor.

Comportamento pedido: em repouso ela fica na tela secundária; quando o
usuário chama "Jarvis", ela vem para a tela de chamada (a principal, por
padrão). "Muda de tela" / "chega pra lá" leva para o outro monitor.
"""
import threading

NOMES_TELA = {"primeira": 0, "segunda": 1}


class Janela:
    def __init__(self, config):
        self.tela_chamada = config.get("tela_chamada", 0)
        self.tela_repouso = config.get("tela_repouso", 1)
        self.janela = None
        self.atual = None
        self.trava = threading.Lock()

    # ---- criação (thread principal) -------------------------------------------

    def criar(self, url):
        import webview
        self.janela = webview.create_window(
            "J.A.R.V.I.S.", url, frameless=True, easy_drag=False,
            background_color="#06080a", text_select=True,
        )
        return self.janela

    def telas(self):
        import webview
        # Principal primeiro: é a que o Windows põe em (0, 0).
        return sorted(webview.screens, key=lambda s: (s.x != 0 or s.y != 0, s.x, s.y))

    # ---- movimentos (podem vir de qualquer thread) -----------------------------

    def ir_para(self, indice):
        if not self.janela:
            return None
        telas = self.telas()
        indice = indice % len(telas)
        t = telas[indice]
        with self.trava:
            self.janela.restore()
            self.janela.move(t.x, t.y)
            self.janela.resize(t.width, t.height)
            self.atual = indice
        return indice

    def chamar(self):
        indice = self.ir_para(self.tela_chamada)
        if self.janela:
            # on_top liga e desliga: só para a janela furar a fila e vir para frente.
            self.janela.on_top = True
            self.janela.on_top = False
        return indice

    def repousar(self):
        if self.atual != self.tela_repouso:
            return self.ir_para(self.tela_repouso)
        return self.atual

    def mudar(self, qual):
        """qual: 'primeira', 'segunda' ou 'outra'. Devolve o número da tela (1 ou 2)."""
        if qual == "outra":
            destino = 1 - (self.atual or 0) if len(self.telas()) > 1 else 0
        else:
            destino = NOMES_TELA[qual]
        indice = self.ir_para(destino)
        if self.janela:
            self.janela.on_top = True
            self.janela.on_top = False
        return (indice or 0) + 1
