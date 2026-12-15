#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 7 — 5 ajustes:
  (A) TMDB nos heroes + minimo 12 wallpapers/titulos no hero da home
  (B) heranca de logo por familia/marca (sem cruzar marcas)
  (C) EPG: navegacao livre; so o Enter roda no player
  (D) login: excluir lista salva (2 passos)
  (E) player: selecao segue o formato do botao (sem outline retangular)
Uso: VITRA_APK=<final.apk> VITRA_PREV_APK=<v6.apk> python3 apk_work/verify_round7.py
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
FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v7.apk")
PREV = os.environ.get("VITRA_PREV_APK", "VITRA-Player-3.0.4-corrigido-v6.apk")
SIGS = ("META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA")

fails = []


def chk(name, cond):
    print(("  [OK]   " if cond else "  [FALHA] ") + name)
    if not cond:
        fails.append(name)


final = os.path.join(ROOT, FINAL)
prev = os.path.join(ROOT, PREV)
print("=== RODADA 7 — verificacao de %s ===" % FINAL)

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
pl = zf.read("assets/primeon-player.html").decode("utf8")
m = re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', idx)
pl_emb = base64.b64decode(m.group(1)).decode("utf-8") if m else ""

print("\n== A) TMDB NOS HEROES + MINIMO 12 WALLPAPERS/TITULOS ==")
chk("modulo TMDB presente (chave + busca oficial)",
    'const TMDB_KEY = "eec968f8871bd9acccaf19d2f9659238";' in idx
    and "https://api.themoviedb.org/3/search/" in idx
    and "async function tmdbArtwork(item, kind)" in idx
    and "image.tmdb.org/t/p/" in idx)
chk("ensureBackdrop: TMDB ANTES dos fallbacks TVMaze/iTunes",
    idx.find("const tmdb = await tmdbArtwork(item, kind);")
    < idx.find("https://api.tvmaze.com/singlesearch/shows")
    and idx.find("const tmdb = await tmdbArtwork(item, kind);")
    < idx.find("https://itunes.apple.com/search"))
chk("hero da home com capa/wallpaper TMDB (tmdbPoster/tmdbBackdrop)",
    'item.img || item.cover || item.tmdbPoster || ""' in idx
    and 'safeURL((item && item.tmdbBackdrop) || "")' in idx)
chk("detalhes filmes/series: capa/wallpaper TMDB na renderizacao",
    'safeURL(item.img || item.tmdbPoster || "")' in idx
    and 'heroBackdropURLs(item)[0] || safeURL(item.tmdbBackdrop || "")' in idx)
chk("fillHeroPool: MINIMO 12 wallpapers/titulos (HERO_MIN_SLIDES=12)",
    "const HERO_MIN_SLIDES = 12;" in idx
    and "function fillHeroPool()" in idx
    and "if (size >= HERO_MIN_SLIDES) break;" in idx)
chk("fillHeroPool ligado ao hero (armHero + repaintHero)",
    "function armHero() {\n  fillHeroPool();" in idx
    and "function repaintHero() {\n  fillHeroPool();" in idx)
chk("preenchimento usa TMDB e distingue titulos/imagens (sem repetidos)",
    'const tmdb = await tmdbArtwork(item, "movie");' in idx
    and "const seen = new Set(), seenImg = new Set();" in idx
    and "heroCandidates = null;" in idx)

print("\n== B) HERANCA DE LOGO POR FAMILIA/MARCA ==")
chk("normalizacao por familia (qualidade/formato + UF + numeros de feed)",
    "const CHANNEL_QUALITY = /^(4k|8k|fhd|uhd|hd|sd|" in idx
    and "const CHANNEL_UF = /^(rj|sp|mg|ba|rs|sc|" in idx
    and "function channelFamilyKey(name)" in idx)
chk("registro de logo valida por familia (syncChannelFamilyLogos)",
    "function syncChannelFamilyLogos()" in idx
    and "const own = urls.length ? urls[0] : safeURL(String((c && c.image) || \"\"));" in idx)
chk("fallback aplicado APENAS na mesma familia (familyLogoURL no logoFor)",
    "const inherited = familyLogoURL(c);" in idx
    and "if (inherited) urls = [inherited];" in idx)
chk("logo propria sempre mantida (canal com logo nao passa pelo fallback)",
    "let urls = channelLogoList(c, app.session);\n  if (!urls.length) {" in idx)
chk("cache invalidado quando a lista de canais muda",
    "function replaceArray(a, b) {\n  if (a === CH) channelFamilyLogos = null;" in idx)
# teste funcional da normalizacao (node)
start = idx.find("const CHANNEL_QUALITY")
end = idx.find("let channelFamilyLogos")
fn = idx[start:end]
shim = (
    "const document = { createElement() { return {\n"
    '  _t: "",\n'
    '  set innerHTML(v) { this._t = String(v).replace(/&amp;/g,"&").replace(/&lt;/g,"<").replace(/&gt;/g,">")'
    '.replace(/&quot;/g,\'"\').replace(/&#39;/g,"\'"); },\n'
    "  get innerHTML() { return this._t; },\n"
    "  get value() { return this._t; },\n"
    "  get textContent() { return this._t; }\n"
    "} } };\n"
)
tests = r"""
const cases = [
  ["Globo RJ HD","globo"],["GLOBO SP FHD","globo"],["Globo","globo"],
  ["GloboNews","globonews"],["GLOBO NEWS 4K","globonews"],
  ["SporTV 2","sportv"],["Sport TV HD","sportv"],["SPORTV 3 H265","sportv"],
  ["Premiere 2","premiere"],["Telecine Premium","telecinepremium"],
  ["ESPN 2","espn"],["HBO 2","hbo"],["HBO Max","hbomax"],
  ["Discovery Kids HD","discoverykids"],["Discovery","discovery"],
  ["Band","band"],["BandNews TV","bandnews"],
  ["REDE RECORD HD","record"],["Record News SP","recordnews"],["SBT HD","sbt"],
  ["TV Globo (L) [FHD]","globo"],["Canal Brasil","canalbrasil"]
];
let fail = 0;
for (const [n, w] of cases) if (channelFamilyKey(n) !== w) { console.log("FAIL", n, "->", channelFamilyKey(n), "want", w); fail++; }
if (channelFamilyKey("Globo") === channelFamilyKey("GloboNews")) fail++;
if (channelFamilyKey("Band") === channelFamilyKey("BandNews")) fail++;
if (channelFamilyKey("Record") === channelFamilyKey("Record News")) fail++;
if (channelFamilyKey("HBO") === channelFamilyKey("HBO Max")) fail++;
if (channelFamilyKey("Globo") !== channelFamilyKey("GLOBO RJ [4K]")) fail++;
process.exit(fail ? 1 : 0);
"""
tfile = os.path.join(ROOT, "apk_work", ".family_test.js")
open(tfile, "w").write(shim + fn + tests)
r = subprocess.run(["node", tfile], capture_output=True, text=True, cwd=ROOT)
os.remove(tfile)
chk("normalizacao valida (22 casos + 5 regras duras de marca)", r.returncode == 0)

print("\n== C) EPG: NAVEGACAO LIVRE, ENTER RODA NO PLAYER ==")
chk("focar canal NAO seleciona mais (selectGuide no focusin removido)",
    "selectGuide(chById(t.dataset.ch))" not in idx)
chk("cursor visual acompanha o foco (.cur)",
    'r.classList.toggle("cur", r === t)' in idx)
chk("entrada no guia inicia/retoma o mini do canal atual (go hook)",
    'if (name === "epg" && state.ch) {' in idx
    and "ensureGuide(state.ch);" in idx and "scheduleMini();" in idx)
chk("Enter/clique continua rodando no player (epgselect R5 preservado)",
    "confirmedGuideChannel" in idx and "playChConfirm" in idx
    and "ACT.epgselect = (t) => {" in idx)

print("\n== D) LOGIN: EXCLUIR LISTA SALVA ==")
chk("botao EXCLUIR por lista (data-a=saveddel)",
    'data-a="saveddel"' in idx and "ACT.saveddel = (t) => {" in idx)
chk("exclusao em 2 passos (EXCLUIR -> CONFIRMAR?)",
    '"CONFIRMAR?"' in idx and "savedDelConfirm !== i" in idx)
chk("remove do storage e reabre a lista",
    "saved.splice(i, 1);" in idx and 'storage.set("accounts", saved);' in idx
    and "closeSaved(false);" in idx)
chk("confirmacao zerada ao fechar o dialogo",
    "function closeSaved(restore = true) {\n  savedDelConfirm = -1;" in idx)

print("\n== E) PLAYER: SELECAO SEGUE O FORMATO DO BOTAO ==")
for label, txt in (("standalone", pl), ("embutido", pl_emb)):
    chk("[%s] sem selecao retangular (outline:2px solid #FFFFFF ausente)" % label,
        "outline:2px solid #FFFFFF" not in txt)
    chk("[%s] .focusable:focus usa box-shadow que segue o border-radius" % label,
        ".focusable:focus{outline:none!important;box-shadow:inset 0 0 0 2px rgba(255,255,255,.92)" in txt)
    chk("[%s] .guide-row:focus sem outline retangular" % label,
        ".guide-row:focus{background:rgba(255,255,255,.12);outline:none;box-shadow:inset 0 0 0 2px" in txt)
    chk("[%s] selecao arredondada intacta (--ring nos botoes)" % label,
        ".btn:focus{box-shadow:var(--ring)}" in txt and "--ring:" in txt)
chk("CSS do embutido == standalone", pl_emb.split("<style>")[1].split("</style>")[0]
    == pl.split("<style>")[1].split("</style>")[0])

print("\n== PRESERVACAO R1-R6 ==")
pres = [
    ("function coverCandidate(", "capa alternativa (R1)"),
    ("heroHasWallpaper", "Hero so com wallpaper (R5)"),
    ("heroWallpaperFailed", "falha tira do Hero (R5)"),
    ("vitraKeepStream", "continuidade (R5)"),
    ("playChConfirm", "cliques do EPG (R5)"),
    ("vitraOpenGuide", "abrir guia EPG (R4)"),
    ("function startMini() {", "mini player (R4)"),
    ("outline:none!important;", "foco adaptativo (R5)"),
    ("vitraMiniAlive", "stream vivo (R5)"),
    ("heroBackdropURLs", "resolucao de wallpaper do hero (R2/R6)"),
    ("height:245px;opacity:.45;", "banner dos detalhes presente (R6)"),
    ("...(item.heroArtwork || []), ...heroBackdropURLs(item)].filter(Boolean);", "ensureBackdrop resolucao hero (R6)"),
]
for token, label in pres:
    chk("preservado: %s" % label, token in idx)
chk("logos R5 preservadas (Stick TV primeiro)",
    'image: safeURL(x.stream_icon) || channelLogoURL(x, app.session), raw: x' in idx)

print("\n=== RESULTADO R7 ===")
if fails:
    print("%d FALHAS:" % len(fails))
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("TODOS OS CHECKS DA RODADA 7 OK (%s)" % FINAL)
print("sha256 final: %s" % hashlib.sha256(open(final, "rb").read()).hexdigest())
