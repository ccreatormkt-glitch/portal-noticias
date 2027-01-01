"""Regra dos Stories (22/11/2026): só posts da Paraíba vão também para os Stories, e cada Story conta
como uma publicação no limite de 24h (o ritmo dobra depois de um post com Story)."""
import time

from pbminuto.nucleo import config
from pbminuto.nucleo import db
from pbminuto.coleta import parceiro
from pbminuto.publicacao import publish


def test_so_post_da_paraiba_vai_para_os_stories(monkeypatch):
    feitos = []
    monkeypatch.setattr(config, "STORIES", "paraiba")
    monkeypatch.setattr(publish, "quota_left", lambda: 10)
    monkeypatch.setattr(publish, "post_story", lambda v: feitos.append(v) or "S1")
    assert publish.story_se_paraiba("brasil", "v.mp4") == ""
    assert publish.story_se_paraiba("mundo", "v.mp4") == ""
    assert publish.story_se_paraiba("cg", "v.mp4") == "S1"
    assert publish.story_se_paraiba("jp", "v.mp4") == "S1"
    assert publish.story_se_paraiba("pb", "v.mp4") == "S1"
    assert len(feitos) == 3


def test_story_nao_sai_sem_vaga_e_nao_derruba_o_post(monkeypatch):
    monkeypatch.setattr(config, "STORIES", "paraiba")
    monkeypatch.setattr(publish, "quota_left", lambda: 0)
    assert publish.story_se_paraiba("cg", "v.mp4") == ""

    def quebra(v):
        raise RuntimeError("erro da Meta")
    monkeypatch.setattr(publish, "quota_left", lambda: 5)
    monkeypatch.setattr(publish, "post_story", quebra)
    assert publish.story_se_paraiba("cg", "v.mp4") == ""


def test_post_com_story_dobra_a_espera(monkeypatch):
    agora = time.time()
    monkeypatch.setattr(parceiro, "ultimo_evento", lambda caminho=None: (0.0, 1))
    monkeypatch.setattr(db, "ultimo_evento", lambda: (agora - 60, 1))
    so_feed = parceiro.espera_ritmo()
    monkeypatch.setattr(db, "ultimo_evento", lambda: (agora - 60, 2))
    com_story = parceiro.espera_ritmo()
    assert abs(com_story - (so_feed + config.INTERVALO_POSTS)) < 5


def test_story_de_parceiro_conta_no_limite_de_24h(tmp_path):
    import json
    arq = tmp_path / "parceiro.json"
    arq.write_text(json.dumps({"vistos": {
        "a": {"ts": time.time() - 60, "status": "publicado", "story": "S9"},
        "b": {"ts": time.time() - 120, "status": "publicado"}}}))
    assert parceiro.publicados_24h(arq) == 3
    assert parceiro.ultimo_evento(arq)[1] == 2


def test_modo_top_so_manda_os_mais_vistos(monkeypatch):
    feitos = []
    monkeypatch.setattr(config, "STORIES", "top")
    monkeypatch.setattr(publish, "quota_left", lambda: 10)
    monkeypatch.setattr(publish, "post_story", lambda v: feitos.append(v) or "S1")
    assert publish.story_se_paraiba("cg", "v.mp4") == ""                      # sem destaque: só feed
    assert publish.story_se_paraiba("brasil", "v.mp4", True) == ""            # Brasil nunca
    assert publish.story_se_paraiba("cg", "v.mp4", True) == "S1"
    assert len(feitos) == 1


def test_destaque_e_o_topo_dos_posts_do_parceiro(monkeypatch):
    monkeypatch.setattr(config, "STORIES_PERCENTIL", 70)
    posts = [{"id": str(i), "views": v} for i, v in enumerate([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000])]
    assert [parceiro.destaque(p, posts) for p in posts].count(True) == 3
    assert parceiro.destaque({"views": 0}, posts) is False
    assert parceiro.destaque({"like_count": 5, "comments_count": 1}, [{"like_count": 5, "comments_count": 1}]) is True


def test_nunca_convida_collab_nem_marca_conta(monkeypatch):
    enviados = []

    class R:
        def post(self, url, data=None, timeout=None):
            enviados.append(dict(data))
            return object()
    monkeypatch.setattr(publish, "_ig", lambda: R())
    monkeypatch.setattr(publish, "_check", lambda r: {"id": "1"})
    publish._container(media_type="REELS", video_url="u", collaborators="x", user_tags="y", invite_collaborators="z")
    assert enviados and not ({"collaborators", "user_tags", "invite_collaborators"} & set(enviados[0]))
    assert enviados[0]["media_type"] == "REELS"
