"""Ranking de perfis de notícias da Paraíba no Instagram (pedido do Arthur, 01/01/2027).

Lê pela Business Discovery da Meta (só contas Comerciais/Criador): seguidores, posts e a média de
curtidas e comentários dos últimos posts. Engajamento = (curtidas + comentários) por post / seguidores.
"""
import statistics
from pathlib import Path

from pbminuto.nucleo import config

ARQUIVO = Path(__file__).resolve().parents[2] / "state" / "ranking.md"


def perfis(extra: str = "") -> list:
    """Parceiros da lista do sistema + os perfis extras (separados por vírgula ou espaço)."""
    from pbminuto.coleta import parceiro
    lista = [p["usuario"] for p in parceiro.parceiros()]
    lista += [x.strip().lstrip("@").lower() for x in (extra or config.env("RANKING_PERFIS", "")).replace(",", " ").split()]
    return list(dict.fromkeys(x for x in lista if x))


def _ler(usuario: str, n: int = 12) -> dict:
    from pbminuto.publicacao import publish
    url = f"https://{config.GRAPH_HOST}/{config.GRAPH_VERSION}/{config.IG_USER_ID}"
    campos = (f"business_discovery.username({usuario}){{followers_count,media_count,"
              f"media.limit({n}){{like_count,comments_count,media_product_type}}}}")
    d = publish._check(publish._ig().get(url, params={"fields": campos}, timeout=40))["business_discovery"]
    posts = d.get("media", {}).get("data", [])
    inter = [int(p.get("like_count") or 0) + int(p.get("comments_count") or 0) for p in posts]
    seg = int(d.get("followers_count") or 0)
    med = statistics.mean(inter) if inter else 0.0
    return {"usuario": usuario, "seguidores": seg, "posts": int(d.get("media_count") or 0),
            "interacoes": med, "engajamento": (med / seg * 100) if seg else 0.0, "amostra": len(inter)}


def montar(extra: str = "") -> str:
    from pbminuto.publicacao import publish
    publish._need_creds()
    linhas, falhas = [], []
    for u in perfis(extra):
        try:
            linhas.append(_ler(u))
        except Exception as e:
            falhas.append(f"- @{u}: {publish._sem_segredos(str(e)[:120])}")
    linhas.sort(key=lambda x: x["seguidores"], reverse=True)
    f = lambda x: f"{x:,.0f}".replace(",", ".")   # noqa: E731
    out = ["# Ranking de portais da Paraíba no Instagram", "",
           "Fonte: API oficial da Meta (Business Discovery), últimos 12 posts de cada perfil. "
           "Engajamento = curtidas + comentários por post, dividido pelos seguidores.", "",
           "| # | perfil | seguidores | posts | interações/post | engajamento |", "|---|---|---:|---:|---:|---:|"]
    for i, x in enumerate(linhas, 1):
        out.append(f"| {i} | @{x['usuario']} | {f(x['seguidores'])} | {f(x['posts'])} | "
                   f"{f(x['interacoes'])} | {x['engajamento']:.2f}% |")
    if falhas:
        out += ["", "Não deu para ler (perfil pessoal, privado ou nome errado):", *falhas]
    return "\n".join(out)


def rodar(extra: str = "") -> str:
    texto = montar(extra)
    ARQUIVO.parent.mkdir(exist_ok=True)
    ARQUIVO.write_text(texto + "\n", encoding="utf-8")
    return texto
