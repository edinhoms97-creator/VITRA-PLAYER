# -*- coding: utf-8 -*-
"""Verificador da Rodada 16 — VITRA-PLAYER.

R16-1: Hero de Filmes no padrão do Hero de Séries — saída antecipada nunca
       bloqueia a carga; fallback nunca zera a imagem; banner provisório x
       final regrado pelo TMDB (como nas séries).
R16-2: seleção com o controle adaptada ao formato do botão — anel em
       box-shadow (segue o border-radius); nenhum outline retangular.
"""
import base64
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "apk_work", "patched", "assets", "index.html")
PLAYER = os.path.join(ROOT, "apk_work", "patched", "assets", "primeon-player.html")

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


s = open(INDEX, encoding="utf-8").read()
p = open(PLAYER, encoding="utf-8").read()

print("== R16-1: Hero de Filmes = padrão do Hero de Séries ==")
check("openMovie espelho de openSeries (R13 preservado)",
      "async function openMovie() {" in s and "async function openSeries() {" in s
      and "const generation = ++app.movieGeneration;" in s)
check("entrada grade/Hero -> openMovie", "  movie(t) {\n    state.mv = M[+t.dataset.v];\n    openMovie();\n  }," in s)
check("saidas antecipadas liberam _infoLoaded (2x)",
      s.count("    selected._infoLoaded = true;\n    return;\n  }") == 2)
check("guarda _infoLoaded do mdetail presente",
      'state.screen === "mdetail" && !app.movieLoading && (app.mode !== "xtream" || (state.mv && state.mv._infoLoaded))' in s)
check("fallback do settle nunca zera a imagem (src=\"\")",
      'if ((image.getAttribute("src") || "").indexOf("demo-hero-") < 0) image.src = appWallpaperSrc(key);' not in s
      and 'if (fb && image.getAttribute("src") !== fb && (image.getAttribute("src") || "").indexOf("demo-hero-") < 0) image.src = fb;' in s)
check("provisorio x final regrado pelo TMDB",
      "item.backdropFinal = tmdbConfirmed || !tmdbRetry;" in s and "if (tmdb.retry) tmdbRetry = true;" in s)

print("== R16-2: seleção com o formato do botão ==")
check("splash: anel em box-shadow (pílula)", "#launch-splash button:focus{outline:none;box-shadow:" in s)
check("nenhum outline retangular sobra no app", s.count("outline:2px solid") == 0)
check("foco global sem outline + anel que segue o raio",
      "[data-f]:focus{z-index:6;outline:none;box-shadow:0 0 0 2px #fff" in s)
check("grades/dock com anel interno que segue o raio",
      ".six-grid [data-f]:focus,.detail-hscroll [data-f]:focus{transform:none;outline:none;box-shadow:inset 0 0 0 2px #FFFFFF" in s)

print("== estável preservado ==")
check("Hero da Home 30 itens", "const HERO_PICK_MAX = 30;" in s and "Rodada 15 (2): Hero da Home" in s)
check("EPG 3 dias", "days=3" in s)
check("boot blindado", "cache corrompido/incompleto nunca derruba o boot" in s)
check("foco do episodio na capa", ".ep[data-f]:focus .eth" in s)
try:
    emb = base64.b64decode(re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', s).group(1)).decode("utf8")
except Exception:  # noqa: BLE001
    emb = ""
check("player: ponte (14-6)", "Rodada 14 (6)" in p and "Rodada 14 (6)" in emb)
check("player: retentativa (14-7)", "__vitraWatchdog" in p and "__vitraWatchdog" in emb)

print("== node: provisório x final (tabela-verdade) ==")
JS = r"""
const assert = (c, m) => { if (!c) { console.error("FAIL " + m); process.exit(1); } };
function finalize(tmdbConfirmed, tmdbRetry) { return tmdbConfirmed || !tmdbRetry; }
assert(finalize(true, false) === true, "TMDB confirmou -> final");
assert(finalize(true, true) === true, "TMDB confirmou (mesmo com retry anterior) -> final");
assert(finalize(false, false) === true, "TMDB nao tem arte -> final (sem loop)");
assert(finalize(false, true) === false, "TMDB falhou (retry) -> provisorio (reabre busca)");
console.log("OK provisorio x final");
"""
r = subprocess.run(["node", "-e", JS], capture_output=True, text=True, cwd=ROOT)
sys.stdout.write((r.stdout or "") + (r.stderr or ""))
check("node: provisório x final", r.returncode == 0)

print("== APK R16 (se presente) ==")
APKS = [os.path.join(ROOT, n) for n in sorted(os.listdir(ROOT)) if n.endswith("-v16.apk")]
if APKS:
    apk = APKS[-1]
    try:
        with zipfile.ZipFile(apk) as z:
            names = z.namelist()
            idx = z.read("assets/index.html").decode("utf-8", "replace")
        check("v16: R16 dentro do APK",
              "Rodada 16 (1)" in idx and "#launch-splash button:focus{outline:none" in idx)
        check("v16: assets chaveados", "assets/index.html" in names and "assets/primeon-player.html" in names)
    except Exception as e:  # noqa: BLE001
        check("v16: leitura do APK (%s)" % e, False)

print()
if fails:
    print("FAIL — itens:", len(fails))
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("OK — Rodada 16 verificada")
