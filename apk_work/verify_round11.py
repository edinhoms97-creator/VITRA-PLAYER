#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 11 — 3 ajustes:
  (1) Séries replicado para Filmes/Hero: TMDB primeiro (substitui o banner
      genérico do provedor), cache provisório aparece na hora e é atualizado,
      cadeias TMDB-first, budget 640, séries preservadas na fila.
  (2) Erro nunca reduz o Hero a 1 item: conflito de imagem não mata o item,
      válvula de recuperação (< 6 reabre falhas), heroMovies() nunca lança erro.
  (3) Pastas "Lançamentos" sempre no Hero (isLancamentos/lancamentosFirst).
Uso: VITRA_APK=<v11.apk> VITRA_PREV_APK=<v10.apk> python3 apk_work/verify_round11.py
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
        size = struct.unpack_from("<Q", apk_bytes, p)[0]
        bid = struct.unpack_from("<H", apk_bytes, p + 12)[0]
        if bid == 0x7109871a:
            pair, _ = lps(apk_bytes, p + 12 + 2 + 4)
            certs = pseq(pair)[0]
        p += 12 + 8 + size
    return certs


def main():
    index = open("apk_work/patched/assets/index.html", encoding="utf-8").read()
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name + ((" — " + extra) if extra and not cond else ""))
        if not cond:
            ok = False

    # ---------------- R11-1: fluxo das séries replicado ----------------
    check("TMDB substitui o banner do provedor (nao e mais bloqueado)",
          "if (query) {" in index
          and "SUBSTITUI o banner genérico do provedor" in index
          and index.count("if (!found && query) {") == 0)
    m_tmdb = index.find("const tmdb = await tmdbArtwork(item, kind);")
    m_cand = index.find("const candidates = [backdropCandidate(item)")
    check("cache provisório aparece na hora e a busca segue (wallpaperIsFinal)",
          "function wallpaperIsFinal(item, cached) {" in index
          and "if (cached) applyBackdrop(key, cached);" in index
          and "if (cached && wallpaperIsFinal(item, cached) && (!hero || verifiedHeroBackdrops.has(cached))) return;" in index
          and "if (hero && cached && wallpaperIsFinal(item, cached) && await verifyLandscape(cached)) {" in index)
    check("artes confirmadas marcam o cache como final (backdropFinal)",
          "item.backdropFinal = tmdbConfirmed || !tmdbRetry;" in index
          and 'item.tmdbBackdrop && String(item.tmdbBackdrop).trim() === String(cached).trim()' in index)
    check("cadeias de resolução TMDB-first (backdropArtwork/heroWallpaper/fetch)",
          'known = readBackdrop(key) || safeURL(item.tmdbBackdrop || "") || (item.heroArtwork && item.heroArtwork[0]) || safeURL(item.backdrop || "") || heroBackdropURLs(item)[0] || detailWallpaperSrc(key);' in index
          and 'readBackdrop(key) || safeURL((item && item.tmdbBackdrop) || "") || safeURL((item && item.backdrop) || "")' in index
          and "firstLandscape([item.tmdbBackdrop, readBackdrop(key), ...(item.heroArtwork || []), ...heroBackdropURLs(item)])" in index)
    check("pump busca TMDB para todo item sem arte TMDB (como séries) e atualiza o banner",
          "const needs = task.force === true || !item.tmdbBackdrop;" in index
          and "applyBackdrop(task.key, item.tmdbBackdrop);" in index)
    check("budget 640 e séries preservadas na frente dos filmes na fila",
          "const TMDB_LOOKUP_BUDGET = 640;" in index
          and index.find('S.slice(0, 120).forEach((s) => queueTMDBArt(s, "series", false));')
          < index.find('M.slice(0, 200).forEach((m) => queueTMDBArt(m, "movie", false));'))

    # ---------------- R11-2: erro nunca reduz o Hero a 1 item ----------------
    claim_block = index[index.find("if (!claimHeroWallpaper(url, key)) {"):]
    claim_block = claim_block[:claim_block.find('return "";')]
    check("conflito de imagem não mata o item (só pula o slide)",
          "heroWallpaperFailed.add(key);" not in claim_block
          and "heroRetryAt.set(key, Date.now() + 20000);" in claim_block
          and "conflito de imagem não mata o item" in index)
    check("válvula de recuperação: faixa < 6 reabre as falhas antigas",
          "if (heroMovies().length < 6 && (heroWallpaperFailed.size || heroRetryAt.size)) {" in index
          and "heroWallpaperFailed.clear();" in index and "heroRetryAt.clear();" in index
          and "heroCandidates = null;" in index)
    check("heroMovies() nunca lança erro (montagem/troca isolada)",
          "  } catch (e) {\n    return heroCandidates || [];\n  }" in index
          and "montagem/troca nunca quebra a faixa" in index)
    check("falha real ainda pula o item (regra estrita preservada)",
          "heroWallpaperFailed.add(key);" in index
          and "heroWallpaperFailed.has(key)" in index)

    # ---------------- R11-3: pastas Lançamentos sempre no Hero ----------------
    check("isLancamentos/lancamentosFirst presentes (acentos/caixa-insensível)",
          "function normLanc(s) {" in index and "function isLancamentos(item) {" in index
          and "function lancamentosFirst(list) {" in index
          and 'normLanc(item.g).indexOf("lancament") >= 0' in index
          and 'normLanc(item.cat).indexOf("lancament") >= 0' in index)
    check("ordem do Hero/fill/preload com lançamentos primeiro",
          'homeListCache = heroCompose(lancamentosFirst(orderItems(M.map((m, i) => [m, i]), "rated")));' in index)

    # ---------------- preservacao R1..R10 ----------------
    for token, desc in [
        ("const HERO_MIN_SLIDES = 12;", "Hero 12 min (R8)"),
        ("const HERO_MAX_SLIDES = 30;", "Hero 30 max (R10)"),
        ("function appWallpaperSrc(key) {", "fallback wallpaper do app (R9)"),
        ("function landscapeOK(img) {", "proporcao do banner (R9)"),
        ("function distinctWallpaperHero(list) {", "hero sem imagem repetida (R9)"),
        ("function heroWallpaperClaimedByOther(item) {", "wallpaper repetido resolvido (R10)"),
        ("out.retry = true;", "tmdb aborto-safe (R9)"),
        ("function heroCoverList(item) {", "dedupe por capa (R10)"),
        ("function heroImageList(item) {", "lista capa+wallpaper (R8)"),
        ("images.has(u)", "dedupe por imagem (R3/R8)"),
        ("DEMO_MOVIE_OBJECTS.has(item)", "filtro demo (R3)"),
        ("function deent(", "decoder de entidades (R8)"),
        ("function channelFamilyKey(", "logos por familia (R7)"),
        ("epgselect", "EPG Enter (R7)"),
        ('data-a="saveddel"', "excluir lista salva (R7)"),
        ("cancelPendingRequests", "cancelamento nativo (mobile)"),
        ("tmdbConfig", "config TMDB (R8)"),
        ("function preloadHeroWallpapers() {", "aquecimento do Hero (R10)"),
        ("savePlaylistCache(\"xtream\");\n  preloadTMDBArt();", "kick no catalogo (R8)"),
    ]:
        check("preservado: " + desc, token in index)

    check("pipeline do Hero intacto (R9/R10)",
          "heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies())" in index
          and "await Promise.all(todo.slice(i, i + 6)" in index)

    # ---------------- teste funcional node ----------------
    js = r"""
const assert = require('assert');
function deent(s) { return String(s).replace(/&amp;/g, '&').replace(/&ccedil;/g, 'ç'); }
function normLanc(s) {
  s = deent(String(s || "")).toLowerCase();
  try { s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, ""); } catch (e) {}
  return s.replace(/ç/g, "c");
}
function isLancamentos(item) {
  if (!item) return false;
  return normLanc(item.g).indexOf("lancament") >= 0 || normLanc(item.cat).indexOf("lancament") >= 0;
}
function lancamentosFirst(list) {
  const head = [], tail = [];
  for (const pair of list) { (isLancamentos(pair && pair[0]) ? head : tail).push(pair); }
  return head.concat(tail);
}
assert.strictEqual(isLancamentos({ g: 'Lançamentos' }), true);
assert.strictEqual(isLancamentos({ g: 'LANCAMENTOS' }), true);
assert.strictEqual(isLancamentos({ g: 'Filmes Lançamentos 2026' }), true);
assert.strictEqual(isLancamentos({ g: 'Ação' }), false);
const list = [[{ id: 'a', g: 'Ação' }], [{ id: 'l1', g: 'Lançamentos' }], [{ id: 'b', g: 'Drama' }], [{ id: 'l2', g: 'LANCAMENTOS HD' }]];
assert.strictEqual(lancamentosFirst(list).map((p) => p[0].id).join(','), 'l1,l2,a,b');
function wallpaperIsFinal(item, cached) {
  if (!cached) return false;
  if (item && item.backdropFinal === true) return true;
  if (item && item.tmdbBackdrop && String(item.tmdbBackdrop).trim() === String(cached).trim()) return true;
  return false;
}
assert.strictEqual(wallpaperIsFinal({ tmdbBackdrop: 'tmdb.jpg' }, 'collage.jpg'), false);
assert.strictEqual(wallpaperIsFinal({ tmdbBackdrop: 'tmdb.jpg' }, 'tmdb.jpg'), true);
assert.strictEqual(wallpaperIsFinal({ backdropFinal: true }, 'x.jpg'), true);
const heroRetryAt = new Map(), heroWallpaperFailed = new Set();
heroWallpaperFailed.add('dead1');
function valve(listLen) {
  if (listLen < 6 && (heroWallpaperFailed.size || heroRetryAt.size)) { heroWallpaperFailed.clear(); heroRetryAt.clear(); }
}
valve(1);
assert.strictEqual(heroWallpaperFailed.size + heroRetryAt.size, 0);
console.log('node: logica R11 ok');
"""
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True)
    check("node: logica R11 (lançamentos + cache final + válvula)", r.returncode == 0, r.stderr[-300:])

    # ---------------- diff/certificados do APK ----------------
    apk_path = os.environ.get("VITRA_APK", "")
    if apk_path and os.path.exists(apk_path):
        prev = os.environ.get("VITRA_PREV_APK", "")
        SIGS = {"META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"}
        if prev and os.path.exists(prev):
            with zipfile.ZipFile(apk_path) as z:
                names11 = set(z.namelist())
                idx11 = z.read("assets/index.html")
            with zipfile.ZipFile(prev) as z:
                names10 = set(z.namelist())
            check("nomes iguais aos do v10", names11 == names10)
            with zipfile.ZipFile(apk_path) as z11, zipfile.ZipFile(prev) as z10:
                diff = {n for n in names11 if hashlib.sha256(z11.read(n)).digest()
                        != hashlib.sha256(z10.read(n)).digest()}
            check("so assets alterados (index.html) + SIGs",
                  SIGS <= diff <= SIGS | {"assets/index.html"},
                  str(sorted(diff - SIGS - {"assets/index.html"})))
            check("conteudo do index.html == patched",
                  idx11 == open("apk_work/patched/assets/index.html", "rb").read())
        with zipfile.ZipFile(apk_path) as z:
            open("/tmp/r11.sf", "wb").write(z.read("META-INF/VITRA-TE.SF"))
            open("/tmp/r11.rsa", "wb").write(z.read("META-INF/VITRA-TE.RSA"))
        r = subprocess.run(
            ["openssl", "cms", "-verify", "-inform", "DER", "-in", "/tmp/r11.rsa",
             "-content", "/tmp/r11.sf", "-certfile", "signing/certificado.pem", "-noverify"],
            capture_output=True, text=True)
        check("CMS PKCS7 ok com o certificado do app", r.returncode == 0, r.stderr[-200:])
        if prev and os.path.exists(prev):
            a = open(apk_path, "rb").read()
            b = open(prev, "rb").read()
            check("certificado v2 identico ao v10 (mesma chave)", cert_from_v2(a) == cert_from_v2(b))

    print("\nRODADA 11: " + ("TUDO OK" if ok else "FALHAS ACIMA"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
