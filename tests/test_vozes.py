import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from jarvis.agente import Agente, extrair_nome
from jarvis.locutores import Locutores
from jarvis.ouvinte import DetectorEco
from test_agente import CerebroFalso, PlacaFalsa, Passo, montar, rodar


class ExtratorFalso:
    """Faz da 'voz' o primeiro valor do áudio: dois falantes = dois vetores."""
    def create_stream(self):
        class S:
            def accept_waveform(self, sr, a): self.a = a
            def input_finished(self): pass
        return S()

    def compute(self, s):
        base = np.zeros(8, dtype=np.float32)
        base[int(round(float(s.a[0]) * 10)) % 8] = 1.0
        return base


def voz(id_falante):
    return np.full(16000, id_falante / 10, dtype=np.float32)


class DetectorEcoTests(unittest.TestCase):
    def rodar(self, det, mic_rms, ref_rms, blocos):
        for i in range(blocos):
            det.registrar_referencia(ref_rms, t=i * 0.032)
            if det.processar(mic_rms, True):
                return i
        return None

    def test_eco_proporcional_ao_que_toca_nao_interrompe(self):
        det = DetectorEco(ganho=0.13)
        self.assertIsNone(self.rodar(det, mic_rms=0.013, ref_rms=0.1, blocos=200))

    def test_voz_muito_acima_do_eco_interrompe_rapido(self):
        det = DetectorEco(ganho=0.13)
        self.assertLessEqual(self.rodar(det, mic_rms=0.05, ref_rms=0.1, blocos=50), 8)

    def test_ruido_curto_nao_interrompe(self):
        det = DetectorEco(ganho=0.13)
        for i in range(3):
            det.registrar_referencia(0.1, t=i * 0.032)
            self.assertFalse(det.processar(0.08, True))
        for i in range(3, 40):
            det.registrar_referencia(0.1, t=i * 0.032)
            self.assertFalse(det.processar(0.013, True))

    def test_aprende_o_ganho_do_quarto(self):
        det = DetectorEco(ganho=0.15)
        self.rodar(det, mic_rms=0.04, ref_rms=0.2, blocos=60)  # eco real = 0,2 da referência
        self.assertAlmostEqual(det.ganho, 0.2, delta=0.02)

    def test_sem_nada_tocando_so_fala_acima_do_piso_conta(self):
        det = DetectorEco()
        self.assertFalse(any(det.processar(0.002, True) for _ in range(50)))


class LocutoresTests(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.arq = Path(self.pasta.name) / "vozes.json"
        self.loc = Locutores(arquivo=self.arq, extrator=ExtratorFalso())

    def tearDown(self):
        self.pasta.cleanup()

    def test_cadastra_e_reconhece_cada_pessoa(self):
        self.loc.cadastrar("Gabriel", [voz(1), voz(1)])
        self.loc.cadastrar("Maria", [voz(2), voz(2)])
        self.assertEqual(self.loc.identificar(voz(1))[0], "Gabriel")
        self.assertEqual(self.loc.identificar(voz(2))[0], "Maria")

    def test_voz_desconhecida_nao_vira_ninguem(self):
        self.loc.cadastrar("Gabriel", [voz(1)])
        self.assertIsNone(self.loc.identificar(voz(5))[0])

    def test_persiste_so_impressoes_e_esquece_sob_pedido(self):
        self.loc.cadastrar("Gabriel", [voz(1)])
        dados = json.loads(self.arq.read_text(encoding="utf-8"))
        self.assertEqual(list(dados), ["Gabriel"])
        self.assertEqual(len(dados["Gabriel"]), 8, "só o vetor da voz, nenhum áudio")
        self.assertEqual(Locutores(arquivo=self.arq, extrator=ExtratorFalso()).nomes(), ["Gabriel"])
        self.assertTrue(self.loc.esquecer("Gabriel"))
        self.assertEqual(Locutores(arquivo=self.arq, extrator=ExtratorFalso()).nomes(), [])


class NomeTests(unittest.TestCase):
    def test_extrai_o_nome_da_frase(self):
        for frase, nome in [("Meu nome é Gabriel", "Gabriel"), ("eu sou a Maria Clara.", "Maria Clara"),
                            ("Me chamo João", "João"), ("Pedro", "Pedro")]:
            self.assertEqual(extrair_nome(frase), nome)


class ConversaTests(unittest.TestCase):
    def preparar(self, passos, conversa_s=30):
        agente, cerebro, painel, *_ = montar(passos)
        agente.conversa_s = conversa_s
        return agente, cerebro, painel

    def ouvir(self, agente, *eventos):
        async def tudo():
            for e in eventos:
                texto, falante = e if isinstance(e, tuple) else (e, None)
                await agente.ao_ouvir(texto, None, falante)
                if agente.tarefa:
                    await agente.tarefa
        asyncio.run(tudo())

    def test_depois_do_primeiro_jarvis_o_mic_segue_valendo(self):
        agente, cerebro, painel = self.preparar([Passo(texto="Uma."), Passo(texto="Duas.")])
        self.ouvir(agente, "Jarvis, primeira pergunta", "e a segunda pergunta?")
        self.assertEqual([h for h in cerebro.historico if h[0] == "user"],
                         [("user", "primeira pergunta"), ("user", "e a segunda pergunta?")])

    def test_conversa_fecha_depois_do_silencio(self):
        agente, cerebro, _ = self.preparar([Passo(texto="Uma.")], conversa_s=0.01)
        self.ouvir(agente, "Jarvis, primeira pergunta")
        import time; time.sleep(0.05)
        self.ouvir(agente, "isso aqui já não é comigo")
        self.assertEqual(len([h for h in cerebro.historico if h[0] == "user"]), 1)

    def test_obrigado_encerra_a_conversa(self):
        agente, cerebro, _ = self.preparar([Passo(texto="Uma.")])
        self.ouvir(agente, "Jarvis, primeira pergunta", "obrigado", "conversa de sala")
        self.assertEqual(len([h for h in cerebro.historico if h[0] == "user"]), 1)

    def test_outra_pessoa_conhecida_nao_continua_a_conversa_de_quem_chamou(self):
        agente, cerebro, _ = self.preparar([Passo(texto="Oi, Gabriel.")])
        self.ouvir(agente, ("Jarvis, oi", "Gabriel"), ("e aí, tudo bem?", "Maria"))
        self.assertEqual(len([h for h in cerebro.historico if h[0] == "user"]), 1)

    def test_o_modelo_recebe_o_nome_de_quem_falou(self):
        agente, cerebro, _ = self.preparar([Passo(texto="Oi.")])
        self.ouvir(agente, ("Jarvis, oi", "Gabriel"))
        self.assertEqual(cerebro.historico[0], ("user", "[Gabriel] oi"))

    def test_interrupcao_para_a_fala_e_mantem_a_conversa(self):
        agente, _, painel = self.preparar([])
        parou = []
        agente.voz = type("V", (), {"parar": lambda s: parou.append(1)})()
        agente._interrompido()
        self.assertEqual(parou, [1])
        self.assertTrue(agente.conversa_ativa())


class CadastroPorVozTests(unittest.TestCase):
    def test_fluxo_de_cadastro_completo(self):
        pasta = tempfile.TemporaryDirectory()
        agente, cerebro, painel, *_ = montar([])
        agente.locutores = Locutores(arquivo=Path(pasta.name) / "v.json", extrator=ExtratorFalso())
        agente.ouvinte = object()
        respostas = []
        agente._responder = lambda t, **k: _guardar(respostas, t)

        async def ouvir(texto, audio):
            await agente.ao_ouvir(texto, audio, None)
            if agente.tarefa:
                await agente.tarefa

        async def tudo():
            await ouvir("Jarvis, aprende a minha voz", None)
            await ouvir("Meu nome é Gabriel", voz(1))
            for _ in range(3):
                await ouvir("uma frase qualquer para treinar", voz(1))
        asyncio.run(tudo())
        self.assertIn("Qual é o seu nome?", respostas[0])
        self.assertEqual(agente.locutores.nomes(), ["Gabriel"])
        self.assertIn("reconheço a sua voz", respostas[-1])
        self.assertEqual(painel.vozes, ["Gabriel"])
        pasta.cleanup()


async def _guardar(lista, texto):
    lista.append(texto)


if __name__ == "__main__":
    unittest.main()


from jarvis.fala import bip
from jarvis.narrador import Narrador, cortar_frases


class CortarFrasesTests(unittest.TestCase):
    def test_entrega_frase_completa_e_guarda_o_resto(self):
        prontas, resto = cortar_frases("Bom dia, senhor. Os sistemas estão no ar. Ainda fal")
        self.assertEqual(prontas, ["Bom dia, senhor.", "Os sistemas estão no ar."])
        self.assertEqual(resto, "Ainda fal")

    def test_nao_corta_numero_com_ponto(self):
        prontas, resto = cortar_frases("A média foi de 28.5 graus hoje")
        self.assertEqual(prontas, [])
        self.assertEqual(resto, "A média foi de 28.5 graus hoje")

    def test_frase_curta_sai_junto_com_a_proxima_para_nao_soar_picada(self):
        prontas, _ = cortar_frases("Ok. Abri o navegador para o senhor. Mais texto vindo")
        self.assertEqual(prontas, ["Ok. Abri o navegador para o senhor."])

    def test_ultima_frase_espera_porque_pode_vir_mais_texto(self):
        prontas, resto = cortar_frases("Uma frase completa aqui. ")
        self.assertEqual(prontas, [])
        self.assertEqual(resto.strip(), "Uma frase completa aqui.")

    def test_forcar_entrega_o_que_sobrou_sem_pontuacao(self):
        prontas, resto = cortar_frases("Isso ainda não terminou", forcar=True)
        self.assertEqual((prontas, resto), (["Isso ainda não terminou"], ""))


class VozFalsa:
    sr = 22050

    def sintetizar(self, texto):
        return texto


class NarradorTests(unittest.TestCase):
    def montar(self):
        tocados = []

        async def tocar(audio):
            tocados.append(audio)
        return Narrador(VozFalsa(), tocar), tocados

    def test_fala_a_primeira_frase_antes_de_o_texto_terminar(self):
        narrador, tocados = self.montar()

        async def tudo():
            narrador.comecar()
            narrador.engolir("Primeira frase pronta. Segunda ain")
            await asyncio.sleep(0.05)
            parcial = list(tocados)
            narrador.engolir("da chegando aqui.")
            falado = await narrador.terminar()
            return parcial, falado
        parcial, falado = asyncio.run(tudo())
        self.assertEqual(parcial, ["Primeira frase pronta."])
        self.assertEqual(tocados, ["Primeira frase pronta.", "Segunda ainda chegando aqui."])
        self.assertEqual(falado, "Primeira frase pronta. Segunda ainda chegando aqui.")

    def test_interromper_descarta_o_que_faltava_falar(self):
        narrador, tocados = self.montar()

        async def tudo():
            narrador.comecar()
            narrador.engolir("Uma frase inteira aqui. Outra frase inteira aqui.")
            await asyncio.sleep(0.05)
            narrador.cancelar()
            await narrador.terminar()
        asyncio.run(tudo())
        self.assertLess(len(tocados), 2, "o resto da fala tinha que ser jogado fora")


class BipTests(unittest.TestCase):
    def test_bip_e_curto_demais_para_virar_interrupcao(self):
        som = bip(22050)
        self.assertLess(len(som) / 22050, 0.1, "o bip não pode parecer fala")
        self.assertLessEqual(float(np.abs(som).max()), 1.0)
