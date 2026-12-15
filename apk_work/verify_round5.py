#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 5 — 5 ajustes finos.

1) Foco TV adaptado ao formato real dos botoes (box-shadow inset, sem outline)
2) Logos: causa raiz (sem URL fabricada) + resolucao do Stick TV primeiro
3) EPG: mesmo canal -> tela cheia; canal novo -> mini -> tela cheia
4) Continuidade mini <-> tela cheia <-> guia/canais sem reiniciar o stream
5) Hero so com wallpaper real (falha = fora do Hero)
Uso: VITRA_APK=<final.apk> VITRA_PREV_APK=<v4.apk> python3 apk_work/verify_round5.py
"""
import base64
import hashlib
import os
import re
import struct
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


FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v5.apk")
PREV = os.environ.get("VITRA_PREV_APK", "VITRA-Player-3.0.4-corrigido-v4.apk")
SIGS = ("META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA")

fails = []


def chk(name, cond):
    print(("  [OK]   " if cond else "  [FALHA] ") + name)
    if not cond:
        fails.append(name)


final = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), FINAL)
prev = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PREV)
print("=== RODADA 5 — verificacao de %s ===" % FINAL)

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
    open(os.path.join(os.path.dirname(final), "signing", "vitra-release-key.p12"), "rb").read(), b"vitra2026")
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
m = re.search(r"const primePage = \"([A-Za-z0-9+/=]+)\"", idx)
emb = base64.b64decode(m.group(1)).decode("utf8")
players = [("primeon-player.html", pl), ("primePage embutido", emb)]

print("\n== 1) FOCO TV ADAPTADO AO FORMATO REAL DOS BOTOES ==")
chk("anel R3 sem outline retangular",
    "outline:2px solid #FFFFFF!important;" not in idx
    and "outline:none!important;" in idx)
chk("anel por box-shadow inset (segue border-radius)",
    "box-shadow:inset 0 0 0 2.5px #FFFFFF," in idx
    and "0 0 0 2px rgba(255,255,255,.22),0 0 18px rgba(255,255,255,.30)!important" in idx)
chk("regra universal (pilulas/icones/cards) ativa",
    "[data-f]:focus{outline:none!important;transform:none!important;" in idx
    and "input[data-f]:focus{outline:none!important;transform:none!important;" in idx)
chk("inputs sem outline retangular",
    "input[data-f]:focus{outline:2px solid #FFFFFF;outline-offset:-3px}" not in idx)

print("\n== 2) LOGOS DOS CANAIS — CAUSA RAIZ ==")
chk("Xtream: resolucao do Stick TV primeiro (safeURL(stream_icon))",
    'image: safeURL(x.stream_icon) || channelLogoURL(x, app.session), raw: x' in idx)
chk("M3U: resolucao do Stick TV primeiro (safeURL(tvg-logo))",
    'image: safeURL(info.image) || channelLogoURL(info, null), raw: info' in idx)
chk("keywords nunca viram URL fabricada (gen/globo...)",
    '} else if (v.indexOf("/") === -1) {' in idx
    and "valores que nao parecem URL/caminho" in idx)
chk("pipeline de logos R4 preservado (lista + retry + fallback)",
    "function channelLogoList(info, session) {" in idx
    and "window.vitraLogoFail = function (img) {" in idx
    and 'data-alts="' in idx)

print("\n== 3) FLUXO DE CLIQUES NA TELA EPG ==")
chk("canal confirmado -> 1 clique abre em tela cheia",
    "if (confirmedGuideChannel === c.id && state.ch === c) {" in idx
    and "playCh(c);" in idx)
chk("canal novo -> 1 clique = mini (selectGuide + scheduleMini)",
    "  selectGuide(c);\n  confirmedGuideChannel = c.id;\n  scheduleMini();\n};" in idx)
chk("abrir em tela cheia confirma o canal (playChConfirm)",
    "const playChConfirm = playCh;" in idx
    and "confirmedGuideChannel = c.id;\n  }\n  playChConfirm(c);" in idx)
chk("navegar para canal diferente zera a confirmacao",
    "selectGuide = (c) => {\n  if (c && state.ch !== c) confirmedGuideChannel = null;" in idx)

print("\n== 4) CONTINUIDADE MINI <-> TELA CHEIA <-> CANAIS ==")
chk("mini -> tela cheia sem parar o mini no mesmo stream",
    "vitraKeepStream = !!(miniURL && url && miniURL === url && window.vitraMiniAlive);" in idx
    and 'if (state.screen === "epg" && !vitraKeepStream) stopMini();' in idx)
chk("tela cheia -> guia/canais retoma sem reiniciar (mantem miniURL)",
    'if (!window.vitraMiniAlive) miniURL = "";' in idx)
chk("flag de stream vivo (vitraMiniAlive) on/off",
    "window.vitraMiniAlive = true;" in idx and "window.vitraMiniAlive = false;" in idx)
chk("contexto do player leva resume",
    "channelSwitch: vitraLastOpenSwitch, resume: vitraKeepStream } }, \"*\");" in idx)
for nm, s in players:
    chk("%s: load() nao reinicia o mesmo stream (sameSrc)" % nm,
        "sameSrc" in s and "if (!(sameSrc && !vid.paused))" in s
        or "sameSrc" in s and "if(!(sameSrc && !vid.paused))" in s)

print("\n== 5) HERO SOMENTE COM WALLPAPER REAL ==")
chk("funcao de teste de wallpaper (heroHasWallpaper)",
    "function heroHasWallpaper(item) {" in idx
    and "heroWallpaperFailed.has(key)" in idx
    and "heroBackdropURLs(item).length" in idx)
chk("lista do Hero filtrada por wallpaper",
    "heroCandidates = dedupeHeroMovies(sortedHomeMovies())\n.filter((pair) => heroHasWallpaper(pair[0]));" in idx
    or "heroCandidates = dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0]));" in idx)
chk("falha de wallpaper remove o filme do Hero em definitivo",
    "heroWallpaperFailed.add(key);" in idx
    and "heroCandidates = null;" in idx
    and "setTimeout(() => repaintHero(), 400)" in idx)
chk("demo tambem filtrado",
    ".filter((pair) => heroHasWallpaper(pair[0]));" in idx)

print("\n== 6) PRESERVACAO R1-R4 ==")
pres = [
    ("function coverCandidate(", "capa alternativa (coverCandidate)"),
    ("offline</b>", "offline"),
    ("DEMO_HERO_IMAGES", "Hero wallpapers"),
    ("function dedupeHeroMovies(list)", "dedupe do Hero"),
    ("heroCandidates = dedupeHeroMovies(sortedHomeMovies())", "pipeline do Hero"),
    ("vitraNativeBackBoot", "back nativo (R1/R2)"),
    ("vitraOpenGuide", "abrir guia EPG (R4)"),
    ("vitraConsumeNav", "caixa postal de navegacao (R4)"),
    ("function startMini() {", "mini player (R4)"),
    ("heroWallpaperFailed", "controle de wallpaper (R5)"),
]
for token, label in pres:
    chk("preservado: %s" % label, token in idx)
for nm, s in players:
    chk("%s: sem painel de brilho (R1)" % nm, "sun:" not in s and "vol:" not in s)
    chk("%s: EPG/barra R4 preservados" % nm,
        "bottom:64px" in s and "@media(max-height:440px){" in s and "vitraBackToGuide" in s)

print("\n=== RESULTADO R5 ===")
if fails:
    print("%d FALHAS:" % len(fails))
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("TODOS OS CHECKS DA RODADA 5 OK (%s)" % FINAL)
print("sha256 final: %s" % hashlib.sha256(open(final, "rb").read()).hexdigest())
