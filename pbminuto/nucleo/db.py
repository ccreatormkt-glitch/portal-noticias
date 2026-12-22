"""Registro (SQLite) de tudo que o bot já viu e publicou, para nunca repetir notícia."""
import json
import sqlite3
import time
from pathlib import Path

from pbminuto.nucleo.config import DB_PATH, DEDUPE_HOURS, LOG_PATH


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.execute("""CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, fp TEXT, stems TEXT,
        headline TEXT, source TEXT, status TEXT, ig_id TEXT, note TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS meta (
        fp TEXT PRIMARY KEY, chapeu TEXT, gatilho TEXT, potencial INTEGER, formato TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS regiao (fp TEXT PRIMARY KEY, regiao TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS publicadas (
        ig_id TEXT PRIMARY KEY, ts REAL, titulo TEXT, titulo_fonte TEXT, texto TEXT,
        cidade TEXT, chapeu TEXT, links TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS metricas (
        ig_id TEXT PRIMARY KEY, ts REAL, reach INTEGER, saved INTEGER, shares INTEGER,
        likes INTEGER, comments INTEGER, score REAL)""")
    for col in ("views INTEGER", "variante TEXT"):  # colunas novas (relatório semanal e teste A/B)
        try:
            c.execute(f"ALTER TABLE metricas ADD COLUMN {col}")
        except sqlite3.OperationalError:
            pass
    c.execute("""CREATE TABLE IF NOT EXISTS variantes (ig_id TEXT PRIMARY KEY, variante TEXT)""")
    return c


def save_meta(fp, card):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO meta VALUES (?,?,?,?,?)",
                  (fp, card.get("chapeu"), card.get("gatilho"), card.get("potencial"), card.get("formato")))


def published_without_metrics(min_h=24, max_h=24 * 7):
    now = time.time()
    with _conn() as c:
        return [r[0] for r in c.execute(
            "SELECT DISTINCT p.ig_id FROM posts p LEFT JOIN metricas m ON m.ig_id = p.ig_id "
            "WHERE p.status='published' AND p.ig_id != '' AND m.ig_id IS NULL AND p.ts BETWEEN ? AND ?",
            (now - max_h * 3600, now - min_h * 3600))]


def save_metrics(ig_id, m: dict):
    reach = max(1, m.get("reach", 0))
    score = (m.get("shares", 0) * 3 + m.get("saved", 0) * 2 + m.get("comments", 0)
             + m.get("likes", 0) * 0.5) / reach * 1000
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO metricas (ig_id, ts, reach, saved, shares, likes, comments, score, views) "
                  "VALUES (?,?,?,?,?,?,?,?,?)",
                  (ig_id, time.time(), m.get("reach", 0), m.get("saved", 0), m.get("shares", 0),
                   m.get("likes", 0), m.get("comments", 0), score, m.get("views", 0)))
    return score


def tem_metricas(ig_id: str) -> bool:
    with _conn() as c:
        return c.execute("SELECT 1 FROM metricas WHERE ig_id=?", (ig_id,)).fetchone() is not None


def marcar_variante(ig_id: str, variante: str):
    """Guarda qual versão (teste A/B) saiu neste post, para o relatório comparar."""
    if ig_id and variante:
        with _conn() as c:
            c.execute("INSERT OR REPLACE INTO variantes VALUES (?,?)", (ig_id, variante))


def desempenho(campo="chapeu") -> dict:
    """Média do score de engajamento por editoria (ou por gatilho), dos últimos 30 dias."""
    since = time.time() - 30 * 86400
    with _conn() as c:
        rows = c.execute(
            f"SELECT mt.{campo}, AVG(m.score), COUNT(*) FROM metricas m "
            "JOIN posts p ON p.ig_id = m.ig_id JOIN meta mt ON mt.fp = p.fp "
            f"WHERE m.ts > ? GROUP BY mt.{campo}", (since,)).fetchall()
    return {k: (avg, n) for k, avg, n in rows if k}


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


FALHAS = ("falha_publicacao", "falha_video")
MAX_TENTATIVAS = 3


def seen(fp: str, stems: set) -> bool:
    """True se a notícia (ou uma quase igual) já foi tratada. Falhas de publicação não contam,
    para a notícia ser tentada de novo — até MAX_TENTATIVAS vezes."""
    cutoff = time.time() - DEDUPE_HOURS * 3600
    with _conn() as c:
        rows = c.execute("SELECT fp, stems, status FROM posts WHERE ts > ?", (cutoff,)).fetchall()
    falhas = sum(1 for f, _, st in rows if f == fp and st in FALHAS)
    if falhas >= MAX_TENTATIVAS:
        return True
    return any((old_fp == fp or _jaccard(stems, set(old.split())) >= 0.45) and st not in FALHAS
               for old_fp, old, st in rows)


def manchete_repetida(titulo: str, ignorar_fp: str = "") -> str:
    """Compara uma manchete com as que já saíram nos últimos dias (o mesmo fato vindo de outro
    portal, com outras palavras). Devolve a manchete parecida, ou ''."""
    from pbminuto.coleta.sources import mesma_historia
    cutoff = time.time() - DEDUPE_HOURS * 3600
    with _conn() as c:
        rows = c.execute("SELECT headline FROM posts WHERE ts > ? AND status IN ('published','gerado','na_fila') "
                         "AND fp != ?", (cutoff, ignorar_fp or "")).fetchall()
    for (h,) in rows:
        if h and mesma_historia(titulo, h):
            return h
    return ""


def record(fp, stems, headline, source, status, ig_id="", note=""):
    with _conn() as c:
        c.execute("INSERT INTO posts (ts, fp, stems, headline, source, status, ig_id, note) "
                  "VALUES (?,?,?,?,?,?,?,?)",
                  (time.time(), fp, " ".join(sorted(stems)), headline, source, status, ig_id, note))
    log({"event": status, "headline": headline, "source": source, "ig_id": ig_id, "note": note})


def update_status(fp, status, ig_id="", note=""):
    with _conn() as c:
        c.execute("UPDATE posts SET status=?, ig_id=?, note=? "
                  "WHERE id = (SELECT MAX(id) FROM posts WHERE fp=?)", (status, ig_id, note, fp))
        row = c.execute("SELECT headline, source FROM posts WHERE fp=?", (fp,)).fetchone()
    log({"event": status, "headline": row[0] if row else "", "source": row[1] if row else "",
         "ig_id": ig_id, "note": note})


def ultimo_evento() -> tuple:
    """(hora do último post de notícia, publicações que ele gastou: 1, ou 2 se também saiu nos Stories)."""
    with _conn() as c:
        ts = c.execute("SELECT MAX(ts) FROM posts WHERE status='published'").fetchone()[0] or 0.0
        story = c.execute("SELECT COUNT(*) FROM posts WHERE status='story' AND ts >= ?", (ts - 1,)).fetchone()[0]
    return ts, 1 + (1 if ts and story else 0)


def publicacoes_24h() -> int:
    """Publicações de notícia nas últimas 24h, contando os Stories (o limite da API conta os dois)."""
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM posts WHERE status IN ('published','story') AND ts > ?",
                         (time.time() - 86400,)).fetchone()[0]


def ultimo_publicado() -> float:
    """Hora (epoch) do último post de notícia publicado; 0 se nenhum."""
    with _conn() as c:
        return c.execute("SELECT MAX(ts) FROM posts WHERE status='published'").fetchone()[0] or 0.0


def published_since(segundos: float) -> int:
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM posts WHERE status='published' AND ts > ?",
                         (time.time() - segundos,)).fetchone()[0]


def published_today() -> int:
    since = time.time() - 24 * 3600
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM posts WHERE status='published' AND ts > ?",
                         (since,)).fetchone()[0]


def log(entry: dict):
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **entry}
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def historico(n=20) -> list:
    with _conn() as c:
        return c.execute("SELECT ts, ig_id, headline, source, note FROM posts WHERE status='published' "
                         "ORDER BY ts DESC LIMIT ?", (n,)).fetchall()


def marcar_regiao(fp: str, regiao: str):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO regiao VALUES (?,?)", (fp, regiao))


def categorias_recentes(n: int = 20) -> list:
    """[(ts, categoria)] das últimas n notícias publicadas. Posts de antes do mix (regiao 'paraiba'
    ou sem registro) são classificados pela manchete; 'brasil' antigo continua 'brasil'."""
    from pbminuto.coleta import sources
    with _conn() as c:
        rows = c.execute("SELECT p.ts, r.regiao, p.headline FROM posts p LEFT JOIN regiao r ON r.fp = p.fp "
                         "WHERE p.status='published' ORDER BY p.ts DESC LIMIT ?", (n,)).fetchall()
    out = []
    for ts, reg, titulo in rows:
        if reg in ("cg", "jp", "sertao", "brasil", "mundo", "pb"):
            out.append((ts, reg))
        else:
            out.append((ts, sources.categoria_texto(titulo or "")[0]))
    return out


def vez_do_brasil(cada: int) -> bool:
    """True quando os últimos (cada-1) posts publicados foram todos da Paraíba:
    assim 1 a cada `cada` posts é notícia do Brasil."""
    if cada <= 1:
        return cada == 1
    with _conn() as c:
        rows = c.execute("SELECT r.regiao FROM posts p LEFT JOIN regiao r ON r.fp = p.fp "
                         "WHERE p.status='published' ORDER BY p.ts DESC LIMIT ?", (cada - 1,)).fetchall()
    return len(rows) == cada - 1 and all((r[0] or "paraiba") != "brasil" for r in rows)


# ------------------------------------------------------------ banco de notícias já postadas
JANELA_REPETICAO_H = 7 * 24  # compara com tudo que saiu nos últimos 7 dias


def banco_csv() -> Path:
    """Planilha legível do banco (fica no repositório, ao lado do histórico)."""
    return Path(DB_PATH).parent / "noticias_publicadas.csv"


def registrar_publicada(card: dict, ig_id: str):
    """Guarda a notícia publicada no banco (SQLite) e numa planilha legível (CSV no repositório)."""
    import csv
    texto = " ".join([card.get("titulo", ""), card.get("linha_fina", ""), str(card.get("resumo", ""))])
    linha = (str(ig_id), time.time(), card.get("titulo", ""), card.get("titulo_fonte", ""), texto,
             card.get("cidade", ""), card.get("chapeu", ""), " ".join(card.get("links", []) or []))
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO publicadas VALUES (?,?,?,?,?,?,?,?)", linha)
        try:
            from pbminuto.coleta import semantico
            semantico.guardar(c, card, ig_id)  # vetor do sentido, para a trava semântica
        except Exception as e:
            print(f"[semântico] vetor não gravado ({type(e).__name__})")
    exportar_csv()


def exportar_csv():
    """Reescreve a planilha inteira a partir do banco (assim ela nunca fica com linha faltando)."""
    import csv
    with _conn() as c:
        rows = c.execute("SELECT ts, ig_id, titulo, titulo_fonte, cidade, chapeu, links FROM publicadas "
                         "ORDER BY ts").fetchall()
    arq = banco_csv()
    arq.parent.mkdir(parents=True, exist_ok=True)
    with open(arq, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["data_hora", "post_instagram", "manchete", "manchete_da_fonte", "cidade", "editoria", "links"])
        for ts, ig, tit, tit_f, cid, ch, links in rows:
            w.writerow([time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts - 3 * 3600)), ig, tit, tit_f, cid, ch, links])


def ja_publicada(card: dict, recentes_ig=()) -> str:
    """Antes de soltar uma notícia: ela (ou o mesmo fato com outras palavras) já foi postada?
    Confere 1) o banco de publicadas (manchete, manchete da fonte, links e texto), 2) o histórico
    antigo e 3) as legendas dos últimos posts do próprio Instagram. Devolve o motivo, ou ''."""
    from pbminuto.coleta.sources import mesma_historia, stems_of
    desde = time.time() - JANELA_REPETICAO_H * 3600
    meus = [x for x in (card.get("titulo", ""), card.get("titulo_fonte", "")) if x]
    meus_links = set(card.get("links", []) or [])
    meu_texto = set(stems_of(" ".join([card.get("titulo", ""), card.get("linha_fina", ""),
                                        str(card.get("resumo", ""))])))
    with _conn() as c:
        rows = c.execute("SELECT ig_id, titulo, titulo_fonte, texto, links FROM publicadas WHERE ts > ?",
                         (desde,)).fetchall()
    for ig_id, tit, tit_f, texto, links in rows:
        if meus_links & set((links or "").split()):
            return f"mesmo link de uma notícia já postada ({tit[:60]})"
        for a in meus:
            for b in (tit, tit_f):
                if b and mesma_historia(a, b):
                    return f"mesmo fato já postado: {tit[:60]}"
        outro = set(stems_of(texto or ""))
        if meu_texto and outro and len(meu_texto & outro) / len(meu_texto | outro) >= 0.42:
            return f"texto quase igual a uma notícia já postada ({tit[:60]})"
    for a in meus:
        h = manchete_repetida(a, ignorar_fp=card.get("fp", ""))  # sem contar a própria notícia
        if h:
            return f"mesmo fato já postado: {h[:60]}"
    for legenda in recentes_ig:
        primeira = legenda.strip().split("\n")[0]
        primeira = "".join(ch for ch in primeira if ch.isalnum() or ch.isspace() or ch in "-,.%$")
        if any(mesma_historia(a, primeira) for a in meus):
            return f"já está no Instagram: {primeira[:60]}"
        outro = set(stems_of(legenda[:400]))
        if meu_texto and outro and len(meu_texto & outro) / len(meu_texto | outro) >= 0.42:
            return f"já está no Instagram (texto parecido): {primeira[:60]}"
    try:  # por último (é a única que chama a rede): o mesmo fato com outras palavras
        from pbminuto.coleta import semantico
        with _conn() as c:
            motivo = semantico.repetida(c, card, desde)
        if motivo:
            return motivo
    except Exception as e:
        print(f"[semântico] trava pulada ({type(e).__name__})")
    return ""


def titulos_publicados(horas: int = 48) -> list:
    """Manchetes publicadas nas últimas `horas` (banco de notícias postadas + histórico)."""
    desde = time.time() - horas * 3600
    with _conn() as c:
        a = [r[0] for r in c.execute("SELECT titulo FROM publicadas WHERE ts > ? ORDER BY ts DESC", (desde,))]
        b = [r[0] for r in c.execute("SELECT headline FROM posts WHERE status='published' AND ts > ? "
                                     "ORDER BY ts DESC", (desde,))]
    vistos, out = set(), []
    for t in a + b:
        if t and t.lower() not in vistos:
            vistos.add(t.lower())
            out.append(t)
    return out


def ja_postado(fp: str, stems: set) -> bool:
    """Como seen(), mas só conta o que foi publicado/gerado (descartes antigos podem ser refeitos)."""
    cutoff = time.time() - DEDUPE_HOURS * 3600
    with _conn() as c:
        rows = c.execute("SELECT fp, stems FROM posts WHERE ts > ? AND status IN ('published','gerado','na_fila')",
                         (cutoff,)).fetchall()
    return any(old_fp == fp or _jaccard(stems, set(old.split())) >= 0.45 for old_fp, old in rows)
