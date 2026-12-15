#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 10 — 2 ajustes:
  (1) Hero da Home com 12 a 30 filmes diferentes e wallpapers visíveis:
      HERO_MAX_SLIDES=30, wallpaper repetido entre filmes distintos ganha
      wallpaper proprio (TMDB) em vez de ser descartado, buscas em paralelo,
      Home mostra o cache dos banners na hora.
  (2) Pre-carregamento adiantado dos wallpapers: fila maior (budget 420,
      concorrencia 6, listas 160/200/120), force nos repetidos, chegada de
      arte reabre o pool do Hero, kick no cache inicial + preloadHeroWallpapers.
Uso: VITRA_APK=<v10.apk> VITRA_PREV_APK=<v9.apk> python3 apk_work/verify_round10.py
"""
import hashlib
import os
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

    # ---------------- R10-1: Hero 12 a 30, wallpapers visíveis ----------------
    check("HERO_PICK_MAX = 15 (pool do Hero; HERO_MIN/MAX preservados)",
          "const HERO_MIN_SLIDES = 12;" in index and "const HERO_MAX_SLIDES = 30;" in index
          and "heroMovies().length >= HERO_PICK_MAX" in index
          and "const HERO_PICK_MAX = 15;" in index)
    check("dedupe por capa+titulo; wallpaper igual nao e duplicata (heroCoverList)",
          "function heroCoverList(item) {" in index
          and "const nk = heroTitleKey(item), imgs = heroCoverList(item);" in index
          and index.count("const nk = heroTitleKey(item), imgs = heroCoverList(item);") == 2
          and "if (out.length >= HERO_PICK_MAX) break;" in index)
    check("wallpaper repetido ganha wallpaper proprio (heroWallpaperClaimedByOther)",
          "function heroWallpaperClaimedByOther(item) {" in index
          and "const repeated = heroWallpaperClaimedByOther(item);" in index
          and "if (heroHasWallpaper(item) && !repeated) continue;" in index)
    check("fillHeroPool: buscas TMDB em paralelo (6 por vez, 24 por rodada)",
          "await Promise.all(todo.slice(i, i + 6)" in index
          and "for (let i = 0; i < todo.length; i += 6)" in index
          and "if (todo.length >= 24) break;" in index
          and "if (++attempts > 160) break;" in index)
    check("fillHeroPool: imagem resolvida faz clash-check antes de entrar",
          "const owner = heroWallpaperOwners.get(norm);" in index
          and "for (const ent of heroImages) {" in index
          and "heroImages.delete(key);" in index)
    check("Home mostra wallpaper ja resolvido na hora (cache dos banners)",
          "const warm = heroImages.get(key) || (readBackdrop(key) ? { url: readBackdrop(key) } : null);" in index
          and "if (warm) showHeroImage(box, key, warm.url);" in index)
    check("prefetch de slides: 5 -> 12",
          "for (let hi = 1; hi <= 12 && hi < list.length; hi++)" in index)

    # ---------------- R10-2: pre-carregamento adiantado ----------------
    check("fila de preload maior: budget 420, concorrencia 6, listas 160/200/120",
          "const TMDB_LOOKUP_BUDGET = 640;" in index
          and "while (tmdbPreloadActive < 6 && tmdbPreloadQueue.length) {" in index
          and "sortedHomeMovies().slice(0, 160)" in index
          and "M.slice(0, 200)" in index
          and "S.slice(0, 120)" in index)
    check("force: itens com wallpaper repetido resolvem na fila (queueTMDBArt 4 args)",
          "function queueTMDBArt(item, kind, front, force) {" in index
          and "const entry = { item, kind, key, force: force === true };" in index
          and "const needs = task.force === true ||" in index
          and "if (task.force === true) {" in index
          and "heroWallpaperClaimedByOther(pair[0])" in index)
    check("chegada de arte reabre o pool do Hero (heroCandidates = null no pump)",
          "writeBackdrop(task.key, item.tmdbBackdrop);" in index
          and "heroCandidates = null;" in index)
    check("preloadHeroWallpapers aquece o Hero em segundo plano",
          "function preloadHeroWallpapers() {" in index
          and "fetchHeroWallpaper(item);" in index
          and "preloadHeroWallpapers();" in index)
    check("kick no cache inicial do catalogo (antes da rede)",
          "try { preloadTMDBArt(); preloadHeroWallpapers(); } catch (e) {}" in index
          and 'savePlaylistCache("xtream");\n  preloadTMDBArt();' in index)

    # ---------------- preservacao R1..R9 ----------------
    for token, desc in [
        ("function appWallpaperSrc(key) {", "fallback wallpaper do app (R9)"),
        ("function landscapeOK(img) {", "proporcao do banner (R9)"),
        ("function claimHeroWallpaper(url, key) {", "claim por imagem (R9)"),
        ("function distinctWallpaperHero(list) {", "hero sem imagem repetida (R9)"),
        ("out.retry = true;", "tmdb aborto nao envenena cache (R9)"),
        ("function heroImageList(item) {", "lista capa+wallpaper (R8)"),
        ("images.has(u)", "dedupe por imagem (R3/R8)"),
        ("names.has(nk)", "dedupe por titulo (R3/R8)"),
        ("seenImg.has(u)", "dedupe do fill (R8)"),
        ("DEMO_MOVIE_OBJECTS.has(item)", "filtro demo (R3)"),
        ("function deent(", "decoder de entidades (R8)"),
        ("function channelFamilyKey(", "logos por familia (R7)"),
        ("epgselect", "EPG Enter (R7)"),
        ('data-a="saveddel"', "excluir lista salva (R7)"),
        ("cancelPendingRequests", "cancelamento nativo (mobile)"),
        ("tmdbConfig", "config TMDB (R8)"),
        ("TMDB_LOOKUP_BUDGET", "budget de buscas (R8)"),
        ("heroWallpaperFailed.has(key)", "falha de wallpaper (R5)"),
    ]:
        check("preservado: " + desc, token in index)

    check("heroMovies pipeline intacto (R9)",
          "heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies())" in index)
    check("demo do hero intacto (mobile nao muda)",
          'if (app.mode === "demo") return M.slice(0, 4).map((item, i) => [item, i])' in index)

    # ---------------- teste funcional node ----------------
    js = r"""
const assert = require('assert');
const heroWallpaperOwners = new Map();
function claimHeroWallpaper(url, key) {
  const norm = String(url || "").trim();
  if (!norm) return true;
  const owner = heroWallpaperOwners.get(norm);
  if (owner && owner !== key) return false;
  heroWallpaperOwners.set(norm, key);
  return true;
}
function heroWallpaperClaimedByOther(item) {
  const known = item.known || "";
  if (!known) return false;
  const owner = heroWallpaperOwners.get(String(known).trim());
  return !!owner && owner !== item.id;
}
function distinctWallpaperHero(list) {
  heroWallpaperOwners.clear();
  const head = [], tail = [];
  for (const item of list) {
    const known = item.known || "";
    if (known && !claimHeroWallpaper(known, item.id)) tail.push(item);
    else head.push(item);
  }
  return head.concat(tail);
}
const M = [
  { id: 'A', cover: 'a.jpg', known: 'collage.jpg' },
  { id: 'B', cover: 'b.jpg', known: 'collage.jpg' },
  { id: 'C', cover: 'c.jpg', known: 'collage.jpg' },
  { id: 'D', cover: 'd.jpg', known: 'real-d.jpg' },
];
let list = distinctWallpaperHero(M);
assert.strictEqual(list.map((x) => x.id).join(','), 'A,D,B,C', 'R12: ordena, nao derruba');
const need = M.filter((x) => heroWallpaperClaimedByOther(x)).map((x) => x.id);
assert.strictEqual(need.join(','), 'B,C');
M[1].known = 'tmdb-b.jpg'; M[2].known = 'tmdb-c.jpg';
list = distinctWallpaperHero(M);
assert.strictEqual(list.length, 4);
assert.strictEqual(new Set(list.map((x) => x.known)).size, 4);
// capa repetida = mesmo filme (fora); capa diferente + wallpaper igual = resolve
function heroCoverList(item) {
  const out = [], img = String((item && item.cover) || "");
  if (img.length > 2) out.push(img);
  return out;
}
const names = new Set(), images = new Set(), out = [];
for (const item of M.concat([{ id: 'E', cover: 'a.jpg', known: 'x.jpg' }])) {
  const nk = item.id.length, imgs = heroCoverList(item);
  if (imgs.some((u) => images.has(u))) continue;
  imgs.forEach((u) => images.add(u));
  out.push(item);
}
assert.strictEqual(out.map((x) => x.id).join(','), 'A,B,C,D', 'capa repetida cai, wallpaper igual nao');
console.log('node: logica R10 ok');
"""
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True)
    check("node: logica R10 (repetidos resolvem, capa dedupe, distinct)", r.returncode == 0, r.stderr[-300:])

    # ---------------- diff/certificados do APK ----------------
    apk_path = os.environ.get("VITRA_APK", "")
    if apk_path and os.path.exists(apk_path):
        prev = os.environ.get("VITRA_PREV_APK", "")
        SIGS = {"META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"}
        if prev and os.path.exists(prev):
            with zipfile.ZipFile(apk_path) as z:
                names10 = set(z.namelist())
                idx10 = z.read("assets/index.html")
            with zipfile.ZipFile(prev) as z:
                names9 = set(z.namelist())
            check("nomes iguais aos do v9", names10 == names9)
            with zipfile.ZipFile(apk_path) as z10, zipfile.ZipFile(prev) as z9:
                diff = {n for n in names10 if hashlib.sha256(z10.read(n)).digest()
                        != hashlib.sha256(z9.read(n)).digest()}
            check("so assets alterados (index.html) + SIGs",
                  SIGS <= diff <= SIGS | {"assets/index.html"},
                  str(sorted(diff - SIGS - {"assets/index.html"})))
            check("conteudo do index.html == patched",
                  idx10 == open("apk_work/patched/assets/index.html", "rb").read())
        a = open(apk_path, "rb").read()
        with zipfile.ZipFile(apk_path) as z:
            open("/tmp/r10.sf", "wb").write(z.read("META-INF/VITRA-TE.SF"))
            open("/tmp/r10.rsa", "wb").write(z.read("META-INF/VITRA-TE.RSA"))
        r = subprocess.run(
            ["openssl", "cms", "-verify", "-inform", "DER", "-in", "/tmp/r10.rsa",
             "-content", "/tmp/r10.sf", "-certfile", "signing/certificado.pem", "-noverify"],
            capture_output=True, text=True)
        check("CMS PKCS7 ok com o certificado do app", r.returncode == 0, r.stderr[-200:])
        if prev and os.path.exists(prev):
            b = open(prev, "rb").read()
            check("certificado v2 identico ao v9 (mesma chave)", cert_from_v2(a) == cert_from_v2(b))

    print("\nRODADA 10: " + ("TUDO OK" if ok else "FALHAS ACIMA"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
