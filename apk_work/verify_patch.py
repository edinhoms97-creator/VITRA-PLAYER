#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validacao dos criterios de aceitacao sobre o APK final e os assets soltos."""
import base64
import difflib
import re
import zipfile

import os

FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v4.apk")
ORIG = "dropbox/VITRA-Player.apk"
STANDALONE = "assets-corrigidos"

fails = []


def chk(label, cond):
    print(("  OK   " if cond else "  FAIL ") + label)
    if not cond:
        fails.append(label)


z = zipfile.ZipFile(FINAL)
o = zipfile.ZipFile(ORIG)
idx = z.read("assets/index.html").decode("utf8")
orig = o.read("assets/index.html").decode("utf8")
pl = z.read("assets/primeon-player.html").decode("utf8")
emb = base64.b64decode(
    re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', idx).group(1)
).decode("utf8")

print("=== 1) inset legado (posicionamento CSS) ===")
for nm, s in [("index.html", idx), ("primeon-player.html", pl), ("primePage embutido", emb)]:
    css = s[s.find("<style>"):s.find("</style>")]
    chk("%s: 0 declaracoes inset:" % nm,
        len(re.findall(r"(?<![-\w])inset\s*:", css)) == 0)
chk("preserva box-shadow: inset", "box-shadow:inset" in idx.replace(" ", ""))
chk("preserva env(safe-area-inset-bottom)", "env(safe-area-inset-bottom)" in idx)
chk("preserva safeInsets / vitraSetInsets", "safeInsets" in idx and "vitraSetInsets" in idx)
chk("fallback legado bottom:18px",
    "bottom:18px;bottom:max(18px,env(safe-area-inset-bottom))" in idx)

print("\n=== 2) Play / capsula centralizados ===")
for nm, s in [("primeon-player.html", pl), ("primePage embutido", emb)]:
    m = re.search(r"#centerZone\{[^}]*\}", s)
    chk("%s: #centerZone full-bleed flex centrado" % nm,
        bool(m) and all(k in m.group(0) for k in
                        ("top:0", "right:0", "bottom:0", "left:0",
                         "align-items:center", "justify-content:center")))
    chk("%s: capsula sem flex gap" % nm,
        "gap:20px" not in s and ".ctrlCapsule>*+*{margin-left:" in s)
chk("buildCenter: live play direto, VOD capsula rew/play/ffw",
    'class="ctrlCapsule"><button id="btnRew"' in pl and 'id="btnFfw"' in pl)

print("\n=== 3) EPG compacto ===")
for nm, s in [("primeon-player.html", pl), ("primePage embutido", emb)]:
    chk("%s: EPG • PROGRAMAÇÃO" % nm, "EPG • PROGRAMAÇÃO" in s)
    chk("%s: painel 340px colado no rodape (R4)" % nm,
        "width:340px;max-width:calc(100% - 40px);max-height:none;z-index:2" in s
        and "bottom:64px" in s)
    chk("%s: linhas sem altura excedente (R4)" % nm,
        "#epgRows{flex:1 1 auto;min-height:0;max-height:none" in s)
    chk("%s: play/pause acima do EPG" % nm,
        "#centerZone{z-index:4}" in s)
    chk("%s: mobile com EPG baixo e flexivel (R4)" % nm,
        "@media(max-width:620px){#epgPanel{bottom:56px;max-height:none}" in s)
    chk("%s: sem clamp/min/max no painel" % nm,
        not re.search(r"#epgPanel\{[^}]*\b(?:clamp|min|max)\(", s))

print("\n=== 4) sem UI de brilho / volume ===")
for nm, s in [("primeon-player.html", pl), ("primePage embutido", emb)]:
    chk("%s: sem #dim / sun / vol" % nm,
        'id="dim"' not in s and "sun:" not in s and "vol:" not in s and "#dim{" not in s)
chk("API nativa de volume preservada",
    "playbackSnapshot.volume" in pl and "NATIVE.setVolume" in pl)

print("\n=== 5) capas alternativas antes da arte generica ===")
chk("coverCandidate() definido", "function coverCandidate(" in idx)
for k in ["cover", "cover_big", "cover_big_url", "cover_url", "poster",
          "poster_path", "stream_icon", "movie_image", "movie_image_big",
          "backdrop_path", "backdrop", "wallpaper_url"]:
    chk("  alias %s" % k, '"%s"' % k in idx)
chk("VOD: coverCandidate(x, stream_icon)", 'coverCandidate(x, ["stream_icon"])' in idx)
chk("Series: coverCandidate(x, cover)", 'coverCandidate(x, ["cover"])' in idx)
chk("detalhe de serie: capa alternativa",
    "coverCandidate(data.info) || coverCandidate(data)" in idx)
chk("episodios: coverCandidate(e, movie_image)",
    'coverCandidate(e, ["movie_image"])' in idx)
chk("objetos aninhados info/movie_data/data",
    "info.movie_data" in idx and "info.data" in idx)
chk("caminho relativo TMDB", "https://image.tmdb.org/t/p/original" in idx)

print("\n=== 6) preservacoes ===")
offline = '<b aria-label="offline"><i class="dot" aria-hidden="true">•</i> offline</b>'
chk("• offline presente e identico ao original", offline in idx and offline in orig)
for k in ["heroWallpaper", "heroBackdropURLs", "DEMO_HERO_IMAGES",
          "heroLocalURL", "updateVisibleBackdrop"]:
    chk("Hero: %s inalterado" % k, k in idx and k in orig)
for k in ["const storage = {", "activeAccount", "accounts", "localStorage"]:
    chk("login: %s inalterado" % k, k in idx and k in orig)
chk("foco branco #FFFFFF", "#FFFFFF" in idx)
chk("regra :focus com #fff", bool(re.search(r":focus\{[^}]*#fff", idx)))
# linhas de LOGICA sensiveis nao podem mudar; a unica linha de CSS sensivel
# que muda e #hero .hero-wait (expansao do inset:0), mantendo color:#FFFFFF.
sm = difflib.SequenceMatcher(None, orig.splitlines(), idx.splitlines(), autojunk=False)
opcodes = [op for op in sm.get_opcodes() if op[0] != "equal"]
logic = ('aria-label="offline"', "heroWallpaper", "activeAccount", "const storage")
touched = [l for _tag, i1, i2, _j1, _j2 in opcodes
           for l in orig.splitlines()[i1:i2] if any(k in l for k in logic)]
chk("nenhuma linha de logica offline/Hero/login alterada", not touched)
chk("todas as regras de foco #FFFFFF originais preservadas",
    all(r in idx for r in [
        ".shared-panel .navpill.w .tb.on,.shared-dock .di.on,.pl.on:not(.ol){background:#FFFFFF;color:#111;border-color:#FFFFFF}",
        ".watch-heart,.watch-heart:focus,.six-grid .tvc .fav-button.is-favorite{color:#FFFFFF}",
        ".shared-dock .di[data-f]:focus,.six-grid [data-f]:focus,.detail-hscroll [data-f]:focus{transform:none;outline:2px solid #FFFFFF;outline-offset:-3px}",
    ]))
chk("nenhum #FFFFFF original removido",
    idx.count("#FFFFFF") >= orig.count("#FFFFFF"))
hero_wait = re.search(r"#hero \.hero-wait\{[^}]*\}", idx)
chk("#hero .hero-wait: inset expandido e #FFFFFF mantido",
    bool(hero_wait) and "inset:" not in hero_wait.group(0)
    and "top:0;right:0;bottom:0;left:0" in hero_wait.group(0)
    and "color:#FFFFFF" in hero_wait.group(0))
print("  blocos alterados no index.html: %d" % len(opcodes))

print("\n=== 7) identidade / integridade ===")
from androguard.core.apk import APK  # noqa: E402
import logging  # noqa: E402
logging.disable(logging.CRITICAL)
try:
    from loguru import logger
    logger.remove()
except ImportError:
    pass
a = APK(FINAL)
print("  package=%s version=%s minSdk=%s targetSdk=%s" % (
    a.get_package(), a.get_androidversion_name(),
    a.get_min_sdk_version(), a.get_target_sdk_version()))
chk("identidade preservada",
    a.get_package() == "br.com.vitraplayer"
    and a.get_androidversion_name() == "3.0.4"
    and str(a.get_target_sdk_version()) == "34")
chk("307 entradas, ordem preservada", z.namelist() == o.namelist() and len(z.namelist()) == 307)
changed = sorted(n for n in o.namelist() if o.read(n) != z.read(n))
chk("apenas 5 entradas mudaram", changed == sorted([
    "assets/index.html", "assets/primeon-player.html",
    "META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"]))
for n in ["AndroidManifest.xml", "resources.arsc", "classes.dex",
          "classes2.dex", "classes3.dex"]:
    chk("%s byte-identico" % n, o.read(n) == z.read(n))
chk("assets standalone == assets dentro do APK",
    z.read("assets/index.html") == open(STANDALONE + "/index.html", "rb").read()
    and z.read("assets/primeon-player.html") == open(STANDALONE + "/primeon-player.html", "rb").read())
chk("CSS do primePage == CSS do player standalone",
    emb[emb.find("<style>"):emb.find("</style>")] == pl[pl.find("<style>"):pl.find("</style>")])

print("\n=== RESULTADO ===")
if fails:
    print("FALHAS: %d" % len(fails))
    for f in fails:
        print("  - " + f)
    raise SystemExit(1)
print("TODOS OS CRITERIOS DE ACEITACAO: OK")
