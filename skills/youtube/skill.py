"""YouTube pelo yt-dlp: procura o vídeo e abre direto, sem passar pela busca.

Gratuito e sem login. O yt-dlp só é usado para DESCOBRIR o endereço; quem toca
é o navegador, como se o usuário tivesse clicado. Nada é baixado.
"""
import asyncio

from jarvis.ferramentas import ErroFerramenta, Ferramenta

OPCOES = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "skip_download": True,
    "extract_flat": "in_playlist",
    "default_search": "ytsearch",
    "socket_timeout": 10,
}


def _procurar(termo, quantos=1):
    import yt_dlp
    with yt_dlp.YoutubeDL({**OPCOES, "playlist_items": f"1-{quantos}"}) as ydl:
        dados = ydl.extract_info(f"ytsearch{quantos}:{termo}", download=False)
    return dados.get("entries") or []


def _duracao(segundos):
    if not segundos:
        return ""
    minutos, s = divmod(int(segundos), 60)
    horas, minutos = divmod(minutos, 60)
    return f"{horas}h{minutos:02d}" if horas else f"{minutos}:{s:02d}"


def criar(contexto):
    abrir = contexto["abrir"]

    async def tocar_no_youtube(busca):
        try:
            achados = await asyncio.to_thread(_procurar, busca, 1)
        except Exception as exc:
            raise ErroFerramenta(f"a busca no YouTube falhou: {type(exc).__name__}")
        if not achados:
            raise ErroFerramenta(f"não achei nada no YouTube para '{busca}'")
        video = achados[0]
        url = video.get("url") or f"https://www.youtube.com/watch?v={video['id']}"
        await asyncio.to_thread(abrir, url)
        tempo = _duracao(video.get("duration"))
        return f"Tocando {video.get('title', busca)}" + (f", {tempo}." if tempo else ".")

    async def procurar_no_youtube(busca):
        try:
            achados = await asyncio.to_thread(_procurar, busca, 5)
        except Exception as exc:
            raise ErroFerramenta(f"a busca no YouTube falhou: {type(exc).__name__}")
        if not achados:
            return f"Não achei nada para '{busca}'."
        linhas = []
        for i, v in enumerate(achados, 1):
            tempo = _duracao(v.get("duration"))
            linhas.append(f"{i}. {v.get('title', 'sem título')}" + (f" ({tempo})" if tempo else ""))
        return "Achei: " + "; ".join(linhas) + "."

    return [
        Ferramenta("tocar_no_youtube",
                   "Procura no YouTube e abre o primeiro resultado no navegador. "
                   "Use para 'toca tal música' ou 'põe tal vídeo'.",
                   tocar_no_youtube,
                   {"busca": {"type": "string", "description": "Música, artista ou assunto."}},
                   ["busca"], resposta_pronta=True),
        Ferramenta("procurar_no_youtube",
                   "Lista os 5 primeiros resultados do YouTube, sem abrir nada.",
                   procurar_no_youtube, {"busca": {"type": "string"}}, ["busca"],
                   resposta_pronta=True),
    ]
