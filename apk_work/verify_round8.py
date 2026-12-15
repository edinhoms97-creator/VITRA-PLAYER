#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 8 — 3 ajustes:
  (1) TMDB correto (api_key/Bearer + /configuration) + pre-carregamento
  (2) Hero: minimo 12 filmes, wallpapers funcionais, sem capa repetida
  (3) Nomes sem entidades HTML (EPG, pastas, categorias, telas)
Uso: VITRA_APK=<final.apk> VITRA_PREV_APK=<v7.apk> python3 apk_work/verify_round8.py
"""
import base64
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


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v8.apk")
PREV = os.environ.get("VITRA_PREV_APK", "VITRA-Player-3.0.4-corrigido-v7.apk")
SIGS = ("META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA")

fails = []


def chk(name, cond):
    print(("  [OK]   " if cond else "  [FALHA] ") + name)
    if not cond:
        fails.append(name)


final = os.path.join(ROOT, FINAL)
prev = os.path.join(ROOT, PREV)
print("=== RODADA 8 — verificacao de %s ===" % FINAL)

zf = zipfile.ZipFile(final)
names = zf.namelist()

print("\n== 0) identidade / assinatura (atualizacao por cima) ==")
import logging  # noqa: E402
logging.disable(logging.CRITICAL)
try:
    from loguru import logger
    logger.remove()
except ImportError:
    pass
from androguard.core.apk import APK  # noqa: E402
a = APK(final)
chk("package/versao/targetSdk preservados",
    a.get_package() == "br.com.vitraplayer"
    and a.get_androidversion_name() == "3.0.4"
    and str(a.get_target_sdk_version()) == "34")
chk("307 entradas, assinado v1 (MANIFEST/SF/RSA)",
    len(names) == 307 and all(n in names for n in SIGS))
raw = open(final, "rb").read()
new_certs = cert_from_v2(raw)
chk("rebuild v1+v2+v3",
    sorted(i for i, _ in new_certs) == [0x7109871A, 0xF05368C0]
    and raw.find(b"APK Sig Block 42") != -1)
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding  # noqa: E402
_k, _c, _ = pkcs12.load_key_and_certificates(
    open(os.path.join(ROOT, "signing", "vitra-release-key.p12"), "rb").read(), b"vitra2026")
_keystore_der = _c.public_bytes(Encoding.DER)
chk("certificado == vitra-release-key.p12 (mesma chave)",
    all(d == _keystore_der for _, d in new_certs))
print("     SHA256 do cert:", hashlib.sha256(_keystore_der).hexdigest())
if os.path.exists(prev):
    zp = zipfile.ZipFile(prev)
    old_certs = cert_from_v2(open(prev, "rb").read())
    chk("certificados v2/v3 identicos ao build anterior",
        dict(new_certs) == dict(old_certs))
    diff = sorted(n for n in names if zp.read(n) != zf.read(n))
    chk("diff vs build anterior limitado aos assets + assinaturas (%s)" % ", ".join(diff),
        set(SIGS) <= set(diff) <= set(SIGS) | {"assets/index.html", "assets/primeon-player.html"})

idx = zf.read("assets/index.html").decode("utf8")

print("\n== 1) TMDB CORRETO + PRE-CARREGAMENTO ==")
chk("auth conforme o formato da chave (api_key query E Bearer token)",
    "function tmdbRequest(url)" in idx
    and 'api_key=" + encodeURIComponent(TMDB_KEY)' in idx
    and 'Authorization: "Bearer " + (jwt ? TMDB_KEY : TMDB_TOKEN)' in idx
    and "TMDB_TOKEN = \"eyJ" in idx)
chk("URLs de imagem via /configuration (fallback image.tmdb.org)",
    "https://api.themoviedb.org/3/configuration" in idx
    and "secure_base_url" in idx
    and 'const base = cfg && cfg.base ? cfg.base : "https://image.tmdb.org/t/p/";' in idx
    and "tmdbPickSize" in idx)
chk("wallpaper = backdrop_path (16:9) e capa = poster_path",
    'out.backdrop = tmdbImage(best.backdrop_path, "backdrop");' in idx
    and 'out.poster = tmdbImage(best.poster_path, "poster");' in idx)
chk("cache persistente de arte (storage tmdbArt)",
    'storage.get("tmdbArt"' in idx and "function tmdbArtSave(key, art)" in idx
    and "const savedArt = tmdbArtLoad(cacheKey);" in idx)
chk("pre-carregamento nas listas/telas (fila + probe de imagem)",
    "function preloadTMDBArt()" in idx and "function queueVisibleTMDBArt(n)" in idx
    and "function pumpTMDBPreload()" in idx and "preloadImageURL(" in idx
    and "queueVisibleTMDBArt(n);" in idx
    and 'savePlaylistCache("xtream");\n  preloadTMDBArt();' in idx)
chk("artefatos prontos ao abrir (writeBackdrop no preload/fillHero)",
    "writeBackdrop(task.key, item.tmdbBackdrop);" in idx
    and "writeBackdrop(backdropKey(item, \"movie\"), tmdb.backdrop);" in idx)

print("\n== 2) HERO: 12 FILMES, WALLPAPERS FUNCIONAIS, SEM CAPA REPETIDA ==")
chk("minimo 12 filmes (HERO_MIN_SLIDES=12, fillHeroPool)",
    "const HERO_MIN_SLIDES = 12;" in idx and "function fillHeroPool()" in idx
    and "if (++attempts > 90) break;" in idx)
chk("dedupe por titulo/variante + capa OU wallpaper repetido descarta",
    "function heroImageList(item)" in idx
    and "if (imgs.some((u) => images.has(u))) continue;" in idx
    and "if (imgs.some((u) => seenImg.has(u))) continue;" in idx
    and "const nk = heroTitleKey(item)" in idx)
chk("wallpapers funcionais (candidatas verificadas + falha tira do Hero)",
    "heroHasWallpaper" in idx and "heroWallpaperFailed" in idx
    and "verifyLandscape" in idx)

print("\n== 3) NOMES SEM ENTIDADES HTML ==")
chk("deent() definido (decodifica entidades em 2 passadas)",
    "function deent(v)" in idx and "deentArea.innerHTML = s;" in idx)
chk("EPG: titulos/descricoes decodificados (dec com deent)",
    "return esc(deent(decodeURIComponent" in idx
    and "return esc(deent(bytes));" in idx
    and "return esc(deent(s || \"\"));" in idx)
chk("pastas/categorias decodificadas (realCategoryName)",
    'return esc(deent((c == null ? void 0 : c.category_name) || "Outros"));' in idx)
chk("canais/filmes/series/M3U decodificados na fonte",
    "name: esc(deent(x.name))" in idx
    and 'mv(esc(deent(x.name || x.title || "Filme"))' in idx
    and 'sr(esc(deent(x.name || x.title || "Série"))' in idx
    and "name: esc(deent(info.name)), cat: esc(deent(info.cat))" in idx)
chk("folder do EPG sem duplo escape (esc(sel.cat) removido)",
    "concat(esc(sel.cat)" not in idx and "concat(sel.cat, '. Use as setas" in idx)
# teste funcional deent (node)
start = idx.find("const deentArea")
end = idx.find("const safeURL = (v)")
deent_src = idx[start:end]
esc_src = ('const esc = (v) => String(v == null ? "" : v).replace(/[&<>"\']/g, '
           '(c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", \'"\': "&quot;", "\'": "&#39;" })[c]);\n')
shim = (
    "const document = { createElement() { return {\n"
    '  _t: "",\n'
    "  set innerHTML(v) {\n"
    "    this._t = String(v)\n"
    '      .replace(/&lt;/gi, "<").replace(/&gt;/gi, ">").replace(/&quot;/gi, \'"\')\n'
    '      .replace(/&#0*39;/g, "\'").replace(/&apos;/gi, "\'").replace(/&#0*34;/g, \'"\')\n'
    '      .replace(/&#x([0-9a-f]+);/gi, (m, h) => String.fromCharCode(parseInt(h, 16)))\n'
    '      .replace(/&#([0-9]+);/g, (m, d) => String.fromCharCode(parseInt(d, 10)))\n'
    '      .replace(/&amp;/gi, "&");\n'
    "  },\n"
    "  get innerHTML() { return this._t; },\n"
    "  get value() { return this._t; },\n"
    "  get textContent() { return this._t; }\n"
    "} } };\n"
)
tests = r"""
let fail = 0;
const cases = [
  ["Filmes &amp; Series", "Filmes & Series"],
  ["Filmes &amp;amp; Series", "Filmes & Series"],
  ["A &amp; B &quot;C&quot;", 'A & B "C"'],
  ["Jo&#039;ao", "Jo'ao"],
  ["Tom &amp; Jerry", "Tom & Jerry"],
  ["Sem entidades", "Sem entidades"],
];
for (const [i, w] of cases) if (deent(i) !== w) { console.log("FAIL", i, "->", deent(i)); fail++; }
function render(html) { return deent(html); }
if (render(esc(deent("Filmes &amp; Series"))) !== "Filmes & Series") fail++;
if (render(esc(deent("Filmes & Séries"))) !== "Filmes & Séries") fail++;
if (render(esc(deent("Filmes & Séries"))) !== "Filmes & Séries") fail++;
process.exit(fail ? 1 : 0);
"""
tfile = os.path.join(ROOT, "apk_work", ".deent_test.js")
open(tfile, "w").write(shim + esc_src + deent_src + tests)
r = subprocess.run(["node", tfile], capture_output=True, text=True, cwd=ROOT)
os.remove(tfile)
chk("decodificacao valida (6 casos + 3 fluxos render)", r.returncode == 0)

print("\n== PRESERVACAO R1-R7 ==")
pres = [
    ("function coverCandidate(", "capa alternativa (R1)"),
    ("heroHasWallpaper", "Hero so com wallpaper (R5)"),
    ("vitraKeepStream", "continuidade (R5)"),
    ("playChConfirm", "cliques do EPG (R5)"),
    ("vitraOpenGuide", "abrir guia EPG (R4)"),
    ("function startMini() {", "mini player (R4)"),
    ("vitraMiniAlive", "stream vivo (R5)"),
    ("heroBackdropURLs", "resolucao de wallpaper do hero (R2/R6)"),
    ("height:245px;opacity:.45;", "banner dos detalhes presente (R6)"),
    ("const HERO_MIN_SLIDES = 12;", "min 12 no hero (R7)"),
    ("function channelFamilyKey(name)", "logos por familia (R7)"),
    ("familyLogoURL(c)", "heranca de logo (R7)"),
    ("savedDelConfirm", "excluir lista salva (R7)"),
    ("r.classList.toggle(\"cur\", r === t)", "EPG navegacao livre (R7)"),
    ("TMDB_KEY = \"eec968f8871bd9acccaf19d2f9659238\"", "chave TMDB (R7)"),
]
for token, label in pres:
    chk("preservado: %s" % label, token in idx)
pl = zf.read("assets/primeon-player.html").decode("utf8")
chk("player preservado (selecao segue o botao)",
    "outline:2px solid #FFFFFF" not in pl
    and ".focusable:focus{outline:none!important;box-shadow:inset 0 0 0 2px" in pl)

print("\n=== RESULTADO R8 ===")
if fails:
    print("%d FALHAS:" % len(fails))
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("TODOS OS CHECKS DA RODADA 8 OK (%s)" % FINAL)
print("sha256 final: %s" % hashlib.sha256(open(final, "rb").read()).hexdigest())
