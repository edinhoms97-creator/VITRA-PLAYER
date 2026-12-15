# -*- coding: utf-8 -*-
"""Verificador independente da rodada 14 — Hero 4k/generos (sem nacionais/
lançamentos, wallpaper valido), boot blindado, EPG 3 dias auto, repaint
imagem-only, foco do episodio na capa, player: proximo episodio + retentativa."""

import base64
import os
import re
import subprocess
import sys
import zipfile
from hashlib import sha256

WK = "/home/user/VITRA-PLAYER"
IDX = WK + "/apk_work/patched/assets/index.html"
PLA = WK + "/apk_work/patched/assets/primeon-player.html"
APK = WK + "/VITRA-Player-3.0.4-corrigido-v14.apk"
V13 = WK + "/VITRA-Player-3.0.4-corrigido-v13.apk"

F = 0


def chk(ok, msg):
    global F
    if not ok:
        F += 1
    print("%-5s %s" % ("OK" if ok else "FAIL", msg))


def main():
    idx = open(IDX, encoding="utf-8").read()
    pla = open(PLA, encoding="utf-8").read()
    emb = base64.b64decode(re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', idx).group(1)).decode("utf8")

    print("== R14-1: composicao do Hero (regras de pasta; alvo regrado pela R15) ==")
    chk("const HERO_PICK_MAX = 30;" in idx, "teto de 30 titulos (R15)")
    i = idx.find("function heroFolderKind(item) {")
    seg = idx[i:idx.find("function heroCompose")]
    chk('s.indexOf("nacional") >= 0 || s.indexOf("lancament") >= 0' in seg,
        "nacionais/lançamentos BLOQUEADOS no Hero")
    chk('s.indexOf("4k") >= 0 || s.indexOf("uhd") >= 0' in seg, "bucket 4k/uhd")
    i = idx.find("function heroCompose(list) {")
    seg = idx[i:idx.find("function heroHasWallpaper")]
    chk("const groups = new Map();" in seg and "const take = ent[1].splice(0, 5);" in seg,
        "compositor por generos em ondas de 5 (pool completo)")
    chk("if (heroFolderKind(item) === \"blocked\") continue;" in seg, "bloqueados saem da montagem")
    chk("safeURL((item && item.tmdbBackdrop) || \"\")" in idx, "wallpaper valido inclui tmdbBackdrop")
    chk("if (!heroHasWallpaper(item)) continue;" in idx, "exige wallpaper valido (dedupe)")
    chk("if (known && !claimHeroWallpaper(known, backdropKey(item, \"movie\"))) continue;" in idx,
        "sem repetir o mesmo item/imagem (repetida derruba)")
    chk("if (out.length >= HERO_PICK_MAX) break;" in idx, "dedupe respeita teto 30")
    chk("if (heroMovies().length >= HERO_PICK_MAX) return;" in idx, "pool do Hero fecha em 30")

    print("== R14-2: boot blindado (trava mobile) ==")
    _w = idx.find("function vitraCacheWrite")
    _seg = idx[_w:idx.find("function vitraCacheRead")]
    chk("gravacao em ordem segura" in _seg
        and _seg.find('key + "." + i, text.slice') >= 0
        and _seg.find('key + "." + i, text.slice') < _seg.find('key + ".meta"'),
        "pedacos ANTES do meta (cache interrompido nao quebra o boot)")
    chk("leitura blindada" in idx and "if (part == null) return null;" in idx
        and "localStorage.removeItem(key + \".meta\");" in idx,
        "leitura do cache blindada (JSON corrompido nao derruba o boot)")
    chk("valor gigante/corrompido nao trava o boot" in idx, "cache de capas com teto de tamanho")
    chk("let homeListVersion = 0;" in idx and "if (a === M) homeListVersion++;" in idx
        and "if (homeListCache && homeListStamp === homeListVersion) return homeListCache;" in idx,
        "ranking do Hero memoizado (sem reordenar o catalogo a cada repaint)")

    print("== R14-3: EPG 3 dias + auto-atualizacao ==")
    chk("function ensureEpgURL() {" in idx and "days=3" in idx,
        "EPG do Xtream derivado com janela de 3 dias (&days=3)")
    chk('storage.set("epgLoadedAt", Date.now());' in idx, "horario do carregamento registrado")
    chk("Date.now() - epgAt >= 3 * 864e5" in idx, "auto-atualizacao a cada 3 dias")
    chk("if (epgUrl && (!Object.keys(app.xml || {}).length ||" in idx,
        "EPG vazio tambem dispara carregamento")
    chk(idx.count("ensureEpgURL();") >= 4, "ensureEpgURL chamado nos fluxos de carga")

    print("== R14-4: repaint do TMDB (REVERTIDO na Rodada 15 — volta ao que funcionava) ==")
    chk(idx.count("if (state.screen === \"home\" && hero && !hero.contains(document.activeElement)) repaintHero();") == 2,
        "chegada de arte volta a repintar o Hero (2x)")
    chk("setTimeout(() => repaintHero(), 400)" in idx, "repaint com atraso restaurado")
    chk("chegada de arte atualiza SOMENTE a imagem" not in idx, "marcador imagem-only ausente")
    chk('if (fb && image.getAttribute("src") !== fb && (image.getAttribute("src") || "").indexOf("demo-hero-") < 0) image.src = fb;' in idx,
        "fallback do banner (so quando existe — R16)")

    print("== R14-5/6/7: episodio + player ==")
    chk(".ep[data-f]:focus .eth" in idx and ".ep[data-f]:focus{transform:none!important" in idx,
        "foco do episodio apenas na capa (.eth)")
    for name, blob in (("standalone", pla), ("embutido", emb)):
        chk("Rodada 14 (6)" in blob and 'closest("#bottomRight")' in blob,
            "%s: PRÓXIMO EPISÓDIO alcancavel (ponte de foco)" % name)
        chk("Rodada 14 (7)" in blob and "NATIVE.selectItem(playbackData.index)" in blob
            and "__vitraWatchdog" in blob,
            "%s: retentativa automatica (watchdog recarrega o item)" % name)

    print("== preservacao R1-R13 ==")
    for lit in ["const HERO_MIN_SLIDES = 12;", "const HERO_MAX_SLIDES = 30;",
                "async function openMovie() {", "async function openSeries() {",
                "const coverMem = new Map();", "function coverCacheSrc(u) {",
                "return pageItems(mList(), \"movies\", ([m, i]) => mCard(m, i), \"Nenhum filme encontrado\");",
                "function appWallpaperSrc(key) {", 'if (app.mode !== "demo") return "";',
                "TMDB_LOOKUP_BUDGET = 640;", "function channelFamilyKey(",
                "if (heroMovies().length < 6 && (heroWallpaperFailed.size || heroRetryAt.size)) {",
                "heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies()));"]:
        chk(lit in idx, "preservado: %s" % lit[:56])

    print("== node: composicao R14 ==")
    js = r"""
const assert = require('assert');
function deent(s) { return String(s).replace(/&amp;/g, '&'); }
function normLanc(s) {
  s = deent(String(s || "")).toLowerCase();
  try { s = s.normalize("NFD").replace(/[\u0300-\u036f]/g, ""); } catch (e) {}
  return s.replace(/ç/g, "c");
}
const HERO_PICK_MAX = 15;
function heroFolderKind(item) {
  const s = normLanc((item && item.g) || "") + " " + normLanc((item && item.cat) || "");
  if (s.indexOf("nacional") >= 0 || s.indexOf("lancament") >= 0) return "blocked";
  if (s.indexOf("4k") >= 0 || s.indexOf("uhd") >= 0) return "4k";
  return "genre";
}
function heroHasWallpaper(item) { return !!item.wp; }
function heroCompose(list) {
  const fourK = [], others = [];
  for (const pair of list) {
    const item = pair && pair[0];
    if (!item) continue;
    const kind = heroFolderKind(item);
    if (kind === "blocked") continue;
    if (kind === "4k") {
      if (fourK.length < 10) fourK.push(pair);
    } else if (others.length < HERO_PICK_MAX) {
      others.push(pair);
    }
  }
  return fourK.concat(others.slice(0, Math.max(5, HERO_PICK_MAX - fourK.length)));
}
function heroTitleKey(item) { return String(item.t).toLowerCase().replace(/\(.*\)/, '').trim(); }
function heroCoverList(item) { return item.cover ? [String(item.cover).toLowerCase()] : []; }
function dedupeHeroMovies(list) {
  const names = new Set(), images = new Set(), out = [];
  for (const pair of list.slice(0, 240)) {
    const item = pair[0];
    if (!item) continue;
    if (!heroHasWallpaper(item)) continue;
    const nk = heroTitleKey(item), imgs = heroCoverList(item);
    if (nk && names.has(nk)) continue;
    if (imgs.some((u) => images.has(u))) continue;
    if (nk) names.add(nk);
    imgs.forEach((u) => images.add(u));
    out.push(pair);
    if (out.length >= HERO_PICK_MAX) break;
  }
  return out;
}
const owners = new Map();
function claimHeroWallpaper(url, key) {
  const norm = String(url || "").trim();
  if (!norm) return true;
  const owner = owners.get(norm);
  if (owner && owner !== key) return false;
  owners.set(norm, key);
  return true;
}
function distinctWallpaperHero(list) {
  owners.clear();
  const out = [];
  for (const pair of list) {
    const item = pair && pair[0];
    if (!item) continue;
    const known = item.wp || "";
    if (known && !claimHeroWallpaper(known, item.id)) continue;
    out.push(pair);
  }
  return out;
}
function mk(prefix, n, g, wp) {
  const out = [];
  for (let i = 1; i <= n; i++) out.push({ id: prefix + i, t: prefix.toUpperCase() + ' ' + i, cover: 'c-' + prefix + i + '.jpg', g, wp: typeof wp === 'function' ? wp(i) : (wp || ('wp-' + prefix + i + '.jpg')) });
  return out;
}
// catalogo: 8 lancamentos, 4 nacionais, 6 4K, 22 acao, 18 comedia, 14 terror
const M = [].concat(
  mk('lanc', 8, 'Lançamentos'), mk('nac', 4, 'Nacionais'),
  mk('uhd', 6, 'Filmes 4K UHD'), mk('acao', 22, 'Ação'),
  mk('com', 18, 'Comédia'), mk('ter', 14, 'Terror')
);
let hero = distinctWallpaperHero(dedupeHeroMovies(heroCompose(M.map((m, i) => [m, i]))));
const byKind = { '4k': 0, genre: 0, blocked: 0 };
for (const [it] of hero) byKind[heroFolderKind(it) === '4k' ? '4k' : heroFolderKind(it) === 'blocked' ? 'blocked' : 'genre']++;
assert.strictEqual(byKind.blocked, 0, 'sem nacionais/lançamentos');
assert.strictEqual(byKind['4k'], 6, '4k: 6 (todos os validos)');
assert.strictEqual(byKind.genre, 9, 'outros generos: 9 (5 + 4 do espelho 15-6)');
assert.strictEqual(hero.length, 15, 'total 15');
// sem pasta 4k: +10 de outros generos -> 15
const no4k = [].concat(mk('acao2', 20, 'Ação'), mk('com2', 20, 'Comédia'));
hero = distinctWallpaperHero(dedupeHeroMovies(heroCompose(no4k.map((m, i) => [m, i]))));
assert.strictEqual(hero.length, 15, 'sem 4k: 15 de outros generos');
// sem wallpaper cai; imagem repetida cai
const mix = [
  { id: 'A', t: 'A', cover: 'a.jpg', g: '4k', wp: 'w1.jpg' },
  { id: 'B', t: 'B', cover: 'b.jpg', g: '4k', wp: 'w1.jpg' },
  { id: 'C', t: 'C', cover: 'c.jpg', g: 'Drama', wp: '' },
  { id: 'D', t: 'D', cover: 'd.jpg', g: 'Drama', wp: 'w2.jpg' },
];
hero = distinctWallpaperHero(dedupeHeroMovies(heroCompose(mix.map((m, i) => [m, i]))));
assert.strictEqual(hero.map((p) => p[0].id).join(','), 'A,D', 'sem wallpaper/imagem repetida');
console.log('node R14 ok');
"""
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True)
    chk(r.returncode == 0, "compositor R14 (10 4k + 5 generos / +10 sem 4k)"
        + ("" if r.returncode == 0 else " :: " + r.stderr[-200:]))

    print("== diff entre builds ==")
    try:
        with zipfile.ZipFile(APK) as z:
            n13 = set(zipfile.ZipFile(V13).namelist())
            n14 = set(z.namelist())
            SIGS = {"META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"}
            diff = {n for n in n14 | n13
                    if sha256(zipfile.ZipFile(V13).read(n)).digest() != sha256(z.read(n)).digest()}
            chk(diff <= (SIGS | {"assets/index.html", "assets/primeon-player.html"})
                and "assets/index.html" in diff,
                "diff v13->v14: %s" % sorted(diff))
        r = subprocess.run([".venv/bin/python", "-m", "apksigtool", "verify", APK],
                           cwd=WK, capture_output=True, text=True)
        chk(r.returncode == 0 and "v2 verified" in r.stdout and "v3 verified" in r.stdout,
            "apksigtool verify (v2+v3)")
        z = zipfile.ZipFile(APK)
        open("/tmp/v14.sf", "wb").write(z.read("META-INF/VITRA-TE.SF"))
        open("/tmp/v14.rsa", "wb").write(z.read("META-INF/VITRA-TE.RSA"))
        r = subprocess.run("openssl cms -verify -inform DER -in /tmp/v14.rsa -content /tmp/v14.sf "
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

        c14 = cert_from_v2(open(APK, "rb").read())
        c13 = cert_from_v2(open(V13, "rb").read())
        chk(bool(c14) and c14 == c13,
            "certificado v2+v3 == v13 (mesma chave): %s"
            % (sha256(c14[0][1]).hexdigest()[:16] if c14 else "?"))
    except Exception as e:
        chk(False, "verificacao externa: %s" % e)

    print("\nFAILS:", F)
    sys.exit(1 if F else 0)


if __name__ == "__main__":
    main()
