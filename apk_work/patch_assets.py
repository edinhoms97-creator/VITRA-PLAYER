#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aplica as correcoes mapeadas diretamente sobre os assets internos do
VITRA-Player.apk (sem projeto Android / sem apktool).

Correcoes:
  1. CSS `inset:` -> `top/right/bottom/left` (compatibilidade com WebViews antigas),
     preservando `box-shadow: inset ...`, `env(safe-area-inset-*)` e o JS safeInsets.
  2. Player: botao Play centralizado (via correcao do inset de #ui/#centerZone),
     cartao "EPG • PROGRAMACAO" compacto e sem brilho/volume extras
     (remove a camada #dim, os icones sun/vol e os clamp()/min()/max() do EPG).
  3. Leitura de campos alternativos de capa em filmes e series antes da arte generica
     (helper coverCandidate + series_info + episodios).
  4. Mantem intactos: "• offline", Hero com wallpapers, persistencia de login e
     foco branco #FFFFFF.

Gera: apk_work/patched/assets/index.html e primeon-player.html
"""
import base64
import os
import re
import sys

# rodada 2 (Hero, logos, coracao, loading, EPG) vive em modulo separado
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch_round2 import patch_index_round2, patch_player_round2  # noqa: E402
from patch_round3 import patch_index_round3, patch_player_round3
from patch_round4 import patch_index_round4, patch_player_round4
from patch_round5 import patch_index_round5, patch_player_round5  # noqa: E402
from patch_round6 import patch_index_round6  # noqa: E402  # noqa: E402
from patch_round7 import patch_index_round7, patch_player_round7  # noqa: E402
from patch_round8 import patch_index_round8  # noqa: E402
from patch_round9 import patch_index_round9  # noqa: E402
from patch_round10 import patch_index_round10  # noqa: E402
from patch_round11 import patch_index_round11  # noqa: E402
from patch_round12 import patch_index_round12  # noqa: E402
from patch_round13 import patch_index_round13  # noqa: E402
from patch_round14 import patch_index_round14, patch_player_round14
from patch_round15 import patch_index_round15
from patch_round16 import patch_index_round16  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRACTED = os.path.join(ROOT, "apk_work", "extracted", "assets")
OUT = os.path.join(ROOT, "apk_work", "patched", "assets")

# ---------------------------------------------------------------------------
# 1) expansao do atalho CSS `inset`
# ---------------------------------------------------------------------------
INSET_RE = re.compile(r"(?<=[;{\n])(?P<ws>[ \t]*)inset[ \t]*:[ \t]*(?P<val>[^;}\n]*)")


def _split_values(val):
    parts, depth, cur = [], 0, ""
    for ch in val:
        if ch == "(":
            depth += 1
            cur += ch
        elif ch == ")":
            depth -= 1
            cur += ch
        elif ch.isspace() and depth == 0:
            if cur:
                parts.append(cur)
                cur = ""
        else:
            cur += ch
    if cur:
        parts.append(cur)
    return parts


def expand_inset(css):
    count = [0]

    def repl(m):
        val = m.group("val").strip()
        imp = ""
        if val.endswith("!important"):
            imp = "!important"
            val = val[: -len("!important")].strip()
        p = _split_values(val)
        if len(p) == 1:
            t, r, b, l = p[0], p[0], p[0], p[0]
        elif len(p) == 2:
            t, r, b, l = p[0], p[1], p[0], p[1]
        elif len(p) == 3:
            t, r, b, l = p[0], p[1], p[2], p[1]
        else:
            t, r, b, l = p[0], p[1], p[2], p[3]
        count[0] += 1
        longhands = (
            "top:%s%s;right:%s%s;bottom:%s%s;left:%s%s"
            % (t, imp, r, imp, b, imp, l, imp)
        )
        return m.group("ws") + longhands

    return INSET_RE.sub(repl, css), count[0]


# ---------------------------------------------------------------------------
# 2) bloco CSS compacto do EPG (sem clamp/min/max, sem gap flex, sem brilho)
# ---------------------------------------------------------------------------
EPG_START = "/* EPG (modo Canais) */"
EPG_END = "/* Progresso (Filmes e Séries) */"
NEW_EPG_CSS = """/* EPG (modo Canais) — cartão compacto, sem brilho/volume e compatível com WebViews antigas */
#epgPanel{position:absolute;right:24px;bottom:68px;width:400px;max-width:calc(100% - 24px);max-height:28vh;z-index:2;display:flex;flex-direction:column;border-radius:14px;
  background:var(--glass-strong);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);
  border:1px solid var(--stroke);overflow:hidden}
/* Play/pause central sempre acima do cartao do EPG (nunca coberto). */
#centerZone{z-index:4}
/* Telas estreitas (mobile): EPG mais baixo e mais baixo ainda em altura. */
@media(max-width:620px){#epgPanel{bottom:52px;max-height:24vh}#epgRows{max-height:110px}}
#epgHead{display:flex;flex:none;align-items:center;padding:8px 12px 6px;min-width:0}
#epgHead>*+*{margin-left:6px}
.epg-title{font-weight:700;font-size:14px;white-space:nowrap}
.epg-hint{color:var(--txt-dim);font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.epg-spacer{flex:1}
#epgRows{flex:1 1 auto;min-height:0;max-height:150px;overflow-y:auto;padding:0 8px 8px;scrollbar-width:thin}
.epg-row{padding:7px 10px;border-radius:10px;font-size:13px;color:var(--txt);cursor:pointer;outline:none}
.epg-row b{font-weight:700}
.epg-row:focus{background:rgba(255,255,255,.12);box-shadow:var(--ring)}
.now-pct{height:3px;background:rgba(255,255,255,.25);border-radius:2px;margin-top:8px;overflow:hidden}
.now-fill{height:100%;width:0;background:#fff;border-radius:2px}
"""

DIM_CSS = (
    "/* Brilho (fallback CSS quando não há AndroidBridge) */\n"
    "#dim{position:absolute;inset:0;background:#000;pointer-events:none;opacity:0;z-index:2;transition:opacity .2s linear}\n"
)
SUNVOL_RE = re.compile(r"\n[ \t]*(?:sun|vol):[ \t]*svg\('[^']*'\),")
DIM_DIV_RE = re.compile(r"\n[ \t]*<div id=\"dim\"></div>")


def patch_player(text, label):
    report = []

    # (a) remove a camada de brilho #dim e os icones de brilho/volume (mortos na UI)
    if DIM_CSS in text:
        text = text.replace(DIM_CSS, "", 1)
        report.append("removido CSS #dim (brilho)")
    else:
        report.append("AVISO: CSS #dim nao encontrado")
    n_sunvol = len(SUNVOL_RE.findall(text))
    text = SUNVOL_RE.sub("", text)
    report.append("removidos icones sun/vol: %d" % n_sunvol)
    text, n_dimdiv = DIM_DIV_RE.subn("", text)
    report.append("removido <div id=dim>: %d" % n_dimdiv)

    # (b) cartao EPG compacto
    s = text.index(EPG_START)
    e = text.index(EPG_END, s)
    old_epg = text[s:e]
    text = text[:s] + NEW_EPG_CSS + "\n" + text[e:]
    report.append("EPG compacto (bloco de %d -> %d bytes)" % (len(old_epg), len(NEW_EPG_CSS)))

    # (c) expansao do inset APENAS dentro de <style>...</style>
    def repl_style(m):
        expanded, n = expand_inset(m.group(2))
        report.append("inset expandidos no <style>: %d" % n)
        return m.group(1) + expanded + m.group(3)

    text, ns = re.subn(r"(<style>)(.*?)(</style>)", repl_style, text, count=1, flags=re.S)
    if ns != 1:
        raise RuntimeError("[%s] bloco <style> nao encontrado" % label)

    # (c2) espacamento da capsula sem depender de flex `gap` (ausente em
    #      WebViews antigas). Mesma tecnica do PRIME ON: .player-capsule>*+*.
    text, n_cap = re.subn(
        r"\.ctrlCapsule\{display:flex;align-items:center;gap:20px;",
        ".ctrlCapsule{display:flex;align-items:center;", text, count=1)
    text, n_cap2 = re.subn(
        r"\.ctrlCapsule\{gap:14px;padding:10px 18px\}",
        ".ctrlCapsule>*+*{margin-left:14px}\n.ctrlCapsule{padding:10px 18px}", text, count=1)
    if n_cap == 1:
        text = text.replace(
            "#centerZone>*{pointer-events:auto}\n",
            "#centerZone>*{pointer-events:auto}\n"
            ".ctrlCapsule>*+*{margin-left:20px}\n", 1)
        report.append("capsula: gap -> margem entre botoes (legado)")
    if n_cap2 == 1:
        report.append("capsula: gap responsivo -> margem entre botoes")

    # (d) rodada 2: tela preta com spinner, sem aviso de "esticar", controles limpos
    text, report = patch_player_round2(text, report)

    # (d2) rodada 3: 2 guias, lista de canais a esquerda, loading so na 1a abertura
    text, report = patch_player_round3(text, report)

    # (d3) rodada 4: loading sem tela preta, EPG/barra compactos, LISTA DE CANAIS -> guia
    text, report = patch_player_round4(text, report)

    # (d4) rodada 5: continuidade — load() nao reinicia o mesmo stream
    text, report = patch_player_round5(text, report)

    # (d5) rodada 7: selecao do foco segue o formato do botao (sem outline retangular)
    text, report = patch_player_round7(text, report)
    text = patch_player_round14(text)
    report.append("rodada 14 (player): proximo episodio alcancavel com o controle")

    # (e) sanidade: nenhum `inset:` como propriedade restante, box-shadow/env preservados
    leftover = re.findall(r"(?<=[;{\n])[ \t]*inset[ \t]*:", text)
    if leftover:
        raise RuntimeError("[%s] ainda ha %d declaracoes inset:" % (label, len(leftover)))
    if "box-shadow:inset" not in text and "box-shadow: inset" not in text:
        # pode nao haver box-shadow inset no player; apenas registro
        pass
    return text, report


# ---------------------------------------------------------------------------
# 3) campos alternativos de capa
# ---------------------------------------------------------------------------
SAFEURL_ANCHOR = "};\nconst app = { connectGeneration:"

COVER_FN = r"""
/* Capa: tenta os campos alternativos do provedor antes de cair na arte genérica.
   Lê também objetos aninhados (info / movie_data / data), arrays e caminhos
   relativos do TMDB. Compatível com WebViews antigas (sem ?. / sem arrow). */
function coverCandidate(info, preferred) {
  if (!info || typeof info !== "object") return "";
  var scopes = [info, info.info, info.movie_data, info.data];
  var keys = (preferred || []).concat([
    "cover", "cover_big", "cover_big_url", "cover_url", "coverBig",
    "poster", "poster_path", "poster_url",
    "stream_icon", "movie_image", "movie_image_big", "image", "img", "thumbnail", "thumb",
    "backdrop_path", "backdrop", "backdrop_url", "wallpaper", "wallpaper_url"
  ]);
  var one = function (v) {
    if (Array.isArray(v)) {
      var pick = "";
      for (var j = 0; j < v.length; j++) {
        if (typeof v[j] === "string" && v[j].trim()) { pick = v[j]; break; }
      }
      v = pick;
    }
    if (typeof v !== "string" || !v.trim()) return "";
    v = v.trim();
    if (v.indexOf("/") === 0 && v.indexOf("//") !== 0) {
      v = "https://image.tmdb.org/t/p/original" + v;
    } else if (v.indexOf("//") === 0) {
      v = "https:" + v;
    }
    return safeURL(v);
  };
  for (var s = 0; s < scopes.length; s++) {
    var scope = scopes[s];
    if (!scope || typeof scope !== "object") continue;
    for (var k = 0; k < keys.length; k++) {
      var u = one(scope[keys[k]]);
      if (u) return u;
    }
  }
  return "";
}
"""


def patch_index(text):
    report = []

    # --- (1) inset do CSS principal, somente dentro de <style> ---
    def repl_style(m):
        expanded, n = expand_inset(m.group(2))
        report.append("inset expandidos no <style>: %d" % n)
        if n != 28:
            raise RuntimeError("esperadas 28 declaracoes inset, encontradas %d" % n)
        return m.group(1) + expanded + m.group(3)

    text, ns = re.subn(r"(<style>)(.*?)(</style>)", repl_style, text, count=1, flags=re.S)
    if ns != 1:
        raise RuntimeError("bloco <style> do index nao encontrado")

    # fallback legado para max()+env() no splash (posicionamento critico)
    old_max = "bottom:max(18px,env(safe-area-inset-bottom))"
    if old_max in text:
        text = text.replace(old_max, "bottom:18px;" + old_max, 1)
        report.append("fallback legado para bottom:max(env())")

    # --- (3) helper de capa ---
    if SAFEURL_ANCHOR not in text:
        raise RuntimeError("ancora safeURL/app nao encontrada")
    text = text.replace(SAFEURL_ANCHOR, "};\n" + COVER_FN + "\nconst app = { connectGeneration:", 1)
    report.append("helper coverCandidate() inserido")

    # --- (3) mapeamentos VOD / series ---
    vod_old = "{ img: safeURL(x.stream_icon), backdrop: backdropCandidate(x)"
    vod_new = "{ img: coverCandidate(x, [\"stream_icon\"]), backdrop: backdropCandidate(x)"
    if text.count(vod_old) != 1:
        raise RuntimeError("ancora VOD nao encontrada (count=%d)" % text.count(vod_old))
    text = text.replace(vod_old, vod_new, 1)
    report.append("VOD: img = coverCandidate(x, ['stream_icon'])")

    ser_old = "{ img: safeURL(x.cover), seriesId: x.series_id"
    ser_new = "{ img: coverCandidate(x, [\"cover\"]), seriesId: x.series_id"
    if text.count(ser_old) != 1:
        raise RuntimeError("ancora series nao encontrada (count=%d)" % text.count(ser_old))
    text = text.replace(ser_old, ser_new, 1)
    report.append("Series: img = coverCandidate(x, ['cover'])")

    # --- (3) series_info: preenche capa e backdrop a partir de data.info/data ---
    si_old = """    const backdrop = backdropCandidate(data.info);
    if (backdrop) {
      selected.backdrop = backdrop;
    }"""
    si_new = si_old + """
    if (!selected.img) {
      const cover = coverCandidate(data.info) || coverCandidate(data);
      if (cover) selected.img = cover;
    }"""
    if text.count(si_old) != 1:
        raise RuntimeError("ancora get_series_info nao encontrada")
    text = text.replace(si_old, si_new, 1)
    report.append("get_series_info: capa alternativa em selected.img")

    # --- (3) episodios: usa info.movie_image quando disponivel ---
    ep_old = """({ season: Number(season), id: e.id, title: esc(e.title || "Episódio ".concat(i + 1)), extension: String(e.container_extension || "mp4").replace(/[^a-z0-9]/gi, "") })));"""
    ep_new = """({ season: Number(season), id: e.id, title: esc(e.title || "Episódio ".concat(i + 1)), extension: String(e.container_extension || "mp4").replace(/[^a-z0-9]/gi, ""), img: coverCandidate(e, ["movie_image"]) })));"""
    if text.count(ep_old) != 1:
        raise RuntimeError("ancora episodios nao encontrada (count=%d)" % text.count(ep_old))
    text = text.replace(ep_old, ep_new, 1)
    report.append("episodios: img = coverCandidate(e, ['movie_image'])")

    # --- (3b) rodada 2: Hero, logos, coracao, loading, EPG ---
    text, report = patch_index_round2(text, report)

    # --- (3c) rodada 3: 11 criterios (Hero, foco, EPG, detalhes, QR, cache, bordas, loading) ---
    text, report = patch_index_round3(text, report)

    # --- (3d) rodada 4: 5 criterios (mini player TV, sem tela preta, EPG/barra,
    #     Lista de Canais -> guia, Hero com capa) + logos dos canais ---
    text, report = patch_index_round4(text, report)

    # --- (3e) rodada 5: foco adaptativo, logos (causa raiz), cliques do EPG,
    #     continuidade de reproducao, Hero so com wallpaper real ---
    text, report = patch_index_round5(text, report)

    # --- (3f) rodada 6: wallpaper real no banner da tela de detalhes ---
    text, report = patch_index_round6(text, report)

    # --- (3g) rodada 7: TMDB nos heroes (min 12), logos por familia, EPG livre,
    #     excluir lista salva, foco do player arredondado ---
    text, report = patch_index_round7(text, report)

    # --- (3h) rodada 8: TMDB completo (auth/config/preload), Hero 12 sem
    #     imagem repetida, nomes sem entidades HTML ---
    text, report = patch_index_round8(text, report)

    # --- (3i) rodada 9: cache TMDB sem veneno de aborto, banner com wallpaper
    #     do app como fallback, Hero sem imagem repetida (claim por URL resolvida) ---
    text = patch_index_round9(text)
    report.append("rodada 9: tmdb retry/abort-safe + banner fallback + hero claim")

    # --- (3j) rodada 10: Hero 12-30 sem imagem repetida (resolucao paralela de
    #     wallpaper proprio) + pre-carregamento adiantado dos wallpapers ---
    text = patch_index_round10(text)
    report.append("rodada 10: hero 12-30 + wallpapers repetidos resolvidos + preload adiantado")

    # --- (3l) rodada 11: fluxo das series (TMDB primeiro) para Filmes/Hero,
    #     Hero nunca reduzido a 1 item, pastas Lancamentos sempre no Hero ---
    text = patch_index_round11(text)
    report.append("rodada 11: TMDB primeiro (filmes=series) + hero resiliente + lancamentos")

    # --- (3m) rodada 12: Hero 12-30 por pastas (lanc/4k/generos) com fallback
    #     anti-1-titulo, slide 5s, cache de capas e Filmes paginado ---
    text = patch_index_round12(text)
    report.append("rodada 12: hero por pastas 12-30 + slide 5s + cache de capas + filmes rapido")

    # --- (3n) rodada 13: demo isolado (so modo demo) + TMDB filmes = series ---
    text = patch_index_round13(text)
    report.append("rodada 13: isolamento demo + openMovie igual openSeries")

    # --- (3o) rodada 14: hero 10x4k+5 generos (sem nacionais/lancamentos),
    #     boot blindado, EPG 3 dias auto, repaint so de imagem, foco do ep na
    #     capa, proximo episodio alcancavel ---
    text = patch_index_round14(text)
    report.append("rodada 14: hero 4k/generos + boot blindado + EPG 3d + repaint imagem-only")

    # --- (3p) rodada 15: reversao do repaint TMDB (hero filmes/series volta
    #     ao que funcionava) + hero da home 30 itens sem lancamentos/nacional ---
    text = patch_index_round15(text)
    report.append("rodada 15: reversao repaint TMDB + hero home 30 itens (sem lanc/nacional)")

    # --- (3q) rodada 16: hero de filmes no padrao do de series (carga/formato)
    #     + foco do controle com o formato do botao (sem retangulo) ---
    text = patch_index_round16(text)
    report.append("rodada 16: hero filmes = padrao series + foco adaptado ao formato do botao")

    # --- (4) verificacao de preservacao ---
    for token, desc in [
        ("offline</b>", "• offline"),
        ("DEMO_HERO_IMAGES", "Hero wallpapers"),
        ("heroBackdropURLs", "Hero wallpapers (backdrops)"),
        ('storage.get("accounts"', "persistencia de login"),
        ("#FFFFFF", "foco branco #FFFFFF"),
    ]:
        if token not in text:
            raise RuntimeError("RECURSO A PRESERVAR AUSENTE: %s (%s)" % (desc, token))
    report.append("preservados: offline / Hero / login / foco #FFFFFF")

    # --- (2) reconstroi o primePage embutido a partir da copia decodificada ---
    m = re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', text)
    if not m:
        raise RuntimeError("const primePage nao encontrada")
    decoded = base64.b64decode(m.group(1)).decode("utf-8")
    patched_player_from_index, rep2 = patch_player(decoded, "primePage(embutido)")
    new_b64 = base64.b64encode(patched_player_from_index.encode("utf-8")).decode("ascii")
    text = re.sub(
        r'(const primePage = ")[A-Za-z0-9+/=]+(")',
        lambda mm: mm.group(1) + new_b64 + mm.group(2),
        text,
        count=1,
    )
    report.append("primePage embutido repactado (%d -> %d bytes b64)" % (len(m.group(1)), len(new_b64)))
    for r in rep2:
        report.append("  [primePage] " + r)

    return text, report


def main():
    os.makedirs(OUT, exist_ok=True)

    # ---- index.html ----
    idx = open(os.path.join(EXTRACTED, "index.html"), "r", encoding="utf-8").read()
    idx_out, rep = patch_index(idx)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="").write(idx_out)
    print("== assets/index.html ==")
    for r in rep:
        print("   -", r)

    # ---- primeon-player.html (copia standalone usada pela WebView nativa) ----
    pl = open(os.path.join(EXTRACTED, "primeon-player.html"), "r", encoding="utf-8").read()
    pl_out, rep = patch_player(pl, "primeon-player.html")
    open(os.path.join(OUT, "primeon-player.html"), "w", encoding="utf-8", newline="").write(pl_out)
    print("\n== assets/primeon-player.html ==")
    for r in rep:
        print("   -", r)

    # ---- validacoes finais ----
    print("\n== validacao ==")
    for f in ("index.html", "primeon-player.html"):
        t = open(os.path.join(OUT, f), "r", encoding="utf-8").read()
        leftover = re.findall(r"(?<=[;{\n])[ \t]*inset[ \t]*:", t)
        print("   %s: %d bytes, %d 'inset:' restantes" % (f, len(t.encode("utf-8")), len(leftover)))
        assert not leftover, "ainda ha inset: em " + f
    # verifica que o primePage embutido bate com a copia standalone (CSS identico)
    t = open(os.path.join(OUT, "index.html"), "r", encoding="utf-8").read()
    mm = re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', t)
    dec = base64.b64decode(mm.group(1)).decode("utf-8")
    css_emb = re.search(r"<style>(.*?)</style>", dec, re.S).group(1)
    css_std = re.search(r"<style>(.*?)</style>", pl_out, re.S).group(1)
    print("   CSS do primePage == CSS standalone:", css_emb == css_std)
    assert css_emb == css_std
    print("OK")


if __name__ == "__main__":
    main()
