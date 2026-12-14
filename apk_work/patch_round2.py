#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rodada 2 de ajustes sobre os assets do VITRA-PLAYER.

  2. Hero: sem capas, so wallpaper esticado; busca unificada com o sistema
     usado nas telas de detalhe (ensureBackdrop / get_vod_info / TVMaze / iTunes).
  3. Logos de canais: uma unica implementacao de logoFor() + channelLogoURL()
     (campos alternativos, objetos aninhados, URLs relativas ao host da lista)
     para todas as telas, com fallback sempre presente.
  4. Filmes e Series usam o MESMO icone de coracao SVG dos Canais.
  5. Tela preta com circulo de loading ate o conteudo entrar de fato;
     sem aviso de "esticar" e sem textos nos botoes de play/pause.
  6. EPG: autoplay no painel superior ao selecionar o canal; barra de pastas
     com a mesma largura dos botoes de canal e centralizada.

Todas as substituicoes exigem ocorrencia unica (falha rapido se o HTML mudar).
"""
import re


def sub1(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("[round2] %s: esperava 1 ocorrencia, achou %d" % (label, n))
    return text.replace(old, new, 1)


def must(text, token, label):
    if text.count(token) < 1:
        raise RuntimeError("[round2] ancora ausente: " + label)


# ---------------------------------------------------------------------------
# CSS / HTML compartilhados
# ---------------------------------------------------------------------------
INDEX_EXTRA_CSS = """
/* === Rodada 2: carregamento em tela preta (mobile / TV / todas as telas) === */
#vitra-boot{position:fixed;top:0;right:0;bottom:0;left:0;z-index:99999;background:#000;display:flex;align-items:center;justify-content:center}
#vitra-boot[hidden]{display:none!important}
.vitra-boot-spin{width:56px;height:56px;border:4px solid rgba(255,255,255,.18);border-top-color:#FFFFFF;border-radius:50%;animation:vitra-boot-spin .9s linear infinite}
@keyframes vitra-boot-spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
/* Coracao unificado: filmes/series usam o mesmo SVG dos canais. */
.watch-heart{display:flex;align-items:center;justify-content:center}
.watch-heart svg{display:block;fill:transparent;width:19px;height:19px}
.watch-heart.is-favorite svg{fill:currentColor}
/* Fallback de logo sempre legivel quando a imagem do provedor falha. */
.channel-logo .logo-fallback{display:flex;align-items:center;justify-content:center;height:100%;width:100%}
.channel-logo img{width:auto;height:auto;max-width:100%;max-height:100%;object-fit:contain}
"""

PLAYER_BOOT_CSS = """
/* === Rodada 2: tela preta + circulo de loading ate o conteudo entrar === */
#bootOverlay{position:fixed;top:0;right:0;bottom:0;left:0;z-index:9999;background:#000;display:flex;align-items:center;justify-content:center}
#bootOverlay[hidden]{display:none!important}
.boot-spinner{width:56px;height:56px;border:4px solid rgba(255,255,255,.18);border-top-color:#FFFFFF;border-radius:50%;animation:boot-spin .9s linear infinite}
@keyframes boot-spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
#app.is-booting #ui,#app.is-booting #menuLayer{visibility:hidden;opacity:0}
"""

# Script autocontido, inserido DEPOIS do IIFE principal: funciona tanto na
# copia standalone (formatada) quanto no primePage embutido (minificado).
PLAYER_BOOT_SCRIPT = """<script>
/* Rodada 2: tela preta com circulo de loading ate o conteudo entrar de fato.
   Cobre canais, filmes e series, no mobile e nas telas de TV. */
(function () {
  "use strict";
  var ov = document.getElementById("bootOverlay"), root = document.getElementById("app");
  var done = false, timer = 0;
  function show() {
    done = false;
    if (ov) ov.hidden = false;
    if (root) root.classList.add("is-booting");
    clearTimeout(timer);
    timer = setTimeout(hide, 12000);
  }
  function hide() {
    if (done) return;
    done = true;
    clearTimeout(timer);
    if (ov) ov.hidden = true;
    if (root) root.classList.remove("is-booting");
  }
  timer = setTimeout(hide, 12000);
  /* player nativo: a bridge chama window.VitraPrimeStart */
  var start = window.VitraPrimeStart;
  if (typeof start === "function") {
    window.VitraPrimeStart = function (d) { show(); return start(d); };
  }
  /* player em iframe: o IIFE recebe a mensagem vitra-player-start */
  window.addEventListener("message", function (e) {
    if (e.source === window.parent && e.data && e.data.type === "vitra-player-start") show();
  });
  var v = document.getElementById("video");
  if (v) {
    v.addEventListener("playing", hide);
    v.addEventListener("loadeddata", hide);
    v.addEventListener("error", hide);
  }
  /* player nativo nao dispara eventos no <video>: usa o snapshot da bridge */
  var tick = setInterval(function () {
    try {
      var b = window.VitraPlayback;
      if (b && typeof b.snapshot === "function") {
        var s = JSON.parse(b.snapshot());
        if (s && !s.paused) hide();
      } else if (v && !v.paused && v.readyState >= 2) hide();
    } catch (err) {}
    if (done) clearInterval(tick);
  }, 500);
  window.VitraBootHide = hide;
})();
</script>
"""

# ---------------------------------------------------------------------------
# Item 3: resolucao de logo unificada
# ---------------------------------------------------------------------------
LOGO_HELPER = """/* Logo do canal: mesma resolucao em todas as telas/aparelhos.
   Aceita campos alternativos do provedor, objetos aninhados, arrays,
   URLs protocolo-relativas e caminhos relativos ao host da lista. */
function channelLogoURL(info, session) {
  if (!info || typeof info !== "object") return "";
  var scopes = [info, info.info, info.movie_data, info.data, info.raw];
  var keys = ["image", "stream_icon", "stream_icon_big", "logo", "logo_url",
              "logo_big", "tvg-logo", "tvg_logo", "tvg-logo-small",
              "channel_logo", "icon", "thumbnail"];
  var host = session && session.host ? String(session.host) : "";
  for (var s = 0; s < scopes.length; s++) {
    var scope = scopes[s];
    if (!scope || typeof scope !== "object") continue;
    for (var k = 0; k < keys.length; k++) {
      var v = scope[keys[k]];
      if (Array.isArray(v)) {
        var pick = "";
        for (var j = 0; j < v.length; j++) {
          if (typeof v[j] === "string" && v[j].trim()) { pick = v[j]; break; }
        }
        v = pick;
      }
      if (typeof v !== "string" || !v.trim()) continue;
      v = v.trim();
      if (v.indexOf("//") === 0) v = "https:" + v;
      else if (v.indexOf("/") === 0) {
        if (/^\\/[\\w-]+\\.(jpe?g|png|webp|gif|svg)$/i.test(v)) v = "https://image.tmdb.org/t/p/original" + v;
        else if (host) { try { v = new URL(v, host.replace(/\\/?$/, "/")).href; } catch (e) { continue; } }
      }
      var ok = safeURL(v);
      if (ok) return ok;
    }
  }
  return "";
}
"""

LOGOFOR_NEW = """function logoFor(c) {
  const url = channelLogoURL(c, app.session), fallback = logo(c.logo, c);
  if (!url) return fallback;
  return '<div class="channel-logo"><img src="' + esc(url) + '" referrerpolicy="no-referrer" alt="" onerror="this.hidden=true;this.nextElementSibling.hidden=false"><span class="logo-fallback" hidden>' + fallback + "</span></div>";
}"""

LOGOFOR_OLD = """function logoFor(c) {
  return c.image ? '<div class="lg"><img src="'.concat(esc(c.image), '" alt="" style="max-width:100%;max-height:100%;object-fit:contain" onerror="this.style.display=\\'none\\'"></div>') : logo(c.logo, c);
}"""

LOGOFOR_OVERRIDE = """logoFor = (c) => {
  const url = safeURL(c.image || ""), fallback = logo(c.logo, c);
  return url ? '<div class="channel-logo"><img src="'.concat(esc(url), '" referrerpolicy="no-referrer" alt="" onerror="this.hidden=true;this.nextElementSibling.hidden=false"><span class="logo-fallback" hidden>').concat(fallback, "</span></div>") : fallback;
};"""

HERO_NEW = """function heroWallpaper(item, position) {
  const demo = app.mode === "demo", key = item ? backdropKey(item, "movie") : "";
  const localIndex = demo ? position % 4 : 0;
  const local = '<img class="hero-local" data-hero-local="' + localIndex + '" src="' + heroLocalURL(localIndex) + '" alt="">';
  const remote = !demo && key ? heroImages.get(key) : null;
  const known = !demo && key ? readBackdrop(key) || safeURL((item && item.backdrop) || "") || (remote ? remote.url : "") : "";
  const landscape = '<img class="landscape-img" referrerpolicy="no-referrer" alt=""' + (known ? ' src="' + esc(known) + '"' : "") + '>';
  return '<div class="backdrop-art hero-wallpaper"' + (key ? ' data-hero-key="' + esc(key) + '" data-backdrop-key="' + esc(key) + '"' : "") + '>' + local + landscape + '</div>';
}"""


# ---------------------------------------------------------------------------
# INDEX.HTML
# ---------------------------------------------------------------------------
def patch_index_round2(text, report):
    # ---------------- item 2: Hero / wallpaper ----------------
    # (a) heroWallpaper(): sem capas, somente wallpaper + fallback local.
    text, n = re.subn(
        r"function heroWallpaper\(item, position\) \{.*?\n\}",
        lambda m: HERO_NEW, text, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError("[round2] heroWallpaper() nao encontrada")
    report.append("Hero: removidas capas (hero-poster/hero-poster-bg); so wallpaper")
    report.append("Hero: data-backdrop-key para usar o mesmo ensureBackdrop das telas")

    # (b) CSS do Hero: fundo preto limpo, sem regras de capa.
    text = sub1(text,
        "#hero .hero-wallpaper{z-index:0;animation:none;background:radial-gradient(ellipse at 75% 24%,#464951 0%,#24262b 44%,#131519 100%)}",
        "#hero .hero-wallpaper{z-index:0;animation:none;background:#000}",
        "css fundo hero")
    text = sub1(text,
        '#hero .hero-wallpaper .hero-poster{width:58%;left:auto;right:6%;object-fit:contain;object-position:right center}\n',
        '', "css hero-poster")
    text = sub1(text,
        '#hero .hero-wallpaper .hero-poster-bg{object-fit:cover;filter:blur(24px) brightness(.45);transform:scale(1.08)}\n',
        '', "css hero-poster-bg")
    text = sub1(text,
        "#hero .hero-wallpaper.landscape .hero-poster,#hero .hero-wallpaper.landscape .hero-poster-bg,#hero .hero-wallpaper.landscape .hero-local{visibility:hidden}",
        "#hero .hero-wallpaper.landscape .hero-local{visibility:hidden}",
        "css hero landscape")
    report.append("Hero: CSS sem capas, fundo preto e wallpaper esticado (object-fit:cover)")

    # (c) aceita QUALQUER wallpaper carregado (antes so aceitava ratio >= 1.4).
    text = sub1(text,
        '    box.classList.toggle("landscape", img.naturalHeight > 0 && img.naturalWidth / img.naturalHeight >= 1.4);',
        '    box.classList.toggle("landscape", img.naturalHeight > 0);',
        "showHeroImage ratio")
    text = sub1(text,
        '      el.classList.toggle("landscape", image.naturalHeight > 0 && image.naturalWidth / image.naturalHeight >= 1.4);',
        '      el.classList.toggle("landscape", image.naturalHeight > 0);',
        "applyBackdrop ratio")
    report.append("Hero: exibe qualquer wallpaper valido (sem filtro de proporcao)")

    # (d) mesma logica de busca das telas de detalhe quando o provedor nao manda
    #     backdrop: ensureBackdrop() -> get_vod_info + TVMaze/iTunes + cache.
    text = sub1(text,
        '    if (app.session !== session) return "";\n',
        '''    if (!url) {
      // Mesmo sistema de wallpaper das demais telas (padrao mobile):
      // ensureBackdrop() -> get_vod_info + TVMaze/iTunes + cache "backdrops".
      await ensureBackdrop(item, "movie", true);
      url = readBackdrop(key) || safeURL(item.backdrop || "");
    }
    if (app.session !== session) return "";
''',
        "fetchHeroWallpaper fallback")
    report.append("Hero: busca de wallpaper unificada com ensureBackdrop()")

    # ---------------- item 3: logos dos canais ----------------
    text = sub1(text, LOGOFOR_OLD, LOGO_HELPER + "\n" + LOGOFOR_NEW, "logoFor unificado")
    text = sub1(text, LOGOFOR_OVERRIDE,
                "/* logoFor unificado: ver definicao acima (uma unica logica para todas as telas) */",
                "remove override do logoFor")
    report.append("Logos: channelLogoURL() + logoFor() unico com fallback")

    text = sub1(text,
        'image: safeURL(x.stream_icon), cat: cat(lm, x.category_id)',
        'image: channelLogoURL(x, app.session), raw: x, cat: cat(lm, x.category_id)',
        "installXtream live logo")
    report.append("Logos Xtream: campos alternativos + URLs relativas ao host")

    text = sub1(text,
        'image: attr("tvg-logo"), epgId: attr("tvg-id")',
        'image: attr("tvg-logo") || attr("tvg_logo") || attr("logo") || attr("tvg-logo-small"), epgId: attr("tvg-id")',
        "parseM3U tvg-logo")
    text = sub1(text,
        'image: safeURL(info.image), epgId: info.epgId',
        'image: channelLogoURL(info, null), raw: info, epgId: info.epgId',
        "parseM3U channel logo")
    report.append("Logos M3U: tvg-logo/tvg_logo/logo + mesma resolucao de URL")

    # ---------------- item 4: coracao unificado ----------------
    text = sub1(text,
        """const watchHeart = (type, index, saved) => '<button class="watch-heart" data-f data-k="save-'.concat(type, "-").concat(index, '" data-a="watchtoggle" data-kind="').concat(type, '" data-v="').concat(index, '" aria-label="').concat(saved ? "Remover da" : "Adicionar à", ' Watch List" title="').concat(saved ? "Remover da" : "Adicionar à", ' Watch List">').concat(saved ? "♥" : "♡", "</button>");""",
        """const watchHeart = (type, index, saved) => '<button class="watch-heart'.concat(saved ? " is-favorite" : "", '" data-f data-k="save-').concat(type, "-").concat(index, '" data-a="watchtoggle" data-kind="').concat(type, '" data-v="').concat(index, '" aria-label="').concat(saved ? "Remover da" : "Adicionar à", ' Watch List" title="').concat(saved ? "Remover da" : "Adicionar à", ' Watch List">').concat(ic("heart", 19, 2.2), "</button>");""",
        "watchHeart icone")
    report.append("Coracao: Filmes/Series passam a usar ic(\"heart\") dos Canais")

    # ---------------- item 6: EPG ----------------
    text = sub1(text,
        '  if (state.screen !== "epg" || !state.ch || confirmedGuideChannel !== state.ch.id || $("#player").classList.contains("on")) return;',
        '  if (state.screen !== "epg" || !state.ch || $("#player").classList.contains("on")) return;',
        "startMini gate")
    # ACT.epgselect fica INTOCADO: remover o gate de startMini() ja garante
    # autoplay no 1o clique, preservando o 2o clique = player completo.
    must(text, "ACT.epgselect = (t) => {", "ACT.epgselect intacto")
    report.append("EPG: autoplay no painel superior no 1o clique (gate removido)")

    text = sub1(text,
        '.epg-folder-row{height:42px;width:50%;display:flex;align-items:center}',
        '.epg-folder-row{height:42px;width:50%;display:flex;align-items:center;justify-content:center}',
        "css epg-folder-row")
    text = sub1(text,
        '.epg-folder{height:36px;max-width:100%;padding:0 16px;',
        '.epg-folder{height:36px;width:100%;max-width:100%;box-sizing:border-box;text-align:center;padding:0 16px;',
        "css epg-folder")
    report.append("EPG: barra de pastas com largura dos botoes de canal e centralizada")

    # ---------------- item 5: loading em tela preta (index) ----------------
    text = sub1(text, "</style>", INDEX_EXTRA_CSS + "\n</style>", "css index round2")
    text = sub1(text,
        '<script>\nfunction flatMapList',
        '<div id="vitra-boot" hidden><div class="vitra-boot-spin"></div></div>\n<script>\nfunction flatMapList',
        "html vitra-boot")
    text = sub1(text,
        "function openPrimeBrowser(url, context, items, index) {",
        """let vitraBootTimer = 0;
function showVitraBoot() {
  const b = $("#vitra-boot");
  if (b) b.hidden = false;
  clearTimeout(vitraBootTimer);
  vitraBootTimer = setTimeout(hideVitraBoot, 12000);
}
function hideVitraBoot() {
  clearTimeout(vitraBootTimer);
  const b = $("#vitra-boot");
  if (b) b.hidden = true;
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) hideVitraBoot(); });
window.addEventListener("focus", hideVitraBoot);
function openPrimeBrowser(url, context, items, index) {""",
        "helpers vitra-boot")
    text = sub1(text,
        """function openPrimeBrowser(url, context, items, index) {
  const p = $("#player");""",
        """function openPrimeBrowser(url, context, items, index) {
  showVitraBoot();
  const p = $("#player");""",
        "openPrimeBrowser show")
    text = sub1(text,
        '  frame.onload = () => frame.contentWindow.postMessage({ type: "vitra-player-start", data: { ...context, url, items, index, tvLayout: tvLayoutEnabled() } }, "*");',
        '  frame.onload = () => { frame.contentWindow.postMessage({ type: "vitra-player-start", data: { ...context, url, items, index, tvLayout: tvLayoutEnabled() } }, "*"); hideVitraBoot(); };',
        "frame.onload hide")
    text = sub1(text,
        """playURL = (url, title) => {
  if (!url) {
    toast("Este item de demonstração não possui vídeo.");
    return;
  }
  playerReturnElement = cur();""",
        """playURL = (url, title) => {
  if (!url) {
    toast("Este item de demonstração não possui vídeo.");
    return;
  }
  showVitraBoot();
  playerReturnElement = cur();""",
        "playURL show")
    text = sub1(text,
        """  if (app.player === "external") {
    if (window.VitraAndroid) window.VitraAndroid.openExternal(url);""",
        """  if (app.player === "external") {
    hideVitraBoot();
    if (window.VitraAndroid) window.VitraAndroid.openExternal(url);""",
        "playURL external hide")
    text = sub1(text,
        """    else native.play(url, playerText(title));
    return;""",
        """    else native.play(url, playerText(title));
    setTimeout(hideVitraBoot, 2500);
    return;""",
        "playURL native hide")
    report.append("Loading: tela preta + circulo no index (mobile/TV, todas as telas)")

    # ---------------- validacoes ----------------
    if 'class="hero-poster' in text:
        raise RuntimeError("[round2] ainda ha capas no Hero")
    if text.count("function logoFor(") != 1 or "logoFor = (c)" in text:
        raise RuntimeError("[round2] logoFor nao esta unificado")
    if 'watchHeart' in text and 'saved ? "♥" : "♡"' in text:
        raise RuntimeError("[round2] coracao texto ainda presente")
    if "confirmedGuideChannel !== state.ch.id" in text:
        raise RuntimeError("[round2] gate de autoplay do EPG ainda presente")
    return text, report


# ---------------------------------------------------------------------------
# PRIMEON-PLAYER.HTML (aplicado tambem ao primePage embutido)
# ---------------------------------------------------------------------------
def patch_player_round2(text, report):
    # (a) CSS da tela preta + spinner (identico nas duas copias)
    text = sub1(text, "</style>", PLAYER_BOOT_CSS + "\n</style>", "css boot player")

    # (b) overlay no body (ultimo filho de #app, acima de #ui/#menuLayer)
    text = sub1(text,
        '  <div id="toast"></div>\n</div>\n<script>',
        '  <div id="toast"></div>\n  <div id="bootOverlay"><div class="boot-spinner"></div></div>\n</div>\n<script>',
        "html bootOverlay")

    # (c) script autocontido no fim do body — independe da formatacao do IIFE
    text = sub1(text, "</body>", PLAYER_BOOT_SCRIPT + "</body>", "script boot")
    report.append("Player: tela preta + circulo de loading ate playing/snapshot (todos os modos)")

    # (d) sem aviso de "esticar" (aceita as duas formatacoes do CSS/JS)
    text, n = re.subn(
        r'(?m)^[ \t]*toast\("Proporção: "[^\n]*\);[ \t]*\n', '', text, count=1)
    if n != 1:
        raise RuntimeError("[round2] toast de proporcao nao encontrado")
    report.append("Player: removido aviso de proporcao 'Esticar'")

    # (e) play/pause sem textos: remove os toasts e os labels -10s/+10s
    text = sub1(text, 'toast("Reproduzindo");', '', "toast Reproduzindo")
    text = sub1(text, 'toast("Pausado");', '', "toast Pausado")
    text = sub1(text, "<span>-10s</span>", "", "texto -10s")
    text = sub1(text, "<span>+10s</span>", "", "texto +10s")
    report.append("Player: play/pause sem textos (apenas icone)")

    if '"Esticar"' in text:
        raise RuntimeError("[round2] aviso de Esticar ainda presente")
    if "toast(\"Reproduzindo\")" in text or "toast(\"Pausado\")" in text:
        raise RuntimeError("[round2] toast de play/pause ainda presente")
    if "<span>-10s</span>" in text or "<span>+10s</span>" in text:
        raise RuntimeError("[round2] textos -10s/+10s ainda presentes")
    return text, report
