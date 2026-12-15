#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 6 — wallpaper real no banner da tela de detalhes
(filmes e series), mesma resolucao do app/hero, mobile e TV.
Uso: VITRA_APK=<final.apk> VITRA_PREV_APK=<v5.apk> python3 apk_work/verify_round6.py
"""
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


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v6.apk")
PREV = os.environ.get("VITRA_PREV_APK", "VITRA-Player-3.0.4-corrigido-v5.apk")
SIGS = ("META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA")

fails = []


def chk(name, cond):
    print(("  [OK]   " if cond else "  [FALHA] ") + name)
    if not cond:
        fails.append(name)


final = os.path.join(ROOT, FINAL)
prev = os.path.join(ROOT, PREV)
print("=== RODADA 6 — verificacao de %s ===" % FINAL)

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

print("\n== 1) WALLPAPER NO BANNER DOS DETALHES (FILMES E SERIES) ==")
chk("backdropArtwork injetado nos detalhes de filme E serie",
    'SCREENS.mdetail = () => movieDetailOriginal()' in idx
    and 'backdropArtwork(state.mv, "movie", "detail-backdrop")' in idx
    and 'backdropArtwork(state.sr, "series", "detail-backdrop")' in idx)
chk("render usa o wallpaper ja conhecido (cache/candidatas)",
    'known = readBackdrop(key) || safeURL(item.tmdbBackdrop || "") || (item.heroArtwork && item.heroArtwork[0]) || safeURL(item.backdrop || "") || heroBackdropURLs(item)[0] || appWallpaperSrc(key);' in idx)
chk("busca com a resolucao do app/hero (heroArtwork + heroBackdropURLs)",
    "...(item.heroArtwork || []), ...heroBackdropURLs(item)].filter(Boolean);" in idx
    and "if (await verifyLandscape(url)) {" in idx)
chk("get_vod_info cobre info E movie_data (campos alternativos/TMDB)",
    "heroBackdropURLs(result && result.info), ...heroBackdropURLs(result && result.movie_data)" in idx
    and "backdropCandidate(result && result.info), backdropCandidate(result && result.movie_data)" in idx)
chk("banner com wallpaper mais presente (opacity .45) e mask de legibilidade",
    "height:245px;opacity:.45;mask-image:linear-gradient(90deg,transparent 10%,black 70%)" in idx)
chk("wallpaper carregado substitui a capa borrada (classe landscape)",
    ".backdrop-art.landscape .poster-main,.backdrop-art.landscape .poster-blur{display:none}" in idx
    and ".backdrop-art.landscape .landscape-img{display:block}" in idx)
chk("busca disparada ao entrar nas telas (go/rerender)",
    "const goBackdrop = go;" in idx and "const rerenderBackdrop = rerender;" in idx
    and 'else if (state.screen === "mdetail" && !app.movieLoading && (app.mode !== "xtream" || (state.mv && state.mv._infoLoaded))) ensureBackdrop(state.mv, "movie");' in idx
    and 'else if (state.screen === "sdetail"' in idx)

print("\n== 2) PRESERVACAO R1-R5 ==")
pres = [
    ("function coverCandidate(", "capa alternativa (coverCandidate)"),
    ("heroHasWallpaper", "Hero so com wallpaper (R5)"),
    ("heroWallpaperFailed", "falha tira do Hero (R5)"),
    ("vitraKeepStream", "continuidade (R5)"),
    ("playChConfirm", "cliques do EPG (R5)"),
    ("vitraOpenGuide", "abrir guia EPG (R4)"),
    ("function startMini() {", "mini player (R4)"),
    ("outline:none!important;", "foco adaptativo (R5)"),
    ("vitraMiniAlive", "stream vivo (R5)"),
]
for token, label in pres:
    chk("preservado: %s" % label, token in idx)
chk("logos R5 preservados (Stick TV primeiro)",
    'image: safeURL(x.stream_icon) || channelLogoURL(x, app.session), raw: x' in idx)

print("\n=== RESULTADO R6 ===")
if fails:
    print("%d FALHAS:" % len(fails))
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("TODOS OS CHECKS DA RODADA 6 OK (%s)" % FINAL)
print("sha256 final: %s" % hashlib.sha256(open(final, "rb").read()).hexdigest())
