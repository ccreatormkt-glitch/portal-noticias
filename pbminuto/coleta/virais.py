"""Virais do dia (pedido do Arthur, 01/01/2027): por dia, os 4 Reels mais vistos dos perfis de VIRAIS_PERFIS.

VIRAIS_PERFIS = perfis do Instagram com AUTORIZAÇÃO POR ESCRITA do dono (o Arthur declarou ter; mantenha os
comprovantes). Só esses perfis entram: nada de criador fora da lista. Cada viral sai pelo fluxo dos parceiros
(marca removida, layout da capa, escrita humanizada, 4K; collab nunca). TikTok: sem leitura oficial de perfis
de terceiros, não coletado aqui.
"""
import time
from pathlib import Path

from pbminuto.nucleo import config

POR_DIA = int(config.env("VIRAIS_POR_DIA", "4"))


ARQUIVO = Path(__file__).resolve().parents[2] / "state" / "virais_perfis.txt"


def perfis() -> list:
    """Perfis autorizados por escrito: variável VIRAIS_PERFIS + state/virais_perfis.txt (um por linha, # comenta)."""
    bruto = config.env("VIRAIS_PERFIS", "")
    if ARQUIVO.exists():
        bruto += " " + " ".join(l.split("#")[0] for l in ARQUIVO.read_text(encoding="utf-8").splitlines())
    return list(dict.fromkeys(x.strip().lstrip("@").lower() for x in bruto.replace(",", " ").replace(";", " ").split() if x.strip()))


def opcoes() -> list:
    """Entradas tipo parceiro (marca removida, vídeo, marcadas 'viral': fora da rodada normal)."""
    return [{"usuario": u, "desde": "2026-11-20T03:00:00+0000", "grade": False, "imagem": False, "pausado": False,
             "faixa": False, "marca": True, "carrossel": False, "barra": None, "topo": 0.0, "viral": True}
            for u in perfis()]


def escolher(est: dict, quantos: int) -> list:
    """Os `quantos` Reels mais vistos (ainda não usados) dos perfis autorizados, do mais para o menos visto."""
    from pbminuto.coleta import parceiro
    cand = []
    for p in opcoes():
        try:
            posts = parceiro.buscar(usuario=p["usuario"])
        except Exception as e:
            print(f"[virais] não deu para ler @{p['usuario']}: {str(e)[:200]}")
            continue
        for m in posts:
            if m.get("media_type") != "VIDEO":
                continue
            if parceiro.motivo_para_pular(m, est["vistos"], usuario=p["usuario"], desde=p["desde"]):
                continue
            cand.append((parceiro.metrica(m), m["id"], p["usuario"], m.get("permalink")))
    cand.sort(reverse=True)
    return cand[:quantos]


def rodar(modo: str = None) -> int:
    """Uma rodada: se a cota do dia (VIRAIS_POR_DIA) ainda não fechou, publica o viral mais visto que falta."""
    from pbminuto.coleta import parceiro
    if not perfis():
        print("[virais] VIRAIS_PERFIS vazio: informe os perfis autorizados (variável do repositório)")
        return 0
    est = parceiro._estado()
    hoje = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 3 * 3600))   # dia de Fortaleza
    feitos = est.setdefault("virais_dia", {})
    feitos = {hoje: feitos.get(hoje, 0)}
    est["virais_dia"] = feitos
    if feitos[hoje] >= POR_DIA:
        print(f"[virais] cota de hoje fechada ({POR_DIA})")
        return 0
    top = escolher(est, 1)
    if not top:
        print("[virais] nenhum Reels novo e elegível agora")
        return 0
    alcance, mid, usuario, link = top[0]
    print(f"[virais] escolhido: @{usuario} {link} ({alcance} de alcance)")
    est["refazer"][mid] = time.time()
    n = parceiro._processar_refazer_virais(est, modo or parceiro.MODO, opcoes())
    feitos[hoje] += n
    parceiro._guardar_estado(est)
    return n
