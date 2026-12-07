import asyncio
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jarvis.jornal import Jornal, classificar_regras


def cliente_ollama(resposta=None, falhar=False):
    def handler(pedido):
        if falhar:
            raise httpx.ConnectError("sem ollama", request=pedido)
        return httpx.Response(200, json={"response": json.dumps(resposta)})
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


class JornalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self.tmp.name) / "jornal"
        self.ontem = datetime(2026, 12, 6, 9, 0)
        self.hoje = datetime(2026, 12, 7, 10, 0)

    def tearDown(self):
        self.tmp.cleanup()

    def jornal(self, cliente=None, limite=200):
        return Jornal(self.pasta, cliente=cliente, limite=limite)

    def test_regras_classificam_sem_ia(self):
        self.assertEqual(classificar_regras("Pagamento vence hoje")["importancia"], "urgente")
        self.assertEqual(classificar_regras("Pode me mandar o orçamento?")["importancia"], "importante")
        self.assertEqual(classificar_regras("bom dia")["importancia"], "ignorar")
        self.assertEqual(classificar_regras("qual o horário de sábado para visitar a loja hoje?")["importancia"], "importante")

    def test_processa_com_ollama_e_marca_origem(self):
        j = self.jornal(cliente_ollama({"importancia": "importante", "resumo": "Pede orçamento"}))
        j.ingerir("Conta A", "Oi, preciso do orçamento", agora=self.hoje)
        self.assertEqual(asyncio.run(j.processar_lote(1)), 1)
        item = j.painel(self.hoje)["destaques"][0]
        self.assertEqual((item["importancia"], item["resumo"], item["origem"]),
                         ("importante", "Pede orçamento", "ollama"))

    def test_ollama_fora_do_ar_usa_regras(self):
        j = self.jornal(cliente_ollama(falhar=True))
        j.ingerir("Conta B", "Urgente, preciso de ajuda", agora=self.hoje)
        asyncio.run(j.processar_lote(1))
        item = j.painel(self.hoje)["destaques"][0]
        self.assertEqual((item["importancia"], item["origem"]), ("urgente", "regras"))

    def test_resposta_invalida_do_modelo_cai_nas_regras(self):
        j = self.jornal(cliente_ollama({"importancia": "talvez"}))
        j.ingerir("Conta B", "Bom dia", agora=self.hoje)
        asyncio.run(j.processar_lote(1))
        self.assertEqual(j.painel(self.hoje)["ignoradas"], 1)

    def test_nao_envia_para_servidor_externo(self):
        chamadas = []

        def handler(pedido):
            chamadas.append(pedido)
            return httpx.Response(200, json={"response": "{}"})
        cliente = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        j = Jornal(self.pasta, ollama_url="http://exemplo.com:11434", cliente=cliente)
        j.ingerir("A", "Oi", agora=self.hoje)
        asyncio.run(j.processar_lote(1))
        self.assertEqual(chamadas, [])

    def test_bruto_some_no_dia_seguinte_e_fica_so_o_destaque(self):
        j = self.jornal(cliente_ollama(falhar=True))
        j.ingerir("Conta A", "Pagamento vence hoje", agora=self.ontem)
        j.ingerir("Conta A", "Bom dia", agora=self.ontem)
        asyncio.run(j.processar_lote(2))
        self.assertEqual(j.limpar(self.hoje), 2)
        bruto = (self.pasta / "brutas.json").read_text(encoding="utf-8")
        self.assertNotIn("Bom dia", bruto)
        self.assertNotIn("vence hoje", bruto.lower().replace("pagamento vence hoje", ""))
        resumos = json.loads((self.pasta / "resumos.json").read_text(encoding="utf-8"))
        self.assertEqual(resumos["2026-12-06"]["destaques"][0]["resumo"], "Pagamento vence hoje")

    def test_teto_descarta_menos_importante_primeiro(self):
        j = self.jornal(cliente_ollama(falhar=True), limite=2)
        j.ingerir("A", "Pagamento vence hoje", agora=self.hoje)
        j.ingerir("A", "Bom dia", agora=self.hoje)
        j.ingerir("A", "Qual o preço?", agora=self.hoje)
        asyncio.run(j.processar_lote(3))
        j.limpar(self.hoje)
        restantes = [i["texto"] for i in json.loads((self.pasta / "brutas.json").read_text(encoding="utf-8"))]
        self.assertEqual(len(restantes), 2)
        self.assertNotIn("Bom dia", restantes)

    def test_tela_mostra_exemplo_quando_sem_fonte(self):
        p = self.jornal().painel(self.hoje)
        self.assertTrue(p["exemplo"])
        self.assertEqual(p["destaques"][0]["importancia"], "urgente")

    def test_mensagem_vazia_e_recusada(self):
        with self.assertRaises(ValueError):
            self.jornal().ingerir("A", "   ", agora=self.hoje)


if __name__ == "__main__":
    unittest.main()
