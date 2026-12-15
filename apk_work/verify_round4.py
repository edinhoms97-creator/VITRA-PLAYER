#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador da rodada 4 — 5 pontos do usuario + logos de canais.

1) Mini player na TV: rect validado + engine nativo (Media3) exclusivo
2) Troca/carga de canais SEM tela preta (so o circulo de loading)
3) EPG • PROGRAMAcaO e barra inferior separados/espacados do controle central
4) Botao "Lista de Canais" no player volta ao guia EPG do app
5) Hero sem tela preta (capa interina + preload + descarte de falhas)
+) Logos dos canais: multiplas candidatas + retry + fallback
Preserva tudo das rodadas 1-3 (307 entradas, mesmas assinaturas, identidade).
Uso: VITRA_APK=<final.apk> VITRA_PREV_APK=<v3.apk> python3 apk_work/verify_round4.py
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v4.apk")
PREV = os.environ.get("VITRA_PREV_APK", "VITRA-Player-3.0.4-corrigido-v3.apk")

SIGS = ("META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA")

fails = []


def chk(name, cond):
    print(("  [OK]   " if cond else "  [FALHA] ") + name)
    if not cond:
        fails.append(name)


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


final = os.path.join(ROOT, FINAL)
prev = os.path.join(ROOT, PREV)
print("=== RODADA 4 — verificacao de %s ===" % FINAL)

zf = zipfile.ZipFile(final)
names = zf.namelist()

# ---------------------------------------------------------------------------
print("\n== 0) identidade / instalavel por cima (mesma chave) ==")
import logging  # noqa: E402
logging.disable(logging.CRITICAL)
try:
    from loguru import logger
    logger.remove()
except ImportError:
    pass
from androguard.core.apk import APK  # noqa: E402
a = APK(final)
chk("package/versao/targetSdk preservados (atualizacao direta)",
    a.get_package() == "br.com.vitraplayer"
    and a.get_androidversion_name() == "3.0.4"
    and str(a.get_target_sdk_version()) == "34")
chk("307 entradas (identicas ao original)", len(names) == 307)
chk("assinado v1 (MANIFEST/SF/RSA)", all(n in names for n in SIGS))
raw = open(final, "rb").read()
new_certs = cert_from_v2(raw)
chk("rebuild v1+v2+v3 (blocos 0x7109871A e 0xF05368C0)",
    sorted(i for i, _ in new_certs) == [0x7109871A, 0xF05368C0]
    and raw.find(b"APK Sig Block 42") != -1)
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding  # noqa: E402
_k, _c, _ = pkcs12.load_key_and_certificates(
    open(os.path.join(ROOT, "signing", "vitra-release-key.p12"), "rb").read(), b"vitra2026")
_keystore_der = _c.public_bytes(Encoding.DER)
chk("certificado == vitra-release-key.p12 (atualizacao por cima)",
    all(d == _keystore_der for _, d in new_certs))
print("     SHA256 do cert:", hashlib.sha256(_keystore_der).hexdigest())

if os.path.exists(prev):
    zp = zipfile.ZipFile(prev)
    old_certs = cert_from_v2(open(prev, "rb").read())
    chk("certificados v2/v3 identicos ao %s" % os.path.basename(prev),
        dict(new_certs) == dict(old_certs))
    n_diff = sum(1 for n in names if zp.read(n) != zf.read(n))
    _diff = set(n for n in names if zp.read(n) != zf.read(n))
    chk("diff limitado aos assets + assinaturas (%d)" % n_diff,
        set(SIGS) <= _diff <= set(SIGS) | {"assets/index.html", "assets/primeon-player.html"})
else:
    print("  (aviso) APK anterior nao encontrado: %s" % PREV)

idx = zf.read("assets/index.html").decode("utf8")
pl = zf.read("assets/primeon-player.html").decode("utf8")
m = re.search(r"const primePage = \"([A-Za-z0-9+/=]+)\"", idx)
emb = base64.b64decode(m.group(1)).decode("utf8")
players = [("primeon-player.html", pl), ("primePage embutido", emb)]

# ---------------------------------------------------------------------------
print("\n== 1) MINI PLAYER NA TV: ENGINE NATIVO (MEDIA3) COM RECT VALIDADO ==")
chk("fallback 16:9 sem aspect-ratio dentro do @supports not",
    "#s-epg .mini .mimg {width:calc((150px - 20px) * 16 / 9)}" in idx
    and "@supports not (aspect-ratio: 1 / 1)" in idx)
chk("startMini valida o rect (caixa colapsada 0x0)",
    "if (r.width < 48 || r.height < 27)" in idx
    and "const cr = card ? card.getBoundingClientRect() : r;" in idx
    and "r = { left: cr.left + 10, top: cr.top + 10, width: h * 16 / 9, height: h };" in idx)
chk("startMini envia inteiros arredondados ao playMini",
    "window.VitraAndroid.playMini(url, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height));" in idx)
chk("playMini nativo e o caminho primario (Media3), <video> so como fallback",
    idx.index('typeof window.VitraAndroid.playMini === "function"')
    < idx.index('let v = $("#epg-video");')
    and 'v.id = "epg-video";' in idx)
chk("playMini protegido por try/catch (WebView sem bridge nao quebra)",
    "VitraAndroid.playMini(url, Math.round" in idx and "catch (e) {" in idx)
chk("fit re-posiciona o mini apos reencaixe do layout",
    "const fitWithMini = fit;" in idx and "fit = () => {" in idx
    and "miniTimer = setTimeout(startMini, 250);" in idx)
chk("scheduleMini preservado (rAF + 450ms)",
    "function scheduleMini() {" in idx and "miniTimer = setTimeout(startMini, 450);" in idx)

# ---------------------------------------------------------------------------
print("\n== 2) CARREGAMENTO/TROCA DE CANAIS SEM TELA PRETA ==")
chk("index: #vitra-boot com fundo transparente (so circulo)",
    "#vitra-boot{position:fixed;top:0;right:0;bottom:0;left:0;z-index:99999;background:transparent;" in idx)
for nm, s in players:
    chk("%s: #bootOverlay com fundo transparente (so circulo)" % nm,
        "#bootOverlay{position:fixed;top:0;right:0;bottom:0;left:0;z-index:9999;background:transparent;" in s)
    chk("%s: fundos de carga do player transparentes (body/wrap/mediaWrap)" % nm,
        "html,body{height:100%;background:transparent;overflow:hidden;" in s
        and "max-width:100%;max-height:100%;overflow:hidden;background:transparent;user-select:none;" in s
        and "#mediaWrap{position:absolute;top:0;right:0;bottom:0;left:0;display:flex;align-items:center;justify-content:center;background:transparent}" in s)
chk("index: troca de canal nunca mostra preto (logica R3 preservada)",
    "if (black) black.hidden = switching;" in idx)

# ---------------------------------------------------------------------------
print("\n== 3) EPG / BARRA INFERIOR SEPARADOS DO CONTROLE CENTRAL ==")
for nm, s in players:
    chk("%s: paineis colados no rodape, 340px, sem altura maxima" % nm,
        "#epgPanel{position:absolute;right:20px;bottom:64px;width:340px;max-width:calc(100% - 40px);max-height:none;z-index:2;" in s
        and "#channelPanel{position:absolute;left:20px;right:auto;bottom:64px;width:340px;max-width:calc(100% - 40px);max-height:none;z-index:2;" in s)
    chk("%s: linha do EPG compacta" % nm,
        ".epg-row{padding:5px 10px;border-radius:9px;font-size:12px;color:var(--txt);cursor:pointer;outline:none}" in s)
    chk("%s: cabecalho/titulo compactos" % nm,
        "#epgHead{display:flex;flex:none;align-items:center;padding:5px 12px 3px;min-width:0}" in s
        and ".epg-title{font-weight:700;font-size:13px;white-space:nowrap}" in s)
    chk("%s: barra inferior e botoes menores" % nm,
        "gap:10px;\n  padding:11px 18px;background:transparent}" in s
        and ".btn{display:inline-flex;align-items:center;gap:8px;padding:8px 15px;border-radius:999px;" in s
        and "font-size:13px;font-weight:600" in s)
    chk("%s: telas baixas (celular paisagem/TV) com folga real" % nm,
        "@media(max-height:440px){" in s
        and "#epgPanel,#channelPanel{bottom:54px}" in s
        and "#epgRows,#channelRows{height:68px;max-height:68px;min-height:68px}" in s
        and ".guide-row{height:32px}" in s
        and "#centerZone .roundCtrl.big{width:52px;height:52px}" in s
        and ".btn{padding:6px 13px;font-size:12px}" in s)
    chk("%s: janela de 2 guias preservada (R3, sem clipar)" % nm,
        "#epgRows,#channelRows{flex:none;height:84px;max-height:84px;min-height:84px;overflow:hidden" in s
        and ".guide-row{position:relative;box-sizing:border-box;height:40px" in s
        and "GUIDE_SIZE = 2" in s)

# ---------------------------------------------------------------------------
print("\n== 4) LISTA DE CANAIS VOLTA AO GUIA EPG DO APP ==")
for nm, s in players:
    chk("%s: interceptador de captura do botao" % nm,
        "document.addEventListener(\"click\", function (e) {" in s
        and "}, true);" in s
        and 'toUpperCase().indexOf("LISTA DE CANAIS") === -1' in s)
    chk("%s: backToGuide fecha o player nativo / postMessage goto=epg" % nm,
        "window.VitraPlayback.close()" in s
        and 'window.parent.postMessage({ type: "vitra-player-close", goto: "epg" }, "*");' in s
        and 'localStorage.setItem("vitraNav", "epg")' in s)
chk("index: vitraOpenGuide navega/focaliza o guia",
    "function vitraOpenGuide() {" in idx and "focusEl(row);" in idx
    and 'go("epg")' in idx)
chk("index: vitraConsumeNav le e limpa a caixa postal",
    "function vitraConsumeNav() {" in idx
    and 'window.localStorage.getItem("vitraNav")' in idx
    and 'window.localStorage.removeItem("vitraNav")' in idx)
chk("index: caixa postal consumida em visibilitychange/focus/back",
    "vitraResetPlayback(); vitraConsumeNav(); } });" in idx
    and "hideVitraBoot(); vitraConsumeNav(); });" in idx
    and "vitraConsumeNav();\n  return vitraNativeBackBoot" in idx)
chk("index: iframe pode pedir goto=epg",
    '((_a = event.data) == null ? void 0 : _a.goto) === "epg") vitraOpenGuide();' in idx)

# ---------------------------------------------------------------------------
print("\n== 5) HERO SEM TELA PRETA + PRELOAD DE WALLPAPERS ==")
chk("fundo do hero nunca #000 (gradiente)",
    "#hero .hero-wallpaper{z-index:0;animation:none;background:linear-gradient(125deg,#24272e,#31353d 55%,#202329)}" in idx
    and "#hero .hero-wallpaper{z-index:0;animation:none;background:#000}" not in idx)
chk("shimmer do hero nunca #000",
    ".hero-wallpaper{background:linear-gradient(110deg,#24272e,#31353d,#24272e);" in idx)
chk("capa interina do hero (hero-cover) com blur",
    ".hero-wallpaper .hero-cover{display:block;width:100%;height:100%;object-fit:cover;object-position:center;filter:blur(14px) brightness(.55) saturate(.95);transform:scale(1.12)}" in idx
    and ".hero-wallpaper.landscape .hero-cover{display:none}" in idx)
m = re.search(r"function heroWallpaper\(item, position\) \{.*?\n\}", idx, re.S)
chk("heroWallpaper emite local + cover + landscape",
    bool(m) and "hero-cover" in m.group(0) and "+ cover + landscape +" in m.group(0))
chk("preload em background dos proximos wallpapers",
    "for (let hi = 1; hi <= 5 && hi < list.length; hi++)" in idx
    and "fetchHeroWallpaper(list[(state.heroI + hi) % list.length][0]);" in idx)
chk("falhas de wallpaper continuam sendo descartadas (verifyLandscape)",
    "function verifyLandscape(url, strict = false)" in idx
    and 'verifyLandscape(url) ? url : ""' in idx)

# ---------------------------------------------------------------------------
print("\n== 6) LOGOS DOS CANAIS NOS CARDS ==")
chk("channelLogoList com varios campos candidatos",
    "function channelLogoList(info, session) {" in idx
    and '"tvg-logo-small"' in idx and '"station_image"' in idx and '"channel_logo"' in idx)
chk("variantes http<->https por candidata",
    "function channelLogoVariants(u) {" in idx and 'out.push("https://" + u.slice(7));' in idx)
chk("normalizacao (aspas, barras, lixo) + resolucao relativa ao host",
    "function channelLogoJunk(v) {" in idx
    and 'new URL(v, host.replace(/\\/?$/, "/")).href' in idx
    and '"https://image.tmdb.org/t/p/original" + v' in idx)
chk("logoFor emite alternativas (data-alts) com retry (vitraLogoFail)",
    'data-alts="' in idx and "window.vitraLogoFail = function (img) {" in idx
    and 'img.setAttribute("data-retried", "1");' in idx
    and "}, 2200);" in idx)
chk("fallback visual so em ultimo caso (logo-fallback hidden)",
    '<span class="logo-fallback" hidden>' in idx)

# ---------------------------------------------------------------------------
print("\n== 7) PRESERVACAO DAS RODADAS 1-3 ==")
pres = [
    ("function coverCandidate(", "capa alternativa (coverCandidate)"),
    ('coverCandidate(x, ["stream_icon"])', "VOD: coverCandidate stream_icon"),
    ('coverCandidate(e, ["movie_image"])', "episodios: coverCandidate movie_image"),
    ("offline</b>", "offline"),
    ("DEMO_HERO_IMAGES", "Hero wallpapers"),
    ("heroBackdropURLs", "Hero wallpapers (backdrops)"),
    ('storage.get("accounts"', "persistencia de login"),
    ("function dedupeHeroMovies(list)", "dedupe do Hero"),
    ("heroCandidates = dedupeHeroMovies(sortedHomeMovies())", "pipeline do Hero"),
    ("const DEMO_MOVIE_OBJECTS = new Set(demoM);", "filtro de demos"),
    ("function showVitraBoot()", "boot show"),
    ("function hideVitraBoot()", "boot hide"),
    ("vitraNativeBackBoot", "back nativo (R1/R2)"),
    ("if (black) black.hidden = switching;", "troca sem preto (R3)"),
    ("if (spinner) spinner.hidden = !switching;", "spinner na troca (R3)"),
    ("inset 0 0 0 2.5px #FFFFFF", "anel de foco adaptativo (R5)"),
    ("channel-logo", "estilo de logo dos canais"),
]
for token, label in pres:
    chk("preservado: %s" % label, token in idx)
for nm, s in players:
    chk("%s: sem painel de brilho (R1 preservado)" % nm,
        "sun:" not in s and "vol:" not in s and 'id="dim"' not in s)
    chk("%s: botao VOLTAR nativo preservado (R1)" % nm,
        "backBtn" in s and "NATIVE.close()" in s)
    chk("%s: API de volume nativa preservada (R1)" % nm,
        "playbackSnapshot.volume" in s and "NATIVE.setVolume" in s)
    chk("%s: play/pause sem texto (R3) e z-index do centro (R2)" % nm,
        "▶" not in s and "#centerZone{z-index:4}" in s)

print("\n=== RESULTADO R4 ===")
if fails:
    print("%d FALHAS:" % len(fails))
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("TODOS OS CHECKS DA RODADA 4 OK (%s)" % FINAL)
print("sha256 final: %s" % sha256(final))
