#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validacao da rodada 3 (11 criterios) + assinatura identica a build v2."""
import base64
import hashlib
import os
import re
import struct
import zipfile

FINAL = os.environ.get("VITRA_APK", "VITRA-Player-3.0.4-corrigido-v4.apk")
PREV = os.environ.get("VITRA_PREV_APK", "VITRA-Player-3.0.4-corrigido-v2.apk")
ORIG = "dropbox/VITRA-Player.apk"
STANDALONE = "assets-corrigidos"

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
players = [("primeon-player.html", pl), ("primePage embutido", emb)]

print("=== 0) MESMA CHAVE / ATUALIZACAO DIRETA ===")
new_certs = cert_from_v2(open(FINAL, "rb").read())
old_certs = cert_from_v2(open(PREV, "rb").read())
chk("v2 + v3 presentes", sorted(i for i, _ in new_certs) == [0x7109871A, 0xF05368C0])
chk("certificados identicos a v2", dict(new_certs) == dict(old_certs))
from cryptography.hazmat.primitives.serialization import pkcs12, Encoding  # noqa: E402
k, c, _ = pkcs12.load_key_and_certificates(
    open("signing/vitra-release-key.p12", "rb").read(), b"vitra2026")
der = c.public_bytes(Encoding.DER)
chk("assinado com signing/vitra-release-key.p12", all(d == der for _, d in new_certs))
chk("SHA256 do certificado = a22711fc...",
    hashlib.sha256(der).hexdigest() ==
    "a22711fc13cd2c710d6e5a4b758fb20f24cb46d893232906753c057ad51f8983")
chk("mesmo certificado no v1 (.RSA)", der in z.read("META-INF/VITRA-TE.RSA"))

import logging  # noqa: E402
logging.disable(logging.CRITICAL)
try:
    from loguru import logger
    logger.remove()
except ImportError:
    pass
from androguard.core.apk import APK  # noqa: E402
a = APK(FINAL)
chk("package/versao/targetSdk inalterados",
    a.get_package() == "br.com.vitraplayer"
    and a.get_androidversion_name() == "3.0.4"
    and str(a.get_target_sdk_version()) == "34")
o = zipfile.ZipFile(ORIG)
chk("307 entradas na mesma ordem", z.namelist() == o.namelist() and len(z.namelist()) == 307)
changed = sorted(n for n in o.namelist() if o.read(n) != z.read(n))
chk("apenas 2 assets + 3 assinaturas mudaram", changed == sorted([
    "assets/index.html", "assets/primeon-player.html",
    "META-INF/MANIFEST.MF", "META-INF/VITRA-TE.SF", "META-INF/VITRA-TE.RSA"]))
for n in ["AndroidManifest.xml", "resources.arsc", "classes.dex",
          "classes2.dex", "classes3.dex"]:
    chk("%s byte-identico" % n, o.read(n) == z.read(n))
chk("assets-corrigidos == assets do APK",
    z.read("assets/index.html") == open(STANDALONE + "/index.html", "rb").read()
    and z.read("assets/primeon-player.html") == open(STANDALONE + "/primeon-player.html", "rb").read())
chk("CSS do primePage == CSS standalone",
    emb[emb.find("<style>"):emb.find("</style>")] == pl[pl.find("<style>"):pl.find("</style>")])
for nm, s in [("index.html", idx)] + players:
    css = s[s.find("<style>"):s.find("</style>")]
    chk("%s: 0 'inset:'" % nm, len(re.findall(r"(?<![-\w])inset\s*:", css)) == 0)

print("\n=== 1) HERO EM CONTA PAGA (SEM DEMO / SEM REPETIDOS) ===")
chk("objetos demo catalogados", "const DEMO_MOVIE_OBJECTS = new Set(demoM);" in idx)
chk("wallpaper local apenas no demo",
    'const local = demo ? \'<img class="hero-local"' in idx
    and 'if (local && app.mode === "demo")' in idx)
chk("normalizacao de titulos (L)/ano/sufixos", "function heroTitleKey(item)" in idx
    and "\\(\\s*(?:l|leg|legendado|dublado|dub|hd|sd|4k|full|original)" in idx)
chk("chave de capa/imagem", "function heroImageKey(item)" in idx)
chk("dedupe por nome + mesma capa", "function dedupeHeroMovies(list)" in idx
    and "names.has(nk)" in idx and "images.has(u)" in idx and "function heroImageList(item)" in idx
    and "DEMO_MOVIE_OBJECTS.has(item)" in idx)
chk("Hero usa lista dedupe de filmes distintos (R5: filtrada por wallpaper)",
    "heroCandidates = dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0]));" in idx)

print("\n=== 2) FOCO D-PAD SEGUE CONTORNO / BORDAS ===")
chk("index: anel interno sem transform/scale (R5: box-shadow adaptativo)",
    "[data-f]:focus," in idx and "transform:none!important;" in idx
    and "outline:none!important;" in idx
    and "box-shadow:inset 0 0 0 2.5px #FFFFFF," in idx)
for nm, s in players:
    chk("%s: foco no contorno do botao/card" % nm,
        ".focusable:focus{outline:none!important;box-shadow:inset 0 0 0 2px rgba(255,255,255,.92)" in s)

print("\n=== 3) EPG: SELECAO AUTOPLAY NO MINI PLAYER ===")
m = re.search(r"function selectGuide\(c\) \{(.*?)\n\}", idx, re.S)
chk("selectGuide chama scheduleMini()", bool(m) and "scheduleMini();" in m.group(1))
chk("ACT.epgselect (rodada 2) intacto",
    "  selectGuide(c);\n  confirmedGuideChannel = c.id;\n  scheduleMini();" in idx)
chk("startMini sem gate de 2o clique",
    'if (state.screen !== "epg" || !state.ch || $("#player").classList.contains("on")) return;' in idx)

print("\n=== 4) PLAYER: 2 GUIAS POR VEZ, SEM CORTAR SELECAO ===")
for nm, s in players:
    chk("%s: GUIDE_SIZE = 2" % nm, "GUIDE_SIZE = 2" in s)
    chk("%s: janela fixa de 2 linhas" % nm,
        "#epgRows,#channelRows{flex:none;height:84px;max-height:84px;min-height:84px;overflow:hidden" in s
        and ".guide-row{position:relative;box-sizing:border-box;height:40px" in s)
    chk("%s: renderiza exatamente 2 linhas" % nm,
        "for (let i = 0; i < GUIDE_SIZE; i++)" in s and "guideRender(" in s)
    chk("%s: D-pad percorre a janela sem clipar" % nm,
        'classList.contains("guide-row")' in s and "guideStep(id, list, make, dir)" in s)
    chk("%s: botoes up/down andam 1 guia" % nm,
        'guideStep("epgRows", MOCK.live.epg || [], epgMakeRow, -1)' in s
        and 'guideStep("channelRows", playbackData.items || [], channelMakeRow, 1)' in s)

print("\n=== 5) LISTA DE CANAIS NO CANTO ESQUERDO ===")
for nm, s in players:
    chk("%s: painel a esquerda com proporcao do EPG (R4)" % nm,
        "#channelPanel{position:absolute;left:20px;right:auto;bottom:64px;width:340px;" in s
        and "max-height:none;z-index:2" in s
        and "#epgPanel{position:absolute;right:20px;bottom:64px;width:340px;" in s)
    chk("%s: botao LISTA DE CANAIS volta ao guia EPG (R4)" % nm,
        "LISTA DE CANAIS" in s and "vitraBackToGuide" in s
        and 'localStorage.setItem("vitraNav", "epg")' in s
        and '"vitra-player-close", goto: "epg"' in s)

print("\n=== 6) TROCA DE CANAL: SO LOADING; PRETO APENAS NO 1o ===")
chk("index: overlay transparente de troca",
    "#vitra-switch{position:fixed;top:0;right:0;bottom:0;left:0;width:100%;height:100%;z-index:99998;background:transparent;" in idx)
chk("index: tela preta condicionada ao 1o canal",
    "if (black) black.hidden = switching;" in idx
    and "if (spinner) spinner.hidden = !switching;" in idx
    and "vitraLastOpenSwitch = switching;" in idx)
chk("index: iframe recebe channelSwitch",
    "channelSwitch: vitraLastOpenSwitch" in idx)
chk("index: player nativo marcado como aberto",
    "vitraNativePlaying = true;" in idx and "vitraPlaybackOpen = true;" in idx)
for nm, s in players:
    chk("%s: overlay de troca transparente" % nm,
        "#switchOverlay{position:fixed;top:0;right:0;bottom:0;left:0;width:100%;height:100%;z-index:9998;background:transparent;" in s)
    chk("%s: preto apenas no primeiro start" % nm,
        "if (ov) ov.hidden = !first;" in s and "if (sw) sw.hidden = first;" in s
        and "var first = !started && !isSwitch;" in s)
    chk("%s: troca nativa dispara loading leve" % nm,
        "window.VitraBootShow = show;" in s
        and "window.VitraBootShow)window.VitraBootShow(true)" in s)

print("\n=== 7) DETALHES + WATCH LIST ANTES DE TODOS ===")
chk("capa separada das informacoes",
    ".detail-layout{gap:48px" in idx
    and ".detail-copy{flex:1;min-width:0;padding-left:32px;border-left:1px solid rgba(255,255,255,.18)}" in idx)
chk("pasta Watch List em Filmes (antes de TODOS)",
    'data-a="mcat" data-v="WATCH LIST"' in idx
    and "return wl + MPILLS.map" in idx)
chk("pasta Watch List em Series (antes de Todas)",
    'data-a="scat" data-v="Watch List"' in idx
    and "return wl + SPILLS.map" in idx)
chk("filtro Watch List funcional em Filmes/Series",
    "function isWatchListCat(v)" in idx
    and "function watchListTitles(ty)" in idx
    and "if (isWatchListCat(state.mCat))" in idx
    and "if (isWatchListCat(state.sCat))" in idx)

print("\n=== 8) QR CODE CLICAVEL NO MOBILE, ESTATICO NA TV ===")
chk("link decodificado do QR", 'const QR_LINK = "https://wa.link/dlcvup";' in idx)
chk("deteccao mobile vs TV/Box",
    "function vitraQrClickable()" in idx
    and "if (tvLayoutEnabled() || tvDevice()) return false;" in idx
    and "/Mobile|iPhone|iPad|iPod|Android.*Mobile/i.test(ua)" in idx)
chk("QR clicavel apenas no celular",
    'class="qr-link" data-f data-k="qr" data-a="qrlink"' in idx
    and 'class="qr-static"' in idx)
chk("acao de abrir o link", "ACT.qrlink = () =>" in idx
    and "vitraOpenExternal(QR_LINK)" in idx)
chk("CSS do QR clicavel", ".qr-link{display:block;width:100%;height:100%;border-radius:12px;cursor:pointer}" in idx)

print("\n=== 9) CACHE DA LISTA: ENTRADA INSTANTANEA ===")
chk("cache em blocos para o limite do WebView",
    "const VITRA_CACHE_CHUNK = 800000;" in idx
    and "function vitraCacheWrite(key, text)" in idx
    and "function vitraCacheRead(key)" in idx)
chk("snapshot de canais/filmes/series/pastas/EPG",
    "function savePlaylistCache(kind)" in idx
    and "ch: slim(CH), m: M.slice(), s: S.slice()" in idx
    and "cats: CATS.slice(), mpills: MPILLS.slice(), spills: SPILLS.slice()" in idx
    and "xml: app.xml || {}" in idx)
chk("cache gravado no Xtream/M3U/EPG",
    'savePlaylistCache("xtream")' in idx
    and 'savePlaylistCache("m3u")' in idx
    and "  savePlaylistCache();\n}" in idx)
chk("restore instantaneo antes do splash sumir",
    "function installCachedCatalog(c)" in idx
    and "const cachedList = readPlaylistCache(account && account.host, account && account.user);" in idx
    and "go(\"home\", { noPush: true });\n    finish(true);" in idx)
chk("refresh silencioso em background",
    "function refreshCachedCatalogInBackground()" in idx
    and "await loadXtream();" in idx
    and "if (app.epgURL) await loadXML" in idx)
chk("demo/disconnect limpam ponteiro do cache",
    idx.count('localStorage.removeItem("vitra.playlist.last")') >= 2)

print("\n=== 10) LISTAS SALVAS: BORDAS NAO CORTADAS (MOBILE + TV) ===")
chk("overlay/box com espaco para a borda",
    ".saved-overlay{padding:24px;box-sizing:border-box}" in idx
    and ".saved-box{width:680px;max-width:100%;height:500px;max-height:100%;box-sizing:border-box;overflow:visible;padding:30px 36px}" in idx)
chk("itens com padding e largura integral",
    ".saved-items{left:30px;right:30px;top:108px;bottom:84px;padding:10px 12px 14px;box-sizing:border-box;overflow-x:hidden;overflow-y:auto}" in idx
    and ".saved-item{width:100%;margin:0 0 12px;box-sizing:border-box}" in idx)
chk("ajuste TV", "html.tv-layout .saved-overlay{padding:5%}" in idx)
chk("ajuste mobile", "@media(max-width:820px){" in idx
    and ".saved-box{width:100%;height:100%;padding:20px 18px;border-radius:22px}" in idx)

print("\n=== 11) CANAIS RECENTES: BORDAS NAO CORTADAS ===")
chk("scroll da Home sem corte lateral",
    "#s-home .recent-scroll{overflow-x:hidden;overflow-y:auto;padding:8px 12px 12px 8px;margin:0;box-sizing:border-box;scroll-padding:10px}" in idx)
chk("card recente com margem para o anel de foco",
    "#s-home .recent-scroll .rc{width:calc(100% - 8px);margin:0 4px 11px;box-sizing:border-box}" in idx
    and "#s-home .recent-scroll .rc:focus{transform:none}" in idx)

print("\n=== RESULTADO ===")
if fails:
    print("FALHAS: %d" % len(fails))
    for f in fails:
        print("  - " + f)
    raise SystemExit(1)
print("RODADA 3: TODOS OS 11 CRITERIOS + ASSINATURA OK")
