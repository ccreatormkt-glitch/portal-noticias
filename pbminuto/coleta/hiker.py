"""Reserva de coleta dos parceiros pela HikerAPI (https://hikerapi.com).

Só entra quando a Business Discovery da Meta falha ou volta vazia E existe a variável HIKERAPI_KEY.
Sem a chave, nada muda. Devolve os posts no mesmo formato da Graph API (id, media_type, media_url,
caption, permalink, timestamp, username), então o resto do parceiro.py não sabe a diferença.

ATENÇÃO: os endpoints e nomes de campos abaixo seguem a documentação pública da HikerAPI como eu a
conheço e ainda NÃO foram testados com uma chave real; o parser é tolerante, mas confirme com
`python main.py parceiro-teste` antes de depender dele.
"""
import calendar
import os
import time

import requests

HOST = os.environ.get("HIKERAPI_HOST", "https://api.hikerapi.com").rstrip("/")
TIPOS = {1: "IMAGE", 2: "VIDEO", 8: "CAROUSEL_ALBUM"}


def chave() -> str:
    return os.environ.get("HIKERAPI_KEY", "").strip()


def ativo() -> bool:
    return bool(chave())


def _get(caminho: str, **params):
    r = requests.get(f"{HOST}{caminho}", params=params, headers={"x-access-key": chave(), "accept": "application/json"},
                     timeout=40)
    r.raise_for_status()
    return r.json()


def _iso(valor) -> str:
    """taken_at pode vir em segundos ou em texto ISO; a Graph API usa '2026-12-21T20:14:00+0000'."""
    if isinstance(valor, (int, float)):
        return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(valor))
    texto = str(valor or "")
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(calendar.timegm(time.strptime(texto[:19], "%Y-%m-%dT%H:%M:%S"))))
    except ValueError:
        return ""


def normalizar(m: dict) -> dict:
    """Um post da HikerAPI -> formato da Graph API. Collab (coautor) aparece como outro dono."""
    tipo = TIPOS.get(m.get("media_type"), "")
    codigo = m.get("code") or ""
    dono = ((m.get("user") or {}).get("username") or "").lower()
    coautores = [(c or {}).get("username", "").lower() for c in (m.get("coauthor_producers") or [])]
    if coautores:
        dono = f"{dono}+collab:{','.join(coautores)}"   # nunca bate com o parceiro: motivo_para_pular marca como collab
    saida = {
        "id": str(m.get("pk") or m.get("id") or ""),
        "media_type": tipo,
        "media_product_type": "REELS" if m.get("product_type") == "clips" else "FEED",
        "media_url": m.get("video_url") if tipo == "VIDEO" else (m.get("thumbnail_url") or ""),
        "caption": m.get("caption_text") or "",
        "permalink": f"https://www.instagram.com/{'reel' if tipo == 'VIDEO' else 'p'}/{codigo}/" if codigo else "",
        "timestamp": _iso(m.get("taken_at")),
        "username": dono,
        "views": m.get("play_count") or m.get("view_count") or 0,
        "like_count": m.get("like_count") or 0,
    }
    if tipo == "CAROUSEL_ALBUM":
        saida["children"] = {"data": [{"media_type": TIPOS.get(r.get("media_type"), ""),
                                       "media_url": r.get("video_url") or r.get("thumbnail_url") or ""}
                                      for r in (m.get("resources") or [])]}
    return saida


def buscar(usuario: str, limite: int = 25) -> list:
    """Posts recentes do perfil público. Levanta erro se a chave ou a rede falharem."""
    perfil = _get("/v1/user/by/username", username=usuario)
    uid = perfil.get("pk") or perfil.get("id")
    if not uid:
        raise RuntimeError(f"HikerAPI não achou o perfil @{usuario}")
    dados = _get("/v1/user/medias/chunk", user_id=uid)
    itens = dados[0] if isinstance(dados, list) and dados and isinstance(dados[0], list) else dados
    if isinstance(itens, dict):
        itens = itens.get("items") or itens.get("response") or []
    return [normalizar(m) for m in itens[:limite] if isinstance(m, dict)]
