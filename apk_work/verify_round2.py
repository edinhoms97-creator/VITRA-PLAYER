#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validacao da rodada 2 sobre o APK release final + assinatura identica."""
import base64
import hashlib
import os
import re
import struct
import zipfile

FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v4.apk")
# Build anterior, mantida no repositorio para comparar a assinatura.
PREV = os.environ.get("VITRA_PREV_APK", "VITRA-Player-3.0.4-corrigido-v2.apk")

fails = []


def chk(label, cond):
    print(("  OK   " if cond else "  FAIL ") + label)
    if not cond:
        fails.append(label)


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


z = zipfile.ZipFile(FINAL)
idx = z.read("assets/index.html").decode("utf8")
pl = z.read("assets/primeon-player.html").decode("utf8")
emb = base64.b64decode(
    re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', idx).group(1)
).decode("utf8")

print("=== 1) MESMA ASSINATURA (atualizacao direta) ===")
new_certs = cert_from_v2(open(FINAL, "rb").read())
old_certs = cert_from_v2(open(PREV, "rb").read())
chk("v2 + v3 presentes no APK novo", sorted(i for i, _ in new_certs) == [0x7109871A, 0xF05368C0])
chk("certificados v2/v3 identicos a build anterior",
    dict(new_certs) == dict(old_certs))
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding  # noqa: E402
k, c, _ = pkcs12.load_key_and_certificates(
    open("signing/vitra-release-key.p12", "rb").read(), b"vitra2026")
keystore_der = c.public_bytes(Encoding.DER)
chk("APK assinado com signing/vitra-release-key.p12",
    all(d == keystore_der for _, d in new_certs))
print("     SHA256 do cert:", hashlib.sha256(keystore_der).hexdigest())
rsa_der = z.read("META-INF/VITRA-TE.RSA")
chk("mesmo certificado no v1 (PKCS#7 .RSA)", keystore_der in rsa_der)
import logging  # noqa: E402
logging.disable(logging.CRITICAL)
try:
    from loguru import logger
    logger.remove()
except ImportError:
    pass
from androguard.core.apk import APK  # noqa: E402
a = APK(FINAL)
chk("package/versao/targetSdk preservados (atualizacao direta)",
    a.get_package() == "br.com.vitraplayer"
    and a.get_androidversion_name() == "3.0.4"
    and str(a.get_target_sdk_version()) == "34")

print("\n=== 2) HERO / WALLPAPER (sem capas, wallpaper esticado) ===")
chk("sem hero-poster / hero-poster-bg no HTML",
    'class="hero-poster' not in idx and "hero-poster-bg" not in idx)
chk("sem regras CSS de capa no Hero",
    "#hero .hero-wallpaper .hero-poster" not in idx)
chk("heroWallpaper() so gera hero-local + landscape-img",
    re.search(r"function heroWallpaper\(item, position\) \{(.*?)\n\}", idx, re.S)
    and "landscape-img" in re.search(r"function heroWallpaper\(item, position\) \{(.*?)\n\}", idx, re.S).group(1))
chk("Hero usa object-fit:cover (esticado limpo)",
    ".hero-wallpaper .landscape-img{display:block;width:100%;height:100%;object-fit:cover" in idx)
chk("Hero nunca com fundo preto (gradiente R4)", "#hero .hero-wallpaper{z-index:0;animation:none;background:linear-gradient(125deg,#24272e,#31353d 55%,#202329)}" in idx)
chk("hero-local escondido quando wallpaper carrega",
    "#hero .hero-wallpaper.landscape .hero-local{visibility:hidden}" in idx)
chk("sem filtro de proporcao para exibir wallpaper",
    'box.classList.toggle("landscape", img.naturalHeight > 0)' in idx
    and 'el.classList.toggle("landscape", image.naturalHeight > 0)' in idx)
chk("busca unificada com ensureBackdrop() (padrao mobile)",
    'await ensureBackdrop(item, "movie", true);' in idx
    and 'url = readBackdrop(key) || safeURL(item.backdrop || "");' in idx)
chk("data-backdrop-key liga Hero ao mesmo sistema",
    'data-backdrop-key="' in idx and "[data-backdrop-key]" in idx)
chk("sistema de wallpapers preservado",
    all(t in idx for t in ["heroBackdropURLs", "DEMO_HERO_IMAGES",
                           "updateVisibleBackdrop", "heroLocalURL"]))

print("\n=== 3) LOGOS DOS CANAIS (mesma logica em todas as telas) ===")
chk("uma unica implementacao de logoFor()",
    idx.count("function logoFor(") == 1 and "logoFor = (c)" not in idx)
chk("channelLogoURL() definido", "function channelLogoURL(info, session)" in idx)
chk("logoFor() usa a lista de logos + fallback",
    'let urls = channelLogoList(c, app.session);' in idx
    and 'const fallback = logo(c.logo, c);' in idx
    and 'class="logo-fallback" hidden' in idx)
chk("Xtream: logo resolvido de campos alternativos (Stick TV primeiro)",
    'image: safeURL(x.stream_icon) || channelLogoURL(x, app.session), raw: x' in idx)
chk("M3U: tvg-logo e aliases",
    'image: attr("tvg-logo") || attr("tvg_logo") || attr("logo") || attr("tvg-logo-small")' in idx
    and 'image: safeURL(info.image) || channelLogoURL(info, null), raw: info' in idx)
chk("aliases de provedor cobertos",
    all('"%s"' % k in idx for k in ["stream_icon", "stream_icon_big", "logo_url",
                                   "tvg_logo", "channel_logo", "icon", "thumbnail"]))
chk("URLs relativas resolvidas contra o host",
    'new URL(v, host.replace(' in idx and '"https:" + v' in idx)
chk("CSS do fallback de logo", ".channel-logo .logo-fallback{display:flex" in idx)

print("\n=== 4) ICONE DE CORACAO UNIFICADO ===")
chk("watchHeart usa ic(\"heart\", 19, 2.2)",
    '.concat(ic("heart", 19, 2.2), "</button>")' in idx)
chk("sem coracao de texto ♥/♡ em watchHeart",
    'saved ? "♥" : "♡"' not in idx)
chk("estado favorito via classe is-favorite",
    'class="watch-heart\'.concat(saved ? " is-favorite" : ""' in idx)
chk("Canais continuam com o mesmo ic(\"heart\", 19, 2.2)",
    'ic("heart", 19, 2.2)' in idx and 'class="fav-button ' in idx)
chk("CSS svg do coracao", ".watch-heart.is-favorite svg{fill:currentColor}" in idx)

print("\n=== 5) TELA PRETA + LOADING / CONTROLES LIMPOS ===")
chk("index: overlay preto + circulo",
    '<div id="vitra-boot" hidden><div class="vitra-boot-spin"></div></div>' in idx
    and "@keyframes vitra-boot-spin" in idx)
chk("index: show/hide + eventos de seguranca",
    all(t in idx for t in ["function showVitraBoot()", "function hideVitraBoot()",
                           "visibilitychange", 'hideVitraBoot(); vitraConsumeNav(); });']))
chk("index: overlay em playURL (mobile/TV, canais/filmes/series)",
    "  showVitraBoot();\n  playerReturnElement = cur();" in idx)
chk("index: overlay escondido em iframe/nativo/externo",
    "hideVitraBoot(); };" in idx and "setTimeout(hideVitraBoot, 2500)" in idx
    and "    hideVitraBoot();\n    if (window.VitraAndroid)" in idx)
for nm, s in [("primeon-player.html", pl), ("primePage embutido", emb)]:
    chk("%s: overlay + spinner + tela preta" % nm,
        re.search(r'<div id="bootOverlay"(?: hidden)?><div class="boot-spinner"></div></div>', s) is not None
        and "@keyframes boot-spin" in s and "#bootOverlay{" in s)
    chk("%s: controles escondidos enquanto carrega" % nm,
        "#app.is-booting #ui" in s)
    chk("%s: dispara no start nativo e no iframe" % nm,
        "window.VitraPrimeStart = function (d) { show(); return start(d); }" in s
        and 'e.data.type === "vitra-player-start"' in s)
    chk("%s: esconde em playing/snapshot + timeout" % nm,
        'v.addEventListener("playing", hide)' in s
        and "JSON.parse(b.snapshot())" in s
        and "setTimeout(hide, 12000)" in s)
    chk("%s: sem aviso 'Esticar'" % nm,
        '"Esticar"' not in s and 'toast("Proporção: "' not in s)
    chk("%s: play/pause so com icone" % nm,
        'toast("Reproduzindo")' not in s and 'toast("Pausado")' not in s
        and "<span>-10s</span>" not in s and "<span>+10s</span>" not in s)

print("\n=== 6) EPG: AUTOPLAY + BARRA DE PASTAS ===")
chk("startMini() sem gate de segundo clique",
    'if (state.screen !== "epg" || !state.ch || $("#player").classList.contains("on")) return;' in idx)
chk("ACT.epgselect intacto (1o clique autoplay, 2o player completo)",
    """  selectGuide(c);
  confirmedGuideChannel = c.id;
  scheduleMini();""" in idx)
chk("selectGuide -> updateGuide -> scheduleMini intactos",
    "scheduleMini();" in idx and "function updateGuide(c)" in idx)
chk("barra de pastas centralizada",
    ".epg-folder-row{height:42px;width:50%;display:flex;align-items:center;justify-content:center}" in idx)
chk("botao de pasta com largura dos botoes de canal",
    ".epg-folder{height:36px;width:100%;max-width:100%;box-sizing:border-box;text-align:center" in idx)
for nm, s in [("primeon-player.html", pl), ("primePage embutido", emb)]:
    chk("%s: EPG mais baixo (bottom:64px / 340px, R4)" % nm,
        "bottom:64px;width:340px;max-width:calc(100% - 40px);max-height:none;z-index:2" in s)
    chk("%s: play/pause nunca coberto (z-index)" % nm,
        "#centerZone{z-index:4}" in s)
    chk("%s: mobile com EPG flexivel (R4)" % nm,
        "@media(max-width:620px){#epgPanel{bottom:56px;max-height:none}" in s)

print("\n=== RESULTADO ===")
if fails:
    print("FALHAS: %d" % len(fails))
    for f in fails:
        print("  - " + f)
    raise SystemExit(1)
print("RODADA 2: TODOS OS CRITERIOS OK")
