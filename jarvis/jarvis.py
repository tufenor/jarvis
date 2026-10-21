"""JARVIS - assistente de voz que opera o computador.

Ciclo: espera "Hey Jarvis" -> ouve o pedido -> decide -> age -> responde falando.
Tudo local: a voz nao sai do computador e o modelo roda no Ollama.

Uso:  .venv\\Scripts\\python.exe jarvis\\jarvis.py
      .venv\\Scripts\\python.exe jarvis\\jarvis.py --texto   (sem microfone)
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import cerebro
import ferramentas

CONFIG = os.path.join(BASE, "config.json")
PADRAO = {"modelo": "", "microfone": None, "confirmar_acoes_perigosas": True}


def carregar_config():
    cfg = dict(PADRAO)
    if os.path.exists(CONFIG):
        try:
            with open(CONFIG, encoding="utf-8") as f:
                cfg.update({k: v for k, v in json.load(f).items()
                            if not k.startswith("_")})
        except Exception:
            pass
    return cfg


def salvar_config(cfg):
    with open(CONFIG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def escolher_modelo(cfg):
    disponiveis = cerebro.modelos_disponiveis()
    if not disponiveis:
        print("\nO Ollama nao respondeu em 127.0.0.1:11434.")
        print("Abra o Ollama (ou instale em ollama.com) e baixe um modelo:")
        print("    ollama pull qwen2.5:7b")
        return None
    if cfg.get("modelo") in disponiveis:
        return cfg["modelo"]
    # Prefere modelos que seguem instrucao e JSON com mais disciplina.
    for preferido in ("qwen2.5", "llama3.1", "llama3.2", "mistral"):
        for m in disponiveis:
            if m.startswith(preferido):
                cfg["modelo"] = m
                salvar_config(cfg)
                return m
    cfg["modelo"] = disponiveis[0]
    salvar_config(cfg)
    return disponiveis[0]


def atender(pedido, modelo, historico, falar, cfg):
    print("  voce: %s" % pedido)
    acao, argumentos, fala = cerebro.pensar(pedido, modelo, historico)

    if acao and ferramentas.POR_NOME[acao]["perigosa"] and \
            cfg.get("confirmar_acoes_perigosas", True):
        # Acao que mexe no estado da maquina nao acontece sem o usuario ouvir antes.
        falar("Voce confirma? " + fala)
        print("  JARVIS: (aguardando confirmacao) %s" % fala)
        return fala, acao, argumentos

    if acao:
        ok, resultado = ferramentas.executar(acao, argumentos)
        print("  acao: %s %s -> %s" % (acao, argumentos, resultado))
        if not ok:
            fala = resultado
        elif resultado and acao in ("ler_sensores", "que_horas_sao"):
            fala = resultado  # a propria ferramenta ja responde melhor
    print("  JARVIS: %s" % fala)
    falar(fala)
    return fala, None, None


def modo_texto(modelo, cfg):
    print("\nModo texto (sem microfone). Escreva e aperte Enter. 'sair' encerra.\n")
    historico, pendente = [], None
    while True:
        try:
            pedido = input("voce> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not pedido:
            continue
        if pedido.lower() in ("sair", "exit", "quit"):
            break
        if pendente and pedido.lower() in ("sim", "confirmo", "pode", "isso"):
            ok, resultado = ferramentas.executar(pendente[0], pendente[1])
            print("JARVIS> %s" % resultado)
            pendente = None
            continue
        fala, acao, args = atender(pedido, modelo, historico,
                                   lambda t: None, cfg)
        pendente = (acao, args) if acao else None
        historico.append((pedido, fala))


def modo_voz(modelo, cfg):
    import voz
    print("\nCarregando ouvidos... (a primeira vez baixa os modelos, demora)")
    ouvido = voz.Ouvido(cfg.get("microfone"))
    print("Pronto. Diga 'Hey Jarvis'. Ctrl+C encerra.\n")
    voz.falar("Jarvis online.")

    historico, pendente = [], None
    while True:
        ouvido.esperar_palavra_magica()
        print("[ouvi a palavra magica]")
        audio = ouvido.gravar_fala()
        pedido = ouvido.entender(audio)
        if not pedido:
            print("  (nao peguei nada)")
            continue

        if pendente and any(p in pedido.lower()
                            for p in ("sim", "confirmo", "pode", "isso mesmo")):
            ok, resultado = ferramentas.executar(pendente[0], pendente[1])
            print("  JARVIS: %s" % resultado)
            voz.falar(resultado)
            pendente = None
            continue

        fala, acao, args = atender(pedido, modelo, historico, voz.falar, cfg)
        pendente = (acao, args) if acao else None
        historico.append((pedido, fala))


def main():
    cfg = carregar_config()
    print("=" * 54)
    print("   J.A.R.V.I.S.")
    print("=" * 54)

    if "--microfones" in sys.argv:
        import voz
        voz.listar_microfones()
        return

    modelo = escolher_modelo(cfg)
    if not modelo:
        return
    print("Cerebro: %s (local, via Ollama)" % modelo)
    print("Sei fazer: %s" % ", ".join(f["nome"] for f in ferramentas.CATALOGO))

    if "--texto" in sys.argv:
        modo_texto(modelo, cfg)
    else:
        modo_voz(modelo, cfg)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAte mais.")
