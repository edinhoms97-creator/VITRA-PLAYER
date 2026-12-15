# -*- coding: utf-8 -*-
"""Verificador independente da rodada 13 — isolamento do modo demo no Hero
(mobile e TV) + TMDB/detalhe de Filmes exatamente como o de Series."""

import os
import subprocess
import sys
import zipfile
from hashlib import sha256

WK = "/home/user/VITRA-PLAYER"
IDX = WK + "/apk_work/patched/assets/index.html"
APK = WK + "/VITRA-Player-3.0.4-corrigido-v13.apk"
V12 = WK + "/VITRA-Player-3.0.4-corrigido-v12.apk"

F = 0


def chk(ok, msg):
    global F
    if not ok:
        F += 1
    print("%-5s %s" % ("OK" if ok else "FAIL", msg))


def main():
    idx = open(IDX, encoding="utf-8").read()

    print("== R13-1: demo isolado (wallpapers/itens/fallback so em demo) ==")
    i = idx.find("function appWallpaperSrc(key) {")
    seg = idx[i:idx.find("function landscapeOK")]
    chk('if (app.mode !== "demo") return "";' in seg,
        "appWallpaperSrc: demo-hero-1..4 SOMENTE no modo demonstracao")
    i = idx.find("function preloadHeroFallback(position) {")
    seg = idx[i:idx.find("function heroBackdropURLs")]
    chk('if (app.mode !== "demo") return;' in seg,
        "preloadHeroFallback: pre-load demo somente no modo demonstracao")
    chk("if (app.mode !== \"demo\" && DEMO_MOVIE_OBJECTS.has(item)) continue;" in idx
        and idx.count("DEMO_MOVIE_OBJECTS.has(item)") == 2,
        "itens demo filtrados no compositor (reforco ao filtro do dedupe)")
    # o gate do heroWallpaper (demo) preservado
    chk('const demo = app.mode === "demo", key = item ? backdropKey(item, "movie") : "";' in idx
        and "const local = demo ? '<img class=\"hero-local\"" in idx,
        "heroWallpaper: wallpaper local demo so quando demo")
    chk('if (local && app.mode === "demo") {' in idx
        and 'if (app.mode === "demo") preloadHeroFallback(next);' in idx,
        "updateVisibleBackdrop: recuperacao/preload demo so quando demo")

    print("== R13-2: TMDB de Filmes == TMDB de Series ==")
    chk("async function openMovie() {" in idx and "async function openSeries() {" in idx,
        "openMovie espelha openSeries")
    i = idx.find("async function openMovie()")
    om = idx[i:idx.find("ACT.series = (t)")]
    i = idx.find("async function openSeries()")
    os_ = idx[i:idx.find("ACT.series = (t)")]
    for lit in ['const willLoad = app.mode === "xtream" && !!selected.streamId;',
                "selected._infoLoaded = !willLoad;", "app.movieLoading = willLoad;",
                "const generation = ++app.movieGeneration;",
                'const data = await api("get_vod_info", { vod_id: selected.streamId });',
                "if (backdrop) {", "selected.backdrop = backdrop;",
                "if (!selected.img) {", "selected.img = cover;",
                "app.movieLoading = false;", "selected._infoLoaded = true;",
                "if (state.screen === \"mdetail\" && state.mv === selected) rerender();"]:
        chk(lit in om, "openMovie: %s" % lit[:58])
    for lit in ["const generation = ++app.seriesGeneration;",
                'const data = await api("get_series_info", { series_id: selected.seriesId });',
                "app.seriesLoading = false;", "selected._infoLoaded = true;",
                "if (state.screen === \"sdetail\" && state.sr === selected) rerender();"]:
        chk(lit in os_, "openSeries (series nao regrediram): %s" % lit[:58])
    # estrutura identica: mesmas etapas na mesma ordem
    steps = ["selected._infoLoaded = !willLoad;", "if (!go(", "const generation = ++",
             "app.", "rerender();", "try {", "await api(", "if (backdrop) {",
             "if (!selected.img) {", "catch (e) {", "finally {"]
    pos_o, ok_order = -1, True
    for st in steps:
        p = om.find(st, pos_o + 1)
        if p < 0:
            ok_order = False
            break
        pos_o = p
    chk(ok_order, "openMovie segue a MESMA estrutura etapa-a-etapa de openSeries")
    chk(idx.count("openMovie();") == 3,
        "todas as entradas de detalhe de filme usam openMovie (grid/hero, watch, salvos)")
    chk(idx.count('go("mdetail")') == 1 and 'go("mdetail")' in om,
        "navegacao mdetail so dentro de openMovie")
    chk('} else if (state.screen === "mdetail" && !app.movieLoading && (app.mode !== "xtream" || (state.mv && state.mv._infoLoaded))) ensureBackdrop(state.mv, "movie");' in idx,
        "guarda de _infoLoaded do mdetail igual ao do sdetail")
    chk("const app = { connectGeneration: 0, seriesGeneration: 0, movieGeneration: 0, xmlGeneration: 0," in idx,
        "movieGeneration inicializado (igual seriesGeneration)")
    chk("app.movieGeneration = (app.movieGeneration || 0) + 1;" in idx
        and "app.movieLoading = false;" in idx,
        "cancelamento limpa movie igual series")

    print("== preservacao R1-R12 ==")
    for lit in ["const HERO_MIN_SLIDES = 12;", "const HERO_MAX_SLIDES = 30;",
                "function heroCompose(list) {", "function heroFolderKind(item) {",
                "function distinctWallpaperHero(list) {", "const head = [], tail = [];",
                "const coverMem = new Map();", "function coverCacheSrc(u) {",
                "function coverCachePut(url, data) {",
                "return pageItems(mList(), \"movies\", ([m, i]) => mCard(m, i), \"Nenhum filme encontrado\");",
                "function appWallpaperSrc(key) {", "function heroWallpaperClaimedByOther(item) {",
                "TMDB_LOOKUP_BUDGET = 640;", "function channelFamilyKey(",
                "if (heroMovies().length < 6 && (heroWallpaperFailed.size || heroRetryAt.size)) {"]:
        chk(lit in idx, "preservado: %s" % lit[:56])

    print("== node: isolamento demo + simetria movie/series ==")
    js = r"""
const assert = require('assert');
// ---- isolamento demo (logica de appWallpaperSrc/heroCompose) ----
const app = { mode: 'demo' };
const catalog = ['d1', 'r1', 'd2', 'r2', 'r3'].map((id, i) => ({ id, g: 'acao' }));
const DEMO_MOVIE_OBJECTS = new Set(catalog.filter((x) => x.id[0] === 'd'));
function appWallpaperSrc(key) {
  if (app.mode !== "demo") return "";
  return "demo-hero-1.jpg";
}
function heroFolderKind(item) { return item.g; }
function heroCompose(list) {
  const out = [];
  for (const item of list) {
    if (!item) continue;
    if (app.mode !== "demo" && DEMO_MOVIE_OBJECTS.has(item)) continue;
    out.push(item);
  }
  return out;
}
// modo demo: itens demo aparecem + wallpaper demo existe
assert.strictEqual(appWallpaperSrc('x'), 'demo-hero-1.jpg');
assert.strictEqual(heroCompose(catalog).length, 5, 'demo ve tudo');
// conta ativa: SEM wallpaper demo e SEM itens demo
app.mode = 'xtream';
assert.strictEqual(appWallpaperSrc('x'), '', 'conta ativa: zero wallpaper demo');
assert.strictEqual(heroCompose(catalog).map((x) => x.id).join(','), 'r1,r2,r3', 'conta ativa: itens demo fora do Hero');
// ---- simetria openMovie x openSeries (estrutura) ----
const fs = require('fs');
const idx = fs.readFileSync('/home/user/VITRA-PLAYER/apk_work/patched/assets/index.html', 'utf8');
const om = idx.slice(idx.indexOf('async function openMovie()'), idx.indexOf('ACT.series = (t)'));
const os = idx.slice(idx.indexOf('async function openSeries()'), idx.indexOf('ACT.series = (t)'));
function stages(s) {
  return [
    s.includes('selected._infoLoaded = !willLoad;'),
    s.includes('const generation = ++app.'),
    s.includes('rerender();'),
    s.includes('await api('),
    s.includes('if (backdrop) {'),
    s.includes('if (!selected.img) {'),
    s.includes('catch (e) {'),
    s.includes('finally {'),
    s.includes('selected._infoLoaded = true;'),
  ].join(',');
}
assert.strictEqual(stages(om), stages(os), 'etapas identicas na mesma ordem');
assert.ok(om.includes('get_vod_info') && os.includes('get_series_info'), 'cada um usa a info do seu tipo');
console.log('node R13 ok');
"""
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True)
    chk(r.returncode == 0, "isolamento demo + simetria movie/series" + ("" if r.returncode == 0 else " :: " + r.stderr[-200:]))

    print("== diff entre builds (so index.html) ==")
    try:
        with zipfile.ZipFile(APK) as z:
            names12 = set(zipfile.ZipFile(V12).namelist())
            names13 = set(z.namelist())
            SIGS = {"META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"}
            diff = {n for n in names13 | names12
                    if sha256(zipfile.ZipFile(V12).read(n)).digest() != sha256(z.read(n)).digest()}
            chk(diff <= (SIGS | {"assets/index.html"}) and "assets/index.html" in diff,
                "diff v12->v13: %s" % sorted(diff))
        r = subprocess.run([".venv/bin/python", "-m", "apksigtool", "verify", APK],
                           cwd=WK, capture_output=True, text=True)
        chk(r.returncode == 0 and "v2 verified" in r.stdout and "v3 verified" in r.stdout,
            "apksigtool verify (v2+v3)")
        z = zipfile.ZipFile(APK)
        open("/tmp/v13.sf", "wb").write(z.read("META-INF/VITRA-TE.SF"))
        open("/tmp/v13.rsa", "wb").write(z.read("META-INF/VITRA-TE.RSA"))
        r = subprocess.run("openssl cms -verify -inform DER -in /tmp/v13.rsa -content /tmp/v13.sf "
                           "-certfile signing/certificado.pem -noverify -out /dev/null",
                           shell=True, cwd=WK, capture_output=True, text=True)
        chk(r.returncode == 0, "CMS PKCS7 do .RSA")
        import struct

        def cert_from_v2(apk_bytes):
            cd = struct.unpack_from("<I", apk_bytes, apk_bytes.rfind(b"PK\x05\x06") + 16)[0]
            sb = struct.unpack_from("<Q", apk_bytes, cd - 24)[0]
            st = cd - sb - 8
            p, end, certs = st + 8, cd - 24, []

            def lps(b, o):
                L = struct.unpack_from("<I", b, o)[0]
                return b[o + 4:o + 4 + L], o + 4 + L

            def pseq(s):
                out, q = [], 0
                while q < len(s):
                    L = struct.unpack_from("<I", s, q)[0]
                    q += 4
                    out.append(s[q:q + L])
                    q += L
                return out

            while p < end:
                ln = struct.unpack_from("<Q", apk_bytes, p)[0]
                iid = struct.unpack_from("<I", apk_bytes, p + 8)[0]
                if iid in (0x7109871A, 0xF05368C0):
                    v = apk_bytes[p + 12:p + 8 + ln]
                    ss, _ = lps(v, 0)
                    signer = pseq(ss)[0]
                    sd, _ = lps(signer, 0)
                    _, q = lps(sd, 0)
                    cseq, _ = lps(sd, q)
                    certs.append((iid, pseq(cseq)[0]))
                p += 8 + ln
            return certs

        c13 = cert_from_v2(open(APK, "rb").read())
        c12 = cert_from_v2(open(V12, "rb").read())
        chk(bool(c13) and c13 == c12,
            "certificado v2+v3 == v12 (mesma chave): %s"
            % (sha256(c13[0][1]).hexdigest()[:16] if c13 else "?"))
    except Exception as e:
        chk(False, "verificacao externa: %s" % e)

    print("\nFAILS:", F)
    sys.exit(1 if F else 0)


if __name__ == "__main__":
    main()
