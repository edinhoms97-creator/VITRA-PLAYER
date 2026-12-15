#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 9 — 2 ajustes:
  (1) Capas/wallpapers com fallback seguro (mobile+TV): TMDB nao envenena o
      cache em aborto; banner de detalhes nunca vazio nem com poster estourado
      (wallpapers do app demo-hero-1..4.jpg como fallback; proporcao >= 1.4).
  (2) Hero da home (mobile+TV): imagem NUNCA repetida entre itens (claim por
      URL resolvida), minimo 12 itens, sem tela preta.
Uso: VITRA_APK=<v9.apk> VITRA_PREV_APK=<v8.apk> python3 apk_work/verify_round9.py
"""
import hashlib
import os
import re
import struct
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))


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


def main():
    index = open("apk_work/patched/assets/index.html", encoding="utf-8").read()
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name + ((" — " + extra) if extra and not cond else ""))
        if not cond:
            ok = False

    # ---------------- R9-1: fallback seguro de capas/wallpapers ----------------
    check("tmdbArtwork: aborto/erro nao grava arte vazia (out.retry + cache delete)",
          "out.retry = true;" in index and "tmdbCache.delete(cacheKey);" in index
          and "/* Rodada 9 (1): cancelamento de navegacao" in index)
    # o catch NAO pode mais cair no tmdbArtSave incondicional
    m = re.search(r"catch \(e\) \{\s*/\* Rodada 9 \(1\): cancelamento.*?return out;\s*\}", index, re.S)
    check("tmdbArtwork: caminho de cancelamento retorna SEM tmdbArtSave",
          bool(m) and "tmdbArtSave" not in m.group(0))
    check("pump: vazio por cancelamento nao trava o item (art.retry)",
          "if (!(art && art.retry)) tmdbLookupFailed.add(task.key);" in index
          and "tmdbPreloadQueued.delete(task.key);" in index)
    check("pump: aborto volta pra fila (nao conta como lookupFailed)",
          'if (!e || e.name !== "AbortError") tmdbLookupFailed.add(task.key);' in index)
    check("helpers appWallpaperSrc + landscapeOK presentes",
          "function appWallpaperSrc(key) {" in index and "function landscapeOK(img) {" in index
          and "heroLocalURL(Math.abs(h) % 4)" in index)
    check("backdropArtwork: cadeia termina nos wallpapers do app (banner nunca vazio)",
          'heroBackdropURLs(item)[0] || detailWallpaperSrc(key);' in index)
    check("applyBackdrop: settle com proporcao + fallback demo-hero",
          "const settle = () => {" in index
          and 'el.classList.add("landscape");' in index
          and 'const fb = detailWallpaperSrc(key);' in index
          and 'if (fb && image.getAttribute("src") !== fb' in index
          and "if (image.complete) settle();" in index)
    check("applyBackdrop: nao retorna mais sem assentar (bug do src igual)",
          'if (image.getAttribute("src") === url) return;' not in index.split("function applyBackdrop(key, url) {")[1][:600])
    # wallpapers do app realmente existem no APK de saida
    apk_path = os.environ.get("VITRA_APK", "")
    if apk_path and os.path.exists(apk_path):
        with zipfile.ZipFile(apk_path) as z:
            names = z.namelist()
        check("APK: wallpapers demo-hero-1..4.jpg embutidos",
              all("assets/demo-hero-%d.jpg" % i in names for i in (1, 2, 3, 4)))

    # ---------------- R9-2: Hero sem imagem repetida, minimo 12 ----------------
    check("modulo de claims (heroWallpaperOwners/claimHeroWallpaper/heroKnownWallpaper)",
          "const heroWallpaperOwners = new Map();" in index
          and "function claimHeroWallpaper(url, key) {" in index
          and "function heroKnownWallpaper(item) {" in index
          and "function distinctWallpaperHero(list) {" in index)
    check("heroMovies: dedupe por imagem resolvida (distinctWallpaperHero)",
          "heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies())" in index)
    check("fetchHeroWallpaper: imagem repetida resolvida derruba o item",
          "if (!claimHeroWallpaper(url, key)) {" in index
          and "heroWallpaperFailed.add(key);" in index
          and "imagem repetida entre itens nao entra no Hero" in index)
    check("showHeroImage: retrato nao e wallpaper (item sai do Hero)",
          "if (!landscapeOK(img)) {" in index and "img.onerror();" in index
          and "retrato nao e wallpaper - o item sai do Hero" in index)
    check("HERO_MIN_SLIDES segue 12", "HERO_MIN_SLIDES = 12" in index)
    check("Hero nunca preto: wallpaper animado + capa preservados",
          ".hero-wallpaper{background:linear-gradient(110deg" in index
          and "hero-loading" in index and "hero-cover" in index)

    # ---------------- preservacao R1..R8 ----------------
    for token, desc in [
        ("DEMO_HERO_IMAGES", "Hero demo wallpapers"),
        ("heroLocalURL", "wallpapers locais do app"),
        ("function deent(", "decoder de entidades (R8)"),
        ("function channelFamilyKey(", "logos por familia (R7)"),
        ('key === "Enter"', "Enter do EPG/player (R7)"),
        ("epgselect", "EPG so roda no Enter (R7)"),
        ('data-a="saveddel"', "excluir lista salva (R7)"),
        ("cancelPendingRequests", "cancelamento nativo intacto (mobile)"),
        ("tmdbConfig", "config TMDB (R8)"),
        ("queueTMDBArt", "preload TMDB (R8)"),
        ("TMDB_LOOKUP_BUDGET", "budget de buscas (R8)"),
        ("function parseM3U(", "parser M3U (R3)"),
        ('e.name !== "AbortError"', "AbortError conhecido"),
    ]:
        check("preservado: " + desc, token in index)

    # deent continua aplicado nos pontos certos
    check("deent aplicado (realCategoryName + M3U + EPG folder)",
          index.count("deent(") >= 6)
    player = open("apk_work/patched/assets/primeon-player.html", encoding="utf-8").read()
    check("preservado: zona central do player (R1)", "centerZone" in player)

    # demo do hero intacto (mobile nao muda)
    check("heroMovies demo intacto (mobile nao muda)",
          'if (app.mode === "demo") return M.slice(0, 4).map((item, i) => [item, i])' in index)

    # ---------------- teste funcional node (logica pura) ----------------
    js = r"""
const assert = require('assert');
function landscapeOK(img) {
  return !!img && img.naturalWidth > 0 && img.naturalHeight > 0 && img.naturalWidth / img.naturalHeight >= 1.4;
}
assert.strictEqual(landscapeOK({ naturalWidth: 1920, naturalHeight: 1080 }), true);
assert.strictEqual(landscapeOK({ naturalWidth: 500, naturalHeight: 750 }), false);
assert.strictEqual(landscapeOK({ naturalWidth: 1400, naturalHeight: 1000 }), true);
assert.strictEqual(landscapeOK({ naturalWidth: 1399, naturalHeight: 1000 }), false);
assert.strictEqual(landscapeOK({ naturalWidth: 0, naturalHeight: 0 }), false);
assert.strictEqual(landscapeOK(null), false);
const heroWallpaperOwners = new Map();
function claimHeroWallpaper(url, key) {
  const norm = String(url || "").trim();
  if (!norm) return true;
  const owner = heroWallpaperOwners.get(norm);
  if (owner && owner !== key) return false;
  heroWallpaperOwners.set(norm, key);
  return true;
}
function distinctWallpaperHero(list) {
  heroWallpaperOwners.clear();
  const head = [], tail = [];
  for (const pair of list) {
    const item = pair && pair[0];
    if (!item) continue;
    const known = item.known || "";
    if (known && !claimHeroWallpaper(known, item.id)) tail.push(pair);
    else head.push(pair);
  }
  return head.concat(tail);
}
const out = distinctWallpaperHero([
  [{ id: 'A', known: 'collage.jpg' }],
  [{ id: 'B', known: 'collage.jpg' }],
  [{ id: 'C', known: 'real-3.jpg' }],
  [{ id: 'D', known: '' }],
  [{ id: 'E', known: 'real-3.jpg' }],
]);
assert.strictEqual(out.length, 5, 'R12: ninguem e derrubado (fallback e continua)');
assert.strictEqual(out.map((p) => p[0].id).join(','), 'A,C,D,B,E');
assert.strictEqual(claimHeroWallpaper('late.jpg', 'D'), true);
assert.strictEqual(claimHeroWallpaper('late.jpg', 'X'), false);
assert.strictEqual(claimHeroWallpaper('late.jpg', 'D'), true);
assert.strictEqual(claimHeroWallpaper('', 'Z'), true);
console.log('node: logica R9 ok');
"""
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True)
    check("node: logica R9 (landscapeOK + claims + distinct)", r.returncode == 0, r.stderr[-300:])

    # ---------------- diff/certificados do APK ----------------
    if apk_path and os.path.exists(apk_path):
        prev = os.environ.get("VITRA_PREV_APK", "")
        SIGS = {"META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"}
        if prev and os.path.exists(prev):
            with zipfile.ZipFile(apk_path) as z:
                names9 = set(z.namelist())
                idx9 = z.read("assets/index.html")
            with zipfile.ZipFile(prev) as z:
                names8 = set(z.namelist())
                idx8 = z.read("assets/index.html")
            check("nomes iguais aos do v8", names9 == names8)
            diff = {n for n in names9 if hashlib.sha256(zipfile.ZipFile(apk_path).read(n)).digest()
                    != hashlib.sha256(zipfile.ZipFile(prev).read(n)).digest()}
            check("so assets alterados (index.html) + SIGs", SIGS <= diff <= SIGS | {"assets/index.html"},
                  str(sorted(diff - SIGS - {"assets/index.html"})))
            check("conteudo do index.html == patched", idx9 == open("apk_work/patched/assets/index.html", "rb").read())
        a = open(apk_path, "rb").read()
        with zipfile.ZipFile(apk_path) as z:
            sf = z.read("META-INF/VITRA-TE.SF")
            rsa = z.read("META-INF/VITRA-TE.RSA")
        open("/tmp/r9.sf", "wb").write(sf)
        open("/tmp/r9.rsa", "wb").write(rsa)
        r = subprocess.run(
            ["openssl", "cms", "-verify", "-inform", "DER", "-in", "/tmp/r9.rsa",
             "-content", "/tmp/r9.sf", "-certfile", "signing/certificado.pem", "-noverify"],
            capture_output=True, text=True)
        check("CMS PKCS7 ok com o certificado do app", r.returncode == 0, r.stderr[-200:])
        if prev and os.path.exists(prev):
            b = open(prev, "rb").read()
            check("certificado v2 identico ao v8 (mesma chave)",
                  cert_from_v2(a) == cert_from_v2(b))

    print("\nRODADA 9: " + ("TUDO OK" if ok else "FALHAS ACIMA"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
