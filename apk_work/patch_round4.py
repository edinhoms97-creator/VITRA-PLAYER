#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rodada 4 — 5 pontos do usuario + logos de canais nos cards.

Aplicado DEPOIS de patch_assets.py (rodada 1), patch_round2.py (rodada 2) e
patch_round3.py (rodada 3). As substituicoes exigem ocorrencia unica (sub1),
para falhar alto se o HTML/JS de origem mudar.

1) Mini player na TV: surface nativo (Media3 via VitraAndroid.playMini) com
   rect validado/recalculado + fallback <video> so quando a bridge falta.
2) Carregamento de canais: SEM tela preta — apenas o circulo de loading
   (overlays #vitra-boot / #bootOverlay ficam com fundo transparente).
3) Proporcao/espacamento: painel do EPG compacto, barra inferior menor e
   folga real entre controle central, painel e barra (media max-height:440px).
4) "Lista de Canais" no player: volta para a tela de guia EPG do app
   (postMessage com goto=epg no iframe; caixa postal localStorage no player
   nativo, consumida pelo app em visibilitychange/focus/vitraNativeBack).
5) Hero sem tela preta: capa do filme como fundo interino, wallpaper so entra
   quando carrega de verdade; falhas sao descartadas; pre-carregamento em
   segundo plano dos proximos itens.
+) Logos dos canais: lista de candidatas por canal (varios campos + variantes
   http/https), retry automatico e fallback visual so em ultimo caso.
"""
import re


def sub1(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("[round4] %s: esperava 1 ocorrencia, achou %d" % (label, n))
    return text.replace(old, new, 1)


# ---------------------------------------------------------------------------
# Ancoras exatas (capturadas do bundle) e substituicoes
# ---------------------------------------------------------------------------
OLD_STARTMINI = 'function startMini() {\n  if (state.screen !== "epg" || !state.ch || $("#player").classList.contains("on")) return;\n  const box = $("#epg-video-box");\n  if (!box) return;\n  const r = box.getBoundingClientRect(), url = state.ch.url;\n  if (!url) {\n    stopMini();\n    return;\n  }\n  if (window.VitraAndroid && typeof window.VitraAndroid.playMini === "function") {\n    window.VitraAndroid.playMini(url, r.left, r.top, r.width, r.height);\n    miniURL = url;\n  } else {\n    const v = $("#epg-video");\n    if (v && (miniURL !== url || !v.getAttribute("src"))) {\n      v.src = url;\n      v.muted = false;\n      miniURL = url;\n      const playing = v.play();\n      if (playing && playing.catch) playing.catch(() => {\n        const status = $("#mini-status");\n        if (status) status.textContent = "Toque no vídeo para iniciar o áudio.";\n      });\n    }\n  }\n}'
OLD_HERO_WALLPAPER = 'function heroWallpaper(item, position) {\n  const demo = app.mode === "demo", key = item ? backdropKey(item, "movie") : "";\n  const localIndex = demo ? position % 4 : 0;\n  /* Conta paga: nenhum wallpaper/arquivo do modo demonstracao. */\n  const local = demo ? \'<img class="hero-local" data-hero-local="\' + localIndex + \'" src="\' + heroLocalURL(localIndex) + \'" alt="">\' : "";\n  const remote = !demo && key ? heroImages.get(key) : null;\n  const known = !demo && key ? readBackdrop(key) || safeURL((item && item.backdrop) || "") || (remote ? remote.url : "") : "";\n  const landscape = \'<img class="landscape-img" referrerpolicy="no-referrer" alt=""\' + (known ? \' src="\' + esc(known) + \'"\' : "") + \'>\';\n  return \'<div class="backdrop-art hero-wallpaper"\' + (key ? \' data-hero-key="\' + esc(key) + \'" data-backdrop-key="\' + esc(key) + \'"\' : "") + \'>\' + local + landscape + \'</div>\';\n}'
OLD_LOGO_FOR = 'function logoFor(c) {\n  const url = channelLogoURL(c, app.session), fallback = logo(c.logo, c);\n  if (!url) return fallback;\n  return \'<div class="channel-logo"><img src="\' + esc(url) + \'" referrerpolicy="no-referrer" alt="" onerror="this.hidden=true;this.nextElementSibling.hidden=false"><span class="logo-fallback" hidden>\' + fallback + "</span></div>";\n}'
OLD_CHANNEL_LOGO_URL = 'function channelLogoURL(info, session) {\n  if (!info || typeof info !== "object") return "";\n  var scopes = [info, info.info, info.movie_data, info.data, info.raw];\n  var keys = ["image", "stream_icon", "stream_icon_big", "logo", "logo_url",\n              "logo_big", "tvg-logo", "tvg_logo", "tvg-logo-small",\n              "channel_logo", "icon", "thumbnail"];\n  var host = session && session.host ? String(session.host) : "";\n  for (var s = 0; s < scopes.length; s++) {\n    var scope = scopes[s];\n    if (!scope || typeof scope !== "object") continue;\n    for (var k = 0; k < keys.length; k++) {\n      var v = scope[keys[k]];\n      if (Array.isArray(v)) {\n        var pick = "";\n        for (var j = 0; j < v.length; j++) {\n          if (typeof v[j] === "string" && v[j].trim()) { pick = v[j]; break; }\n        }\n        v = pick;\n      }\n      if (typeof v !== "string" || !v.trim()) continue;\n      v = v.trim();\n      if (v.indexOf("//") === 0) v = "https:" + v;\n      else if (v.indexOf("/") === 0) {\n        if (/^\\/[\\w-]+\\.(jpe?g|png|webp|gif|svg)$/i.test(v)) v = "https://image.tmdb.org/t/p/original" + v;\n        else if (host) { try { v = new URL(v, host.replace(/\\/?$/, "/")).href; } catch (e) { continue; } }\n      }\n      var ok = safeURL(v);\n      if (ok) return ok;\n    }\n  }\n  return "";\n}'

NEW_STARTMINI = 'function startMini() {\n  if (state.screen !== "epg" || !state.ch || $("#player").classList.contains("on")) return;\n  const box = $("#epg-video-box");\n  if (!box) return;\n  const url = state.ch.url;\n  if (!url) {\n    stopMini();\n    return;\n  }\n  /* Rodada 4: o mini player roda EXCLUSIVAMENTE no engine nativo (Media3 via\n     VitraAndroid.playMini) quando disponivel. O CSS da caixa usa aspect-ratio\n     e, em WebViews antigas de TV, ela colapsa para 0x0 e o surface nativo\n     vira invisivel — o rect e validado/recalculado antes de enviar. */\n  let r = box.getBoundingClientRect();\n  if (r.width < 48 || r.height < 27) {\n    const card = box.closest ? box.closest(".mini") : null;\n    const cr = card ? card.getBoundingClientRect() : r;\n    const h = Math.max(60, cr.height - 20);\n    r = { left: cr.left + 10, top: cr.top + 10, width: h * 16 / 9, height: h };\n  }\n  if (window.VitraAndroid && typeof window.VitraAndroid.playMini === "function") {\n    try {\n      window.VitraAndroid.playMini(url, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height));\n      miniURL = url;\n      return;\n    } catch (e) {\n    }\n  }\n  let v = $("#epg-video");\n  if (!v) {\n    v = document.createElement("video");\n    v.id = "epg-video";\n    v.setAttribute("playsinline", "");\n    v.autoplay = true;\n    box.insertBefore(v, box.firstChild);\n  }\n  if (miniURL !== url || !v.getAttribute("src")) {\n    v.src = url;\n    v.muted = false;\n    miniURL = url;\n    const playing = v.play();\n    if (playing && playing.catch) playing.catch(() => {\n      v.muted = true;\n      const retry = v.play();\n      if (retry && retry.catch) retry.catch(() => {\n        const status = $("#mini-status");\n        if (status) status.textContent = "Toque no vídeo para iniciar o áudio.";\n      });\n    });\n  }\n}'
NEW_HERO_WALLPAPER = 'function heroWallpaper(item, position) {\n  const demo = app.mode === "demo", key = item ? backdropKey(item, "movie") : "";\n  const localIndex = demo ? position % 4 : 0;\n  /* Conta paga: nenhum wallpaper/arquivo do modo demonstracao. */\n  const local = demo ? \'<img class="hero-local" data-hero-local="\' + localIndex + \'" src="\' + heroLocalURL(localIndex) + \'" alt="">\' : "";\n  const remote = !demo && key ? heroImages.get(key) : null;\n  const known = !demo && key ? readBackdrop(key) || safeURL((item && item.backdrop) || "") || (remote ? remote.url : "") : "";\n  const coverURL = !demo && item ? safeURL(String(item.img || item.cover || "")) : "";\n  const cover = coverURL ? \'<img class="hero-cover" referrerpolicy="no-referrer" alt="" src="\' + esc(coverURL) + \'" onerror="this.hidden=true">\' : "";\n  const landscape = \'<img class="landscape-img" referrerpolicy="no-referrer" alt=""\' + (known ? \' src="\' + esc(known) + \'"\' : "") + \'>\';\n  return \'<div class="backdrop-art hero-wallpaper"\' + (key ? \' data-hero-key="\' + esc(key) + \'" data-backdrop-key="\' + esc(key) + \'"\' : "") + \'>\' + local + cover + landscape + \'</div>\';\n}'
NEW_LOGO = 'function channelLogoJunk(v) {\n  return !v || /^(n\\/?a|null|none|undefined|-|\\/|#)$/i.test(v);\n}\nfunction channelLogoVariants(u) {\n  const out = [u];\n  if (u.indexOf("http://") === 0) out.push("https://" + u.slice(7));\n  else if (u.indexOf("https://") === 0) out.push("http://" + u.slice(8));\n  return out;\n}\nfunction channelLogoList(info, session) {\n  if (!info || typeof info !== "object") return [];\n  const scopes = [info, info.info, info.movie_data, info.data, info.raw];\n  const keys = ["image", "stream_icon", "stream_icon_big", "logo", "logo_url",\n    "logo_big", "logo_small", "tvg-logo", "tvg_logo", "tvg-logo-small",\n    "channel_logo", "icon", "icon_url", "img", "img_url", "thumbnail", "station_image"];\n  const host = session && session.host ? String(session.host) : "";\n  const out = [], seen = {};\n  const push = (u) => {\n    const vs = channelLogoVariants(u);\n    for (let i = 0; i < vs.length && out.length < 4; i++) {\n      if (!seen[vs[i]]) {\n        seen[vs[i]] = 1;\n        out.push(vs[i]);\n      }\n    }\n  };\n  for (let s = 0; s < scopes.length && out.length < 4; s++) {\n    const scope = scopes[s];\n    if (!scope || typeof scope !== "object") continue;\n    for (let k = 0; k < keys.length && out.length < 4; k++) {\n      let v = scope[keys[k]];\n      if (Array.isArray(v)) {\n        let pick = "";\n        for (let j = 0; j < v.length; j++) {\n          if (typeof v[j] === "string" && v[j].trim()) {\n            pick = v[j];\n            break;\n          }\n        }\n        v = pick;\n      }\n      if (typeof v !== "string") continue;\n      v = v.trim().replace(/^["\']|["\']$/g, "").replace(/\\\\+/g, "/").replace(/[\\r\\n\\t]+/g, "").trim();\n      if (channelLogoJunk(v)) continue;\n      if (v.indexOf("//") === 0) v = "https:" + v;\n      else if (v.indexOf("/") === 0) {\n        if (/^\\/[\\w-]+\\.(jpe?g|png|webp|gif|svg)$/i.test(v)) v = "https://image.tmdb.org/t/p/original" + v;\n        else if (host) {\n          try {\n            v = new URL(v, host.replace(/\\/?$/, "/")).href;\n          } catch (e) {\n            continue;\n          }\n        }\n      } else if (host && !/^[a-z][a-z0-9+.\\-]*:/i.test(v)) {\n        try {\n          v = new URL(v, host.replace(/\\/?$/, "/")).href;\n        } catch (e) {\n          continue;\n        }\n      }\n      const ok = safeURL(v);\n      if (ok) push(ok);\n    }\n  }\n  return out;\n}\nfunction channelLogoURL(info, session) {\n  const list = channelLogoList(info, session);\n  return list.length ? list[0] : "";\n}'
NEW_LOGO_FOR = 'function logoFor(c) {\n  const urls = channelLogoList(c, app.session), fallback = logo(c.logo, c);\n  if (!urls.length) return fallback;\n  return \'<div class="channel-logo"><img src="\' + esc(urls[0]) + \'" data-alts="\' + esc(urls.slice(1).join("|")) + \'" referrerpolicy="no-referrer" alt="" onerror="vitraLogoFail(this)"><span class="logo-fallback" hidden>\' + fallback + "</span></div>";\n}\nwindow.vitraLogoFail = function (img) {\n  const alts = String(img.getAttribute("data-alts") || "").split("|").filter(Boolean);\n  if (alts.length) {\n    img.setAttribute("data-alts", alts.slice(1).join("|"));\n    img.src = alts[0];\n    return;\n  }\n  if (!img.getAttribute("data-retried")) {\n    img.setAttribute("data-retried", "1");\n    setTimeout(function () {\n      try {\n        const s = img.getAttribute("src");\n        if (s) {\n          img.removeAttribute("src");\n          img.src = s;\n        }\n      } catch (e) {\n      }\n    }, 2200);\n    return;\n  }\n  img.hidden = true;\n  if (img.nextElementSibling) img.nextElementSibling.hidden = false;\n};'
NEW_SCHEDULE = 'function scheduleMini() {\n  requestAnimationFrame(startMini);\n  clearTimeout(miniTimer);\n  miniTimer = setTimeout(startMini, 450);\n}\nconst fitWithMini = fit;\nfit = () => {\n  fitWithMini();\n  /* Reposiciona o surface do mini player quando o layout reencaixa (escala,\n     area segura TV, rotacao). */\n  if (state.screen === "epg" && miniURL) {\n    clearTimeout(miniTimer);\n    miniTimer = setTimeout(startMini, 250);\n  }\n};'
NEW_MSG = 'function vitraOpenGuide() {\n  if (state.screen === "epg") {\n    rerender();\n    const row = $$("[data-ch]", scr()).find((el) => state.ch && el.dataset.ch === state.ch.id);\n    if (row) focusEl(row);\n    return;\n  }\n  if (state.ch) go("epg");\n  else go("tv");\n}\nfunction vitraConsumeNav() {\n  var dest = "";\n  try {\n    dest = window.localStorage.getItem("vitraNav") || "";\n    if (dest) window.localStorage.removeItem("vitraNav");\n  } catch (e) {\n  }\n  if (dest === "epg") vitraOpenGuide();\n}\nwindow.addEventListener("message", (event) => {\n  var _a;\n  const frame = $("#player iframe");\n  if (frame && event.source === frame.contentWindow && ((_a = event.data) == null ? void 0 : _a.type) === "vitra-player-close") {\n    closePlayer();\n    if (((_a = event.data) == null ? void 0 : _a.goto) === "epg") vitraOpenGuide();\n  }\n});'
PLAYER_GUIDE_TAIL = 'window.VitraBootHide = hide;\n})();\n</script>\n<style>\n/* Rodada 4 (3): painel do EPG compacto e bem separado do controle central e\n   da barra de opcoes em telas baixas (celular paisagem / TV). */\n@media(max-height:440px){\n  #epgPanel,#channelPanel{bottom:54px}\n  #epgHead{padding:2px 12px 2px}\n  .miniBtn{width:22px;height:22px}\n  #epgRows,#channelRows{height:68px;max-height:68px;min-height:68px}\n  .guide-row{height:32px}\n  .epg-row{padding:3px 9px;font-size:11.5px}\n  #centerZone .roundCtrl{width:44px;height:44px}\n  #centerZone .roundCtrl.big{width:52px;height:52px}\n  #centerZone .roundCtrl.big svg{width:24px;height:24px}\n  #bottomBar{padding:8px 16px}\n  .btn{padding:6px 13px;font-size:12px}\n}\n</style>\n<script>\n/* Rodada 4 (4): o botao LISTA DE CANAIS nao abre painel sobreposto no player —\n   ele volta para a tela de guia EPG do app, onde o canal e escolhido.\n   Intercepta o clique na fase de captura (vale para o player standalone e para\n   o primePage embutido, sem alterar o codigo minificado). */\n(function () {\n  "use strict";\n  function backToGuide() {\n    try {\n      if (window.localStorage) window.localStorage.setItem("vitraNav", "epg");\n    } catch (e) {}\n    try {\n      if (window.VitraPlayback && typeof window.VitraPlayback.close === "function") {\n        window.VitraPlayback.close();\n        return;\n      }\n    } catch (e) {}\n    try {\n      window.parent.postMessage({ type: "vitra-player-close", goto: "epg" }, "*");\n    } catch (e) {}\n  }\n  window.vitraBackToGuide = backToGuide;\n  document.addEventListener("click", function (e) {\n    if (!e.target || !e.target.closest) return;\n    var btn = e.target.closest("button");\n    if (!btn) return;\n    if ((btn.textContent || "").toUpperCase().indexOf("LISTA DE CANAIS") === -1) return;\n    e.preventDefault();\n    e.stopPropagation();\n    backToGuide();\n  }, true);\n})();\n</script>\n</body>'

SCHEDULE_OLD = 'function scheduleMini() {\n  requestAnimationFrame(startMini);\n  clearTimeout(miniTimer);\n  miniTimer = setTimeout(startMini, 450);\n}'
VIS_OLD = 'document.addEventListener("visibilitychange", () => { if (!document.hidden) vitraResetPlayback(); });'
FOC_OLD = 'window.addEventListener("focus", hideVitraBoot);'
NATB_OLD = 'window.vitraNativeBack = () => {\n  vitraResetPlayback();\n  return vitraNativeBackBoot && vitraNativeBackBoot();\n};'
MSG_OLD = 'window.addEventListener("message", (event) => {\n  var _a;\n  const frame = $("#player iframe");\n  if (frame && event.source === frame.contentWindow && ((_a = event.data) == null ? void 0 : _a.type) === "vitra-player-close") closePlayer();\n});'
PRELOAD_OLD = '        if (list.length > 1) fetchHeroWallpaper(list[next][0]);'
SUPPORTS_OLD = '@supports not (aspect-ratio: 1 / 1) {\n  #tvgrid .tvc {min-height: 185px}\n  #mgrid .poster-card, #sgrid .poster-card {min-height: 230px}\n}'
SUPPORTS_NEW = '@supports not (aspect-ratio: 1 / 1) {\n  #tvgrid .tvc {min-height: 185px}\n  #mgrid .poster-card, #sgrid .poster-card {min-height: 230px}\n  /* (R4) mini player: largura 16:9 calculada sem aspect-ratio */\n  #s-epg .mini .mimg {width:calc((150px - 20px) * 16 / 9)}\n}'
HERO_BG_OLD = '#hero .hero-wallpaper{z-index:0;animation:none;background:#000}'
HERO_BG_NEW = '#hero .hero-wallpaper{z-index:0;animation:none;background:linear-gradient(125deg,#24272e,#31353d 55%,#202329)}'
HERO_SHIM_OLD = '.hero-wallpaper{background:linear-gradient(110deg,#101012,#1c1c1e,#101012);background-size:200% 100%;animation:hero-loading 2.4s ease-in-out infinite}'
HERO_SHIM_NEW = '.hero-wallpaper{background:linear-gradient(110deg,#24272e,#31353d,#24272e);background-size:200% 100%;animation:hero-loading 2.4s ease-in-out infinite}'
HERO_KEY_OLD = '@keyframes hero-loading{0%,100%{background-position:0 0}50%{background-position:100% 0}}'
HERO_KEY_NEW = '@keyframes hero-loading{0%,100%{background-position:0 0}50%{background-position:100% 0}}\n.hero-wallpaper .hero-cover{display:block;width:100%;height:100%;object-fit:cover;object-position:center;filter:blur(14px) brightness(.55) saturate(.95);transform:scale(1.12)}.hero-wallpaper.landscape .hero-cover{display:none}'

P_BOOT_OLD = '#bootOverlay{position:fixed;top:0;right:0;bottom:0;left:0;z-index:9999;background:#000;display:flex;align-items:center;justify-content:center}'
P_BOOT_NEW = '#bootOverlay{position:fixed;top:0;right:0;bottom:0;left:0;z-index:9999;background:transparent;display:flex;align-items:center;justify-content:center}'
P_EPGPANEL_OLD = '#epgPanel{position:absolute;right:24px;bottom:68px;width:400px;max-width:calc(100% - 24px);max-height:28vh;z-index:2;'
P_EPGPANEL_NEW = '#epgPanel{position:absolute;right:20px;bottom:64px;width:340px;max-width:calc(100% - 40px);max-height:none;z-index:2;'
P_EPGROWS_OLD = '#epgRows{flex:1 1 auto;min-height:0;max-height:150px;overflow-y:auto;padding:0 8px 8px;scrollbar-width:thin}'
P_EPGROWS_NEW = '#epgRows{flex:1 1 auto;min-height:0;max-height:none;overflow:hidden;padding:0 8px 6px}'
P_EPGROW_OLD = '.epg-row{padding:7px 10px;border-radius:10px;font-size:13px;color:var(--txt);cursor:pointer;outline:none}'
P_EPGROW_NEW = '.epg-row{padding:5px 10px;border-radius:9px;font-size:12px;color:var(--txt);cursor:pointer;outline:none}'
P_EPGHEAD_OLD = '#epgHead{display:flex;flex:none;align-items:center;padding:8px 12px 6px;min-width:0}'
P_EPGHEAD_NEW = '#epgHead{display:flex;flex:none;align-items:center;padding:5px 12px 3px;min-width:0}'
P_EPGTITLE_OLD = '.epg-title{font-weight:700;font-size:14px;white-space:nowrap}'
P_EPGTITLE_NEW = '.epg-title{font-weight:700;font-size:13px;white-space:nowrap}'
P_M620_OLD = '@media(max-width:620px){#epgPanel{bottom:52px;max-height:24vh}#epgRows{max-height:110px}}'
P_M620_NEW = '@media(max-width:620px){#epgPanel{bottom:56px;max-height:none}#epgRows{max-height:none}}'
P_CHPANEL_OLD = '#channelPanel{position:absolute;left:24px;right:auto;bottom:68px;width:400px;max-width:calc(100% - 24px);max-height:28vh;z-index:2;'
P_CHPANEL_NEW = '#channelPanel{position:absolute;left:20px;right:auto;bottom:64px;width:340px;max-width:calc(100% - 40px);max-height:none;z-index:2;'
P_BAR_OLD = '#bottomBar{position:absolute;left:0;right:0;bottom:0;display:flex;align-items:center;gap:12px;\n  padding:14px 20px;background:transparent}'
P_BAR_NEW = '#bottomBar{position:absolute;left:0;right:0;bottom:0;display:flex;align-items:center;gap:10px;\n  padding:11px 18px;background:transparent}'
P_BTN_OLD = '.btn{display:inline-flex;align-items:center;gap:9px;padding:10px 18px;border-radius:999px;'
P_BTN_NEW = '.btn{display:inline-flex;align-items:center;gap:8px;padding:8px 15px;border-radius:999px;'
P_BTNFONT_OLD = 'color:var(--txt);font-size:14px;font-weight:600;letter-spacing:.4px;cursor:pointer;outline:none;white-space:nowrap}'
P_BTNFONT_NEW = 'color:var(--txt);font-size:13px;font-weight:600;letter-spacing:.4px;cursor:pointer;outline:none;white-space:nowrap}'
P_ROWS84_OLD = '#epgRows,#channelRows{flex:none;height:84px;max-height:84px;min-height:84px;overflow:hidden'
P_ROWS84_NEW = '#epgRows,#channelRows{flex:none;height:64px;max-height:64px;min-height:64px;overflow:hidden'
P_TAIL_OLD = 'window.VitraBootHide = hide;\n})();\n</script>\n</body>'


# --- (2) loading sem tela preta: overlays e fundos de carga transparentes ---
VITABOOT_OLD = '#vitra-boot{position:fixed;top:0;right:0;bottom:0;left:0;z-index:99999;background:#000;'
VITABOOT_NEW = '#vitra-boot{position:fixed;top:0;right:0;bottom:0;left:0;z-index:99999;background:transparent;'
PL_BODY_OLD = 'html,body{height:100%;background:#000;overflow:hidden;'
PL_BODY_NEW = 'html,body{height:100%;background:transparent;overflow:hidden;'
PL_WRAP_OLD = 'max-width:100%;max-height:100%;overflow:hidden;background:#000;user-select:none;'
PL_WRAP_NEW = 'max-width:100%;max-height:100%;overflow:hidden;background:transparent;user-select:none;'
PL_MEDIA_OLD = '#mediaWrap{position:absolute;top:0;right:0;bottom:0;left:0;display:flex;align-items:center;justify-content:center;background:#000}'
PL_MEDIA_NEW = '#mediaWrap{position:absolute;top:0;right:0;bottom:0;left:0;display:flex;align-items:center;justify-content:center;background:transparent}'


def patch_index_round4(text, report):
    # --- (1) mini player: caixa mensuravel sem aspect-ratio (WebViews antigas) ---
    text = sub1(text, SUPPORTS_OLD, SUPPORTS_NEW, "fallback aspect-ratio do mini")

    # --- (2) loading do app sem tela preta (so circulo) ---
    text = sub1(text, VITABOOT_OLD, VITABOOT_NEW, "vitra-boot transparente")

    # --- (5) Hero: fundo nunca preto + capa interina + preload em background ---
    text = sub1(text, HERO_BG_OLD, HERO_BG_NEW, "hero sem fundo #000")
    text = sub1(text, HERO_SHIM_OLD, HERO_SHIM_NEW, "shimmer do hero nunca preto")
    text = sub1(text, HERO_KEY_OLD, HERO_KEY_NEW, "css da capa interina do hero")
    text = sub1(text, OLD_HERO_WALLPAPER, NEW_HERO_WALLPAPER, "heroWallpaper com capa")
    text = sub1(text, PRELOAD_OLD,
                "        for (let hi = 1; hi <= 5 && hi < list.length; hi++)"
                " fetchHeroWallpaper(list[(state.heroI + hi) % list.length][0]);",
                "preload dos proximos wallpapers")

    # --- (1) mini player: rect validado + Media3 nativo exclusivo + refit ---
    text = sub1(text, OLD_STARTMINI, NEW_STARTMINI, "startMini com rect validado")
    text = sub1(text, SCHEDULE_OLD, NEW_SCHEDULE, "fit repocisiona o mini")

    # --- (+) logos dos canais ---
    text = sub1(text, OLD_CHANNEL_LOGO_URL, NEW_LOGO, "channelLogoList + variantes")
    text = sub1(text, OLD_LOGO_FOR, NEW_LOGO_FOR, "logoFor com retry")

    # --- (4) voltar ao guia EPG (caminho iframe + caixa postal do player nativo) ---
    text = sub1(text, MSG_OLD, NEW_MSG, "listener de goto=epg")
    text = sub1(text, VIS_OLD,
                'document.addEventListener("visibilitychange", () => { if (!document.hidden) { vitraResetPlayback(); vitraConsumeNav(); } });',
                "consumo da caixa postal ao voltar")
    text = sub1(text, FOC_OLD,
                'window.addEventListener("focus", () => { hideVitraBoot(); vitraConsumeNav(); });',
                "consumo da caixa postal no focus")
    text = sub1(text, NATB_OLD,
                'window.vitraNativeBack = () => {\n  vitraResetPlayback();\n  vitraConsumeNav();\n'
                '  return vitraNativeBackBoot && vitraNativeBackBoot();\n};',
                "consumo da caixa postal no back nativo")

    report.append("Mini player: rect validado + engine nativo (Media3) exclusivo na TV")
    report.append("Loading de canais: overlays com fundo transparente (sem tela preta)")
    report.append("Hero: capa interina, wallpaper so quando carrega, preload em background")
    report.append("Logos: multiplas candidatas + retry + fallback visual")
    report.append("Lista de Canais do player volta ao guia EPG do app")
    return text, report


def patch_player_round4(text, report):
    # --- (2) loading sem tela preta ---
    text = sub1(text, P_BOOT_OLD, P_BOOT_NEW, "bootOverlay transparente")
    text = sub1(text, PL_BODY_OLD, PL_BODY_NEW, "corpo do player transparente")
    text = sub1(text, PL_WRAP_OLD, PL_WRAP_NEW, "container do player transparente")
    text = sub1(text, PL_MEDIA_OLD, PL_MEDIA_NEW, "palco de midia transparente")

    # --- (3) painel do EPG compacto, colado no rodape e com folga do centro ---
    text = sub1(text, P_EPGPANEL_OLD, P_EPGPANEL_NEW, "epgPanel compacto")
    text = sub1(text, P_CHPANEL_OLD, P_CHPANEL_NEW, "channelPanel compacto")
    text = sub1(text, P_EPGROWS_OLD, P_EPGROWS_NEW, "epgRows sem altura excedente")
    text = sub1(text, P_EPGROW_OLD, P_EPGROW_NEW, "linhas do EPG menores")
    text = sub1(text, P_EPGHEAD_OLD, P_EPGHEAD_NEW, "cabecalho do EPG menor")
    text = sub1(text, P_EPGTITLE_OLD, P_EPGTITLE_NEW, "titulo do EPG menor")
    text = sub1(text, P_M620_OLD, P_M620_NEW, "mobile do EPG sem 24vh")
    text = sub1(text, P_BAR_OLD, P_BAR_NEW, "barra inferior menor")
    text = sub1(text, P_BTN_OLD, P_BTN_NEW, "botoes menores")
    text = sub1(text, P_BTNFONT_OLD, P_BTNFONT_NEW, "fonte dos botoes menor")

    # --- (3)+(4) bloco final: media de telas baixas + LISTA DE CANAIS -> guia ---
    text = sub1(text, P_TAIL_OLD, PLAYER_GUIDE_TAIL, "tail rodada 4")

    report.append("Player: EPG/barra compactos e separados do controle central")
    report.append("Player: LISTA DE CANAIS volta ao guia EPG do app (sem painel sobreposto)")
    report.append("Player: overlay de loading com fundo transparente (sem tela preta)")

    for token, desc in [
        ("background:transparent", "loading sem tela preta"),
        ("vitraBackToGuide", "guia EPG via botao"),
        ("@media(max-height:440px)", "espacamento em telas baixas"),
    ]:
        if token not in text:
            raise RuntimeError("[round4 player] recurso ausente: %s (%s)" % (desc, token))
    return text, report
