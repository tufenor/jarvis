"""Instalar programas pelo winget, o gerenciador oficial do Windows.

Decisão do usuário em 21/10/2026: **só winget, nunca .exe solto da internet**.
O catálogo do winget é curado pela Microsoft e os pacotes são verificados — um
erro de transcrição aqui instala o programa errado, não um vírus.

Os freios:
1. Fonte travada em `--source winget`. Nada de msstore nem fonte de terceiro.
2. Instala por ID EXATO (`--id ... --exact`). "instala o chrome" não pode casar
   com um pacote de nome parecido.
3. Antes de instalar, o JARVIS consulta o pacote e FALA nome, fornecedor e
   versão. Só roda depois do "sim".
4. Desinstalar por voz ficou de fora: o ganho é pequeno e o estrago, grande.
"""
import asyncio
import re

from jarvis.ferramentas import ErroFerramenta, Ferramenta

TEMPO_BUSCA_S = 60
TEMPO_INSTALACAO_S = 600
MAX_RESULTADOS = 6
# IDs do winget são do tipo Fornecedor.Produto; nada fora disso chega à linha de comando.
ID_VALIDO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]{1,100}$")


async def _winget(argumentos, tempo_s):
    try:
        processo = await asyncio.create_subprocess_exec(
            "winget", *argumentos,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        )
    except FileNotFoundError:
        raise ErroFerramenta("o winget não está instalado neste Windows")
    try:
        saida, _ = await asyncio.wait_for(processo.communicate(), tempo_s)
    except asyncio.TimeoutError:
        processo.kill()
        raise ErroFerramenta(f"o winget passou de {tempo_s // 60} minutos e eu parei")
    return processo.returncode, (saida or b"").decode("utf-8", "replace")


def posicoes_das_colunas(cabecalho):
    """Onde cada coluna começa, pela posição no cabeçalho.

    Não dá para separar por espaços: quando o nome preenche a coluna inteira
    sobra UM espaço só ("VLC media player VideoLAN.VLC"). A tabela do winget é
    de largura fixa, então a posição do cabeçalho é a única referência certa.
    """
    posicoes = []
    for i, c in enumerate(cabecalho):
        if c != " " and (i == 0 or cabecalho[i - 1] == " "):
            posicoes.append(i)
    return posicoes


def ler_tabela(texto):
    """Lê a tabela do winget sem depender do idioma dos cabeçalhos.

    Em português os títulos são Nome/ID/Versão, em inglês Name/Id/Version —
    por isso vale a posição da coluna, não o nome dela.
    """
    linhas = [l.rstrip() for l in texto.splitlines()]
    corte = next((i for i, l in enumerate(linhas)
                  if set(l.strip()) == {"-"} and len(l.strip()) > 5), None)
    if corte is None or corte == 0:
        return []
    posicoes = posicoes_das_colunas(linhas[corte - 1])
    if len(posicoes) < 2:
        return []
    limites = list(zip(posicoes, posicoes[1:] + [None]))
    itens = []
    for linha in linhas[corte + 1:]:
        if not linha.strip():
            continue
        colunas = [linha[a:b].strip() for a, b in limites]
        if len(colunas) < 2 or not colunas[0] or not colunas[1]:
            continue
        itens.append({"nome": colunas[0], "id": colunas[1],
                      "versao": colunas[2] if len(colunas) > 2 and colunas[2] else "?"})
    return itens


async def achar_pacote(id_pacote):
    """Confirma que o ID existe no catálogo e devolve nome e versão."""
    if not ID_VALIDO.match(id_pacote or ""):
        raise ErroFerramenta("esse identificador de pacote não parece válido")
    codigo, saida = await _winget(
        ["search", "--id", id_pacote, "--exact", "--source", "winget",
         "--accept-source-agreements"], TEMPO_BUSCA_S)
    itens = [i for i in ler_tabela(saida) if i["id"].lower() == id_pacote.lower()]
    if not itens:
        raise ErroFerramenta(f"não achei o pacote {id_pacote} no catálogo do winget")
    return itens[0]


def criar(contexto):
    async def procurar_programa(nome):
        codigo, saida = await _winget(
            ["search", nome, "--source", "winget", "--accept-source-agreements"], TEMPO_BUSCA_S)
        itens = ler_tabela(saida)
        if not itens:
            return f"Não achei nenhum programa chamado '{nome}' no catálogo do winget."
        partes = [f"{i['nome']} (identificador {i['id']}, versão {i['versao']})"
                  for i in itens[:MAX_RESULTADOS]]
        extra = f" e mais {len(itens) - MAX_RESULTADOS}" if len(itens) > MAX_RESULTADOS else ""
        return f"Achei {len(itens)}: " + "; ".join(partes) + extra + "."

    async def instalar_programa(id_pacote):
        pacote = await achar_pacote(id_pacote)
        codigo, saida = await _winget(
            ["install", "--id", pacote["id"], "--exact", "--source", "winget",
             "--accept-package-agreements", "--accept-source-agreements",
             "--disable-interactivity"], TEMPO_INSTALACAO_S)
        if codigo != 0:
            ultima = next((l.strip() for l in reversed(saida.splitlines()) if l.strip()), "")
            raise ErroFerramenta(f"a instalação falhou (código {codigo}): {ultima[:200]}")
        return f"{pacote['nome']} instalado, versão {pacote['versao']}."

    async def listar_atualizacoes():
        codigo, saida = await _winget(
            ["upgrade", "--source", "winget", "--accept-source-agreements"], TEMPO_BUSCA_S)
        itens = ler_tabela(saida)
        if not itens:
            return "Todos os programas estão atualizados."
        nomes = "; ".join(f"{i['nome']} ({i['id']})" for i in itens[:MAX_RESULTADOS])
        extra = f" e mais {len(itens) - MAX_RESULTADOS}" if len(itens) > MAX_RESULTADOS else ""
        return f"{len(itens)} com atualização: {nomes}{extra}."

    async def atualizar_programa(id_pacote):
        if not ID_VALIDO.match(id_pacote or ""):
            raise ErroFerramenta("esse identificador de pacote não parece válido")
        codigo, saida = await _winget(
            ["upgrade", "--id", id_pacote, "--exact", "--source", "winget",
             "--accept-package-agreements", "--accept-source-agreements",
             "--disable-interactivity"], TEMPO_INSTALACAO_S)
        if codigo != 0:
            ultima = next((l.strip() for l in reversed(saida.splitlines()) if l.strip()), "")
            raise ErroFerramenta(f"a atualização falhou (código {codigo}): {ultima[:200]}")
        return f"{id_pacote} atualizado."

    async def perguntar_instalacao(argumentos):
        """Consulta o catálogo para o usuário ouvir o que vai ser instalado."""
        try:
            p = await achar_pacote(argumentos.get("id_pacote", ""))
        except ErroFerramenta as exc:
            # Sem o pacote no catálogo a instalação vai falhar de qualquer jeito;
            # a pergunta tem que deixar isso claro antes de alguém dizer "sim".
            return f"{exc}. A instalação vai falhar. Quer tentar assim mesmo?"
        return f"Vou instalar {p['nome']}, versão {p['versao']}, do catálogo oficial. Confirma?"

    return [
        Ferramenta("procurar_programa",
                   "Procura um programa no catálogo oficial do winget. Use ANTES de instalar, "
                   "para descobrir o identificador exato do pacote.",
                   procurar_programa, {"nome": {"type": "string"}}, ["nome"],
                   resposta_pronta=True),
        Ferramenta("instalar_programa",
                   "Instala um programa pelo identificador exato do winget "
                   "(ex.: VideoLAN.VLC). Procure antes se não souber o identificador.",
                   instalar_programa,
                   {"id_pacote": {"type": "string",
                                  "description": "Identificador exato, ex.: VideoLAN.VLC"}},
                   ["id_pacote"],
                   perigosa=True, pergunta_confirmacao=perguntar_instalacao,
                   resposta_pronta=True),
        Ferramenta("listar_atualizacoes",
                   "Diz quais programas do PC têm atualização disponível.",
                   listar_atualizacoes, resposta_pronta=True),
        Ferramenta("atualizar_programa", "Atualiza um programa já instalado.",
                   atualizar_programa,
                   {"id_pacote": {"type": "string"}}, ["id_pacote"],
                   perigosa=True,
                   pergunta_confirmacao=lambda a: f"Confirma atualizar {a.get('id_pacote')}?",
                   resposta_pronta=True),
    ]
