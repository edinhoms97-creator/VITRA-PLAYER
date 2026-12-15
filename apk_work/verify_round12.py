# -*- coding: utf-8 -*-
"""Verificador independente da rodada 12 — Hero 12-30 por pastas com
fallback anti-1-titulo + slide 5s + cache de capas + Filmes rapido."""

import re
import subprocess
import sys
import zipfile
from hashlib import sha256

WK = "/home/user/VITRA-PLAYER"
IDX = WK + "/apk_work/patched/assets/index.html"
APK = WK + "/VITRA-Player-3.0.4-corrigido-v12.apk"
V11 = WK + "/VITRA-Player-3.0.4-corrigido-v11.apk"

F0 = F = 0


def chk(ok, msg):
    global F, F0
    if not ok:
        F += 1
    print("%-5s %s" % ("OK" if ok else "FAIL", msg))


def main():
    idx = open(IDX, encoding="utf-8").read()

    print("== composicao do Hero (12-30 por pastas) ==")
    chk("function heroFolderKind(item) {" in idx, "classificacao por pasta (lanc/4k/genero)")
    chk('s.indexOf("lancament") >= 0' in idx and 's.indexOf("4k") >= 0 || s.indexOf("uhd") >= 0' in idx,
        "pastas lancamentos + 4k/uhd reconhecidas (case/acentos)")
    chk("function heroCompose(list) {" in idx and "const lanc = [], uhd = [], overflow = [], groups = new Map();" in idx,
        "compositor por lotes")
    chk("(lanc.length < 5 ? lanc : overflow).push(pair);" in idx and
        "(uhd.length < 5 ? uhd : overflow).push(pair);" in idx,
        "buckets: ate 5 lancamentos + ate 5 4k (excedente nao volta pelo meio)")
    chk("const take = ent[1].splice(0, 5);" in idx, "generos em lotes de 5 por pasta")
    chk("while (out.length < HERO_MAX_SLIDES && added) {" in idx, "completa ate 30")
    chk("for (const p of overflow) out.push(p);" in idx, "anti-falha: sobra completa 12-30 no fim")
    chk("const sortedHomeMovies = () => heroCompose(lancamentosFirst(orderItems(M.map((m, i) => [m, i]), \"rated\")));"
        in idx, "home entra por heroCompose")

    print("== anti-falha (nunca 1 titulo) ==")
    chk("heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies()));" in idx,
        "heroMovies SEM filtro de wallpaper (fallback e continua)")
    chk(".filter((pair) => heroHasWallpaper(pair[0]))" in idx and
        idx.count(".filter((pair) => heroHasWallpaper(pair[0]))") == 1,
        "filtro restrito so a faixa DEMO")
    chk("const head = [], tail = [];" in idx and "return head.concat(tail);" in idx,
        "distinctWallpaperHero ORDENA (head/tail), nunca derruba")
    chk("|| appWallpaperSrc(key) : \"\";" in idx, "cadeia heroWallpaper com fallback do app")
    chk('showHeroImage($("#hero .hero-wallpaper", scr()), key, url || appWallpaperSrc(key));' in idx,
        "banner usa fallback do app quando a busca nao achou imagem")
    chk("      heroWallpaperFailed.add(key);\n    }" in idx and
        idx.count("setTimeout(() => repaintHero(), 400)") == 1,
        "falha sem loop de repaint (sobra 1x do claim R11)")

    print("== slide automatico 5s ==")
    chk("  }, 5e3);" in idx, "timer de 5s")
    arm = idx.find("function armHero(")
    seg = idx[arm:idx.find("function repaintHero(")]
    chk("hero.contains(document.activeElement)" not in seg, "armHero avanca mesmo com foco no Hero (TV)")
    chk("advanceHero(1);\n  }, 5e3);" in seg, "transicao automatica no timer")
    rp = idx.find("function repaintHero()")
    seg2 = idx[rp:idx.find("function heroHTML(")] if idx.find("function heroHTML(") > rp else idx[rp:rp + 1200]
    chk("keepKey" in seg2 and "focusEl(el);" in seg2, "repaintHero preserva o foco (data-k)")

    print("== cache de capas (memoria + localStorage) ==")
    chk("const coverMem = new Map();" in idx and "const COVER_KEY = \"vitra.covers.v1\";" in idx,
        "cache em memoria + chave persistente")
    chk("function coverCacheSrc(u) {" in idx and "function coverCachePut(url, data) {" in idx,
        "leitura/escrita do cache")
    chk("localStorage.setItem(COVER_KEY, JSON.stringify(d));" in idx and
        "localStorage.getItem(COVER_KEY)" in idx, "persistencia local (sobrevive a reabertura)")
    chk("const COVER_MEM_MAX = 160;" in idx and "const COVER_DISK_MAX = 3200000;" in idx,
        "limites LRU (mem 160 / disco ~3,2 MB)")
    chk("coverMem.delete(coverMem.keys().next().value);" in idx, "evicao LRU em memoria")
    chk("const img = (u, st = \"\") => '<img src=\"'.concat(esc(coverCacheSrc(u)), " in idx,
        "todas as capas renderizam pela fonte em cache")
    chk("document.addEventListener(\"load\", (e) => {" in idx and "fr.readAsDataURL(b);" in idx,
        "captura global de imagem carregada -> grava no cache")

    print("== Filmes rapido (sem travar) ==")
    chk("return pageItems(mList(), \"movies\", ([m, i]) => mCard(m, i), \"Nenhum filme encontrado\");" in idx,
        "mGrid paginado (pages + CARREGAR MAIS)")
    chk("ACT.more = (t) => {" in idx and "pages[area] += PAGE_SIZE;" in idx,
        "botao CARREGAR MAIS funcional")

    print("== preservacao ==")
    for lit in ["const HERO_MIN_SLIDES = 12;", "const HERO_MAX_SLIDES = 30;",
                "function appWallpaperSrc(key) {", "function landscapeOK(img) {",
                "function claimHeroWallpaper(url, key) {", "function distinctWallpaperHero(list) {",
                "function heroWallpaperClaimedByOther(item) {", "function heroCoverList(item)",
                "function heroImageKey(item)", "out.retry = true;", "TMDB_LOOKUP_BUDGET = 640;",
                "function channelFamilyKey(", "function deent(", "data-a=\"saveddel\"",
                "if (heroMovies().length < 6 && (heroWallpaperFailed.size || heroRetryAt.size)) {"]:
        chk(lit in idx, "R1-R11: %s" % lit[:52])

    print("== node: composicao + anti-falha ==")
    js = r"""
const assert = require('assert');
function deent(s) { return String(s).replace(/&amp;/g, '&'); }
function normLanc(s) {
  s = deent(String(s || "")).toLowerCase();
  try { s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, ""); } catch (e) {}
  return s.replace(/ç/g, "c");
}
const HERO_MAX_SLIDES = 30;
function heroFolderKind(item) {
  const s = normLanc((item && item.g) || "") + " " + normLanc((item && item.cat) || "");
  if (s.indexOf("lancament") >= 0) return "lanc";
  if (s.indexOf("4k") >= 0 || s.indexOf("uhd") >= 0) return "4k";
  return "genre";
}
function heroCompose(list) {
  const lanc = [], uhd = [], overflow = [], groups = new Map();
  for (const pair of list) {
    const item = pair && pair[0];
    if (!item) continue;
    const kind = heroFolderKind(item);
    if (kind === "lanc") (lanc.length < 5 ? lanc : overflow).push(pair);
    else if (kind === "4k") (uhd.length < 5 ? uhd : overflow).push(pair);
    else {
      const g = normLanc((item && item.g) || "") || "outros";
      if (!groups.has(g)) groups.set(g, []);
      groups.get(g).push(pair);
    }
  }
  const out = lanc.concat(uhd);
  let added = true;
  while (out.length < HERO_MAX_SLIDES && added) {
    added = false;
    for (const ent of groups) {
      if (out.length >= HERO_MAX_SLIDES) break;
      const take = ent[1].splice(0, 5);
      if (take.length) { for (const p of take) out.push(p); added = true; }
    }
  }
  for (const ent of groups) { for (const p of ent[1]) out.push(p); }
  for (const p of overflow) out.push(p);
  return out;
}
function heroTitleKey(item) { return String(item.t).toLowerCase().replace(/\(.*\)/, '').trim(); }
function heroCoverList(item) { return item.cover ? [String(item.cover).toLowerCase()] : []; }
function dedupeHeroMovies(list) {
  const names = new Set(), images = new Set(), out = [];
  for (const pair of list.slice(0, 240)) {
    const item = pair[0];
    if (!item) continue;
    const nk = heroTitleKey(item), imgs = heroCoverList(item);
    if (nk && names.has(nk)) continue;
    if (imgs.some((u) => images.has(u))) continue;
    if (nk) names.add(nk);
    imgs.forEach((u) => images.add(u));
    out.push(pair);
    if (out.length >= HERO_MAX_SLIDES) break;
  }
  return out;
}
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
function mk(prefix, n, g, opts) {
  opts = opts || {};
  const out = [];
  for (let i = 1; i <= n; i++) out.push({ id: prefix + i, t: prefix.toUpperCase() + ' ' + i, cover: 'cover-' + prefix + i + '.jpg', g: g, known: opts.known === 'shared' ? 'collage.jpg' : (opts.known === 'none' ? '' : 'wp-' + prefix + i + '.jpg') });
  return out;
}
// catalogo representativo: 8 lancamentos, 6 4K, generos variados
const M = [].concat(mk('lanc', 8, 'Lançamentos'), mk('uhd', 6, 'Filmes 4K UHD'), mk('acao', 22, 'Ação'), mk('com', 18, 'Comédia'), mk('ter', 14, 'Terror'), mk('dra', 25, 'Drama'), mk('sus', 10, 'Suspense'));
const hero = distinctWallpaperHero(dedupeHeroMovies(heroCompose(M.map((m, i) => [m, i]))));
const byKind = { lanc: 0, '4k': 0, genre: 0 };
for (const ent of hero) {
  const k = heroFolderKind(ent[0]);
  byKind[k === 'lanc' ? 'lanc' : (k === '4k' ? '4k' : 'genre')]++;
}
assert.strictEqual(hero.length, 30, 'total 30');
assert.strictEqual(byKind.lanc, 5, 'lanc = 5');
assert.strictEqual(byKind['4k'], 5, '4k = 5');
assert.strictEqual(byKind.genre, 20, 'generos = 20 (4 pastas x 5)');
// anti-falha: todos com a mesma imagem continuam
const shared = mk('s1', 12, 'Ação', { known: 'shared' }).map((m, i) => [m, i]);
assert.strictEqual(distinctWallpaperHero(dedupeHeroMovies(heroCompose(shared))).length, 12, 'mesma imagem: ninguem cai');
const none = mk('n1', 12, 'Drama', { known: 'none' }).map((m, i) => [m, i]);
assert.strictEqual(distinctWallpaperHero(dedupeHeroMovies(heroCompose(none))).length, 12, 'sem wallpaper: fallback, 12');
// sem genero suficiente: sobra de lanc/4k completa 12
const thin = [].concat(mk('t1', 8, 'Lançamentos'), mk('t2', 6, '4K UHD')).map((m, i) => [m, i]);
const thinHero = dedupeHeroMovies(heroCompose(thin));
assert.strictEqual(thinHero.length, 14, 'catalogo magro: completa com sobra');
// ordem: wallpapers proprios primeiro; repetidos no fim, sem derrubar
const mix = [{ id: 'A', t: 'A', cover: 'ca.jpg', g: 'Ação', known: 'wa.jpg' }, { id: 'B', t: 'B', cover: 'cb.jpg', g: 'Ação', known: 'wb.jpg' }, { id: 'C', t: 'C', cover: 'cc.jpg', g: 'Ação', known: 'wa.jpg' }, { id: 'D', t: 'D', cover: 'cd.jpg', g: 'Ação', known: 'wa.jpg' }].map((m, i) => [m, i]);
const ord = distinctWallpaperHero(mix);
assert.strictEqual(ord.length, 4, 'ninguem derrubado');
assert.strictEqual(ord.map((p) => p[0].id).join(','), 'A,B,C,D', 'ordenados');
assert.strictEqual(ord[0][0].id, 'A', 'proprio primeiro');
console.log('node R12 ok');
"""
    chk(subprocess.run(["node", "-"], input=js, shell=False, capture_output=True, text=True).returncode == 0,
        "compositor + anti-falha + ordem")

    print("== capas em cache: leitura ==")
    js2 = r"""
const assert = require('assert');
const coverMem = new Map();
const disk = {};
function coverCacheSrc(u) {
  const url = String(u || "");
  if (!url || url.indexOf("data:") === 0 || url.indexOf("http") !== 0) return url;
  const hit = coverMem.get(url) || disk[url];
  const data = typeof hit === "string" ? hit : hit && hit.d;
  if (data) { coverMem.set(url, data); return data; }
  return url;
}
function coverCachePut(url, data) {
  const u = String(url || "");
  if (!u || !data || String(data).indexOf("data:") !== 0) return;
  coverMem.set(u, String(data));
  disk[u] = { d: String(data), at: Date.now() };
}
coverCachePut("http://a/1.jpg", "data:image/jpeg;base64,AAA");
assert.strictEqual(coverCacheSrc("http://a/1.jpg"), "data:image/jpeg;base64,AAA", 'hit direto');
coverMem.clear();
assert.strictEqual(coverCacheSrc("http://a/1.jpg"), "data:image/jpeg;base64,AAA", 'hit do disco persistido');
assert.strictEqual(coverCacheSrc("data:image/png;base64,ZZZ"), "data:image/png;base64,ZZZ", 'data url passa direto');
assert.strictEqual(coverCacheSrc("demo-hero-2.jpg"), "demo-hero-2.jpg", 'arquivo local passa direto');
assert.strictEqual(coverCacheSrc("http://a/nao.jpg"), "http://a/nao.jpg", 'sem cache: url original');
console.log('cache ok');
"""
    chk(subprocess.run(["node", "-"], input=js2, shell=False, capture_output=True, text=True).returncode == 0,
        "cache memoria + disco + passthrough")

    print("== diff entre builds (so index.html) ==")
    try:
        with zipfile.ZipFile(APK) as z:
            names11 = set(zipfile.ZipFile(V11).namelist())
            names12 = set(z.namelist())
            SIGS = {"META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"}
            diff = {n for n in names12 | names11
                    if sha256(zipfile.ZipFile(V11).read(n)).digest() != sha256(z.read(n)).digest()}
            chk(diff <= (SIGS | {"assets/index.html"}) and "assets/index.html" in diff,
                "diff v11->v12: %s" % sorted(diff))
        r = subprocess.run([".venv/bin/python", "-m", "apksigtool", "verify", APK],
                           cwd=WK, capture_output=True, text=True)
        chk(r.returncode == 0 and "v2 verified" in r.stdout and "v3 verified" in r.stdout,
            "apksigtool verify (v2+v3)")
        z = zipfile.ZipFile(APK)
        open("/tmp/v12.sf", "wb").write(z.read("META-INF/VITRA-TE.SF"))
        open("/tmp/v12.rsa", "wb").write(z.read("META-INF/VITRA-TE.RSA"))
        r = subprocess.run("openssl cms -verify -inform DER -in /tmp/v12.rsa -content /tmp/v12.sf "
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

        c12 = cert_from_v2(open(APK, "rb").read())
        c11 = cert_from_v2(open(V11, "rb").read())
        chk(bool(c12) and c12 == c11,
            "certificado v2+v3 == v11 (mesma chave): %s"
            % (sha256(c12[0][1]).hexdigest()[:16] if c12 else "?"))
    except Exception as e:
        chk(False, "verificacao externa: %s" % e)

    print("\nFAILS:", F)
    sys.exit(1 if F else 0)


if __name__ == "__main__":
    main()
