"""Reserva HikerAPI: formato Graph, collab e escolha entre Meta e HikerAPI (sem rede)."""
import time

import pytest

from pbminuto.coleta import hiker, parceiro

BRUTO = {"pk": 99, "code": "AbC", "media_type": 2, "product_type": "clips", "video_url": "https://x/v.mp4",
         "caption_text": "Obra na avenida", "taken_at": int(time.time()) - 600, "user": {"username": "JornalDaPB"}}


def test_normaliza_reel():
    m = hiker.normalizar(BRUTO)
    assert (m["id"], m["media_type"], m["media_product_type"], m["username"]) == ("99", "VIDEO", "REELS", "jornaldapb")
    assert m["permalink"].endswith("/reel/AbC/") and m["timestamp"].endswith("+0000")


def test_coautor_vira_collab():
    m = hiker.normalizar(dict(BRUTO, coauthor_producers=[{"username": "outra"}]))
    assert parceiro.motivo_para_pular(m, {}, usuario="jornaldapb", desde="").startswith("collab")


def test_sem_chave_nao_usa_hiker(monkeypatch):
    monkeypatch.delenv("HIKERAPI_KEY", raising=False)
    monkeypatch.setattr(parceiro, "_buscar_meta", lambda l, u=None: (_ for _ in ()).throw(RuntimeError("x")))
    with pytest.raises(RuntimeError):
        parceiro.buscar(5, "jornaldapb")


def test_meta_falha_cai_na_hiker(monkeypatch):
    monkeypatch.setenv("HIKERAPI_KEY", "k")
    monkeypatch.setattr(parceiro, "_buscar_meta", lambda l, u=None: (_ for _ in ()).throw(RuntimeError("x")))
    monkeypatch.setattr(hiker, "buscar", lambda u, l: [{"id": "1"}])
    assert parceiro.buscar(5, "jornaldapb") == [{"id": "1"}]


def test_meta_ok_nao_chama_hiker(monkeypatch):
    monkeypatch.setenv("HIKERAPI_KEY", "k")
    monkeypatch.setattr(parceiro, "_buscar_meta", lambda l, u=None: [{"id": "meta"}])
    monkeypatch.setattr(hiker, "buscar", lambda u, l: pytest.fail("não deveria chamar"))
    assert parceiro.buscar(5) == [{"id": "meta"}]
