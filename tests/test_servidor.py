import sys
import unittest
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jarvis.estado import Painel
from jarvis.placa import descrever_erro
from jarvis.servidor import criar_app

CONFIG = {
    "host": "127.0.0.1",
    "porta": 0,
    "placa": {"url": "http://placa.invalida", "intervalo_s": 3, "timeout_s": 1},
    "agente_energia": {"url": "http://agente.invalido", "intervalo_s": 10},
    "cerebro": {"tipo": "simulado", "modelo": "claude-haiku-5-5"},
}


class PlacaFalsa:
    def __init__(self, falhar=False):
        self.falhar = falhar
        self.acoes = []

    async def ler_status(self):
        return {"temperatura": 27, "umidade": 40, "movimento": False, "led": True, "led_manual": False}

    async def acao(self, nome):
        if self.falhar:
            raise httpx.ConnectTimeout("sem conexão")
        self.acoes.append(nome)

    async def fechar(self):
        pass


class ServidorTests(unittest.TestCase):
    def cliente(self, placa=None):
        self.placa = placa or PlacaFalsa()
        self.app = criar_app(CONFIG, placa=self.placa, iniciar_vigias=False)
        return TestClient(self.app)

    def test_pagina_inicial_serve_a_interface(self):
        with self.cliente() as c:
            r = c.get("/")
            self.assertEqual(r.status_code, 200)
            self.assertIn("J.A.R.V.I.S.", r.text)
            self.assertEqual(c.get("/interface/nucleo.js").status_code, 200)

    def test_websocket_entrega_o_retrato_ao_conectar(self):
        with self.cliente() as c, c.websocket_connect("/ws") as ws:
            msg = ws.receive_json()
            self.assertEqual(msg["tipo"], "estado")
            self.assertEqual(msg["agente"]["estado"], "repouso")
            self.assertIn("alertas", msg)

    def test_comando_vazio_e_recusado(self):
        with self.cliente() as c:
            self.assertEqual(c.post("/api/comando", json={"texto": "   "}).status_code, 400)

    def test_acao_fora_da_lista_e_recusada_sem_tocar_a_placa(self):
        with self.cliente() as c:
            self.assertEqual(c.post("/api/acao/formatar_disco").status_code, 404)
            self.assertEqual(self.placa.acoes, [])

    def test_acao_de_luz_chega_na_placa_e_vai_para_o_log(self):
        with self.cliente() as c:
            self.assertEqual(c.post("/api/acao/luz_ligar").status_code, 200)
            self.assertEqual(self.placa.acoes, ["luz_ligar"])
            self.assertEqual(self.app.state.painel.atividade[0]["tipo"], "acao")

    def test_falha_da_placa_vira_502_e_erro_no_log_em_vez_de_sucesso_falso(self):
        with self.cliente(PlacaFalsa(falhar=True)) as c:
            r = c.post("/api/acao/luz_desligar")
            self.assertEqual(r.status_code, 502)
            self.assertEqual(self.app.state.painel.atividade[0]["tipo"], "erro")

    def test_cancelar_volta_ao_repouso(self):
        with self.cliente() as c:
            c.post("/api/comando", json={"texto": "teste"})
            self.assertEqual(c.post("/api/cancelar").status_code, 200)
            self.assertEqual(self.app.state.painel.agente["estado"], "repouso")

    def test_demonstracao_desconhecida_404(self):
        with self.cliente() as c:
            self.assertEqual(c.post("/api/demonstracao/xyz").status_code, 404)


class AlertasTests(unittest.TestCase):
    def test_placa_offline_e_alerta_critico(self):
        p = Painel()
        p.placa.update(online=False, erro="sem rota")
        self.assertEqual(p.alertas()[0]["nivel"], "critico")

    def test_alertas_somem_quando_a_causa_some(self):
        p = Painel()
        p.placa.update(online=True, erro=None, temperatura=33, umidade=15, movimento=True)
        self.assertEqual(len(p.alertas()), 3)
        p.placa.update(temperatura=25, umidade=45, movimento=False)
        self.assertEqual(p.alertas(), [])

    def test_estado_desconhecido_e_recusado(self):
        with self.assertRaises(ValueError):
            Painel().mudar_agente("dancando")

    def test_erro_de_conexao_vira_mensagem_legivel(self):
        self.assertIn("travado", descrever_erro(httpx.ConnectTimeout("x")))


if __name__ == "__main__":
    unittest.main()
