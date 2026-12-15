#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rodada 5 — 5 ajustes finos (foco TV, logos por causa raiz, cliques do EPG,
continuidade de reproducao, Hero so com wallpaper real).

Aplicado DEPOIS das rodadas 1-4. Todas as substituicoes exigem ocorrencia
unica (sub1), falhando alto se a base mudar.

1) Foco no modo TV adaptado ao formato real dos botoes: anel com box-shadow
   inset (segue border-radius de pilulas/icones/cards) em vez de outline
   retangular (que ignorava o desenho do botao nas WebViews antigas).
2) Logos dos canais (causa raiz): o gerador de lista NUNCA fabrica URL a
   partir de palavras-chave (ex.: "gen"/"globo") — tal URL respondia 200 e
   matava o <img> sem disparar onerror. A resolucao do Stick TV
   (safeURL(x.stream_icon) / safeURL(info.image)) volta a ser a primeira.
3) Cliques na tela EPG: canal atual/confirmado -> 1 clique abre em tela
   cheia; canal novo -> 1 clique = mini player, +1 clique = tela cheia.
4) Continuidade: mini -> tela cheia e tela cheia -> guia/canais SEM reiniciar
   o stream (sem stopMini/startMini redundantes; resume no primePage).
5) Hero: so filmes com wallpaper real (candidato valido); falha de
   carregamento remove o filme do Hero em definitivo.
"""
import re


def sub1(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("[round5] %s: esperava 1 ocorrencia, achou %d" % (label, n))
    return text.replace(old, new, 1)


FOCUS_RING_OLD = 'outline:2px solid #FFFFFF!important;\n  outline-offset:-2px!important;'
FOCUS_RING_NEW = 'outline:none!important;'
FOCUS_SHADOW_OLD = 'box-shadow:inset 0 0 0 2px rgba(255,255,255,.92),0 0 20px rgba(255,255,255,.32)!important;'
FOCUS_SHADOW_NEW = 'box-shadow:inset 0 0 0 2.5px #FFFFFF,0 0 0 2px rgba(255,255,255,.22),0 0 18px rgba(255,255,255,.30)!important;'
FOCUS_INPUT_OLD = 'input[data-f]:focus{outline:2px solid #FFFFFF;outline-offset:-3px}'
FOCUS_INPUT_NEW = 'input[data-f]:focus{outline:none;box-shadow:inset 0 0 0 2px #FFFFFF}'
FOCUS_ANCHOR = '[data-f]:focus{scroll-margin:10px}'
FOCUS_BLOCK = '[data-f]:focus{scroll-margin:10px}\n/* Rodada 5 (1): foco D-pad adaptativo ao formato real de cada controle.\n   O anel usa box-shadow inset (que acompanha o border-radius de pilulas,\n   icones e cards) em vez de outline retangular, que ignorava o desenho do\n   botao nas WebViews antigas de TV. */\n[data-f]:focus{outline:none!important;transform:none!important;\n  box-shadow:inset 0 0 0 2.5px #FFFFFF,0 0 0 2px rgba(255,255,255,.22),0 0 18px rgba(255,255,255,.30)!important}\ninput[data-f]:focus{outline:none!important;transform:none!important;\n  box-shadow:inset 0 0 0 2px #FFFFFF!important}'
LOGO_GATE_OLD = '      } else if (host && !/^[a-z][a-z0-9+.\\-]*:/i.test(v)) {'
LOGO_GATE_NEW = '      } else if (v.indexOf("/") === -1) {\n        /* Rodada 5 (2): valores que nao parecem URL/caminho (ex.: "gen",\n           palavra-chave de logo) NUNCA viram URL fabricada. */\n        continue;\n      } else if (host && !/^[a-z][a-z0-9+.\\-]*:/i.test(v)) {'
XTREAM_IMG_OLD = 'image: channelLogoURL(x, app.session), raw: x'
XTREAM_IMG_NEW = 'image: safeURL(x.stream_icon) || channelLogoURL(x, app.session), raw: x /* Rodada 5 (2): resolucao do Stick TV primeiro */'
M3U_IMG_OLD = 'image: channelLogoURL(info, null), raw: info'
M3U_IMG_NEW = 'image: safeURL(info.image) || channelLogoURL(info, null), raw: info /* Rodada 5 (2): resolucao do Stick TV primeiro */'
EPG_ANCHOR = '  selectGuide(c);\n  confirmedGuideChannel = c.id;\n  scheduleMini();\n};'
EPG_BLOCK = '  selectGuide(c);\n  confirmedGuideChannel = c.id;\n  scheduleMini();\n};\n/* Rodada 5 (3): clicar no canal que ja esta tocando (confirmado: veio de um\n   canal em tela cheia ou do mini player) abre DIRETO em tela cheia; num canal\n   novo, o 1o clique joga no mini player e o +1 clique abre em tela cheia. */\nconst playChConfirm = playCh;\nplayCh = (c) => {\n  if (c) {\n    state.ch = c;\n    confirmedGuideChannel = c.id;\n  }\n  playChConfirm(c);\n};'
PLAYURL_OLD = 'const playURLWithMini = playURL;\nplayURL = (url, title) => {\n  if (state.screen === "epg") stopMini();\n  playURLWithMini(url, title);\n};'
PLAYURL_NEW = 'let vitraKeepStream = false;\nconst playURLWithMini = playURL;\nplayURL = (url, title) => {\n  /* Rodada 5 (4): mini -> tela cheia SEM reiniciar o stream quando e o\n     MESMO canal (o player nativo reusa o pipeline do Media3). */\n  vitraKeepStream = !!(miniURL && url && miniURL === url && window.vitraMiniAlive);\n  if (state.screen === "epg" && !vitraKeepStream) stopMini();\n  playURLWithMini(url, title);\n};'
RESUME_OLD = 'vitraResumeMini = () => {\n  if (state.screen === "epg" && !$("#player").classList.contains("on")) {\n    miniURL = "";\n    scheduleMini();\n  }\n};'
RESUME_NEW = 'vitraResumeMini = () => {\n  if (state.screen === "epg" && !$("#player").classList.contains("on")) {\n    /* Rodada 5 (4): tela cheia -> guia/canais SEM cortar: mantem o stream\n       vivo (miniURL) e so re-posiciona o surface. */\n    if (!window.vitraMiniAlive) miniURL = "";\n    scheduleMini();\n  }\n};'
MINI_ALIVE_OLD = 'window.VitraAndroid.playMini(url, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height));\n      miniURL = url;'
MINI_ALIVE_NEW = 'window.VitraAndroid.playMini(url, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height));\n      miniURL = url;\n      window.vitraMiniAlive = true;'
STOP_ALIVE_OLD = 'function stopMini() {\n  var _a, _b;\n  clearTimeout(miniTimer);\n  miniURL = "";'
STOP_ALIVE_NEW = 'function stopMini() {\n  var _a, _b;\n  clearTimeout(miniTimer);\n  miniURL = "";\n  window.vitraMiniAlive = false;'
CTX_OLD = 'channelSwitch: vitraLastOpenSwitch } }, "*");'
CTX_NEW = 'channelSwitch: vitraLastOpenSwitch, resume: vitraKeepStream } }, "*");'
PL_LOAD_OLD = '    if (srcUrl && !NATIVE) {\n      vid.src = srcUrl;\n      vid.play().catch(() => {\n      });\n    }'
PL_LOAD_NEW = '    if (srcUrl && !NATIVE) {\n      /* Rodada 5 (4): nao reiniciar quando e o MESMO stream (continuidade\n         mini <-> tela cheia). */\n      const sameSrc = vid.getAttribute("src") &&\n        (vid.getAttribute("src") === srcUrl || vid.currentSrc === srcUrl);\n      if (!(sameSrc && !vid.paused)) {\n        vid.src = srcUrl;\n        vid.play().catch(() => {\n        });\n      }\n    }'
HERO_VARS_OLD = 'let heroSelectedKey = "", heroCandidates = null, heroTimer = null;'
HERO_VARS_NEW = 'let heroSelectedKey = "", heroCandidates = null, heroTimer = null;\nconst heroWallpaperFailed = new Set();\nfunction heroHasWallpaper(item) {\n  if (!item) return false;\n  if (app.mode === "demo") return true;\n  const key = backdropKey(item, "movie");\n  if (heroWallpaperFailed.has(key)) return false;\n  return !!(readBackdrop(key) || (item.heroArtwork && item.heroArtwork.length) || heroBackdropURLs(item).length);\n}'
HERO_FILTER_OLD = 'heroCandidates = dedupeHeroMovies(sortedHomeMovies());'
HERO_FILTER_NEW = 'heroCandidates = dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0]));'
HERO_FAIL_OLD = '      heroRetryAt.set(key, Date.now() + 30000);\n    }'
HERO_FAIL_NEW = '      heroRetryAt.set(key, Date.now() + 30000);\n      /* Rodada 5 (5): wallpaper invalido/nao carregou — o filme sai do\n         Hero em definitivo (regra estrita: so wallpaper real). */\n      heroWallpaperFailed.add(key);\n      heroCandidates = null;\n      if (state.screen === "home") setTimeout(() => repaintHero(), 400);\n    }'
HERO_DEMO_OLD = 'if (app.mode === "demo") return M.slice(0, 4).map((item, i) => [item, i]);'
HERO_DEMO_NEW = 'if (app.mode === "demo") return M.slice(0, 4).map((item, i) => [item, i]).filter((pair) => heroHasWallpaper(pair[0]));'


# formato compacto (primePage embutido)
PL_LOAD_COMPACT_OLD = '  if(srcUrl&&!NATIVE){ vid.src=srcUrl; vid.play().catch(()=>{}); }'
PL_LOAD_COMPACT_NEW = ('  if(srcUrl&&!NATIVE){ /* Rodada 5 (4): nao reiniciar o mesmo stream */ '
                       'const sameSrc = vid.getAttribute("src") && (vid.getAttribute("src") === srcUrl || vid.currentSrc === srcUrl); '
                       'if(!(sameSrc && !vid.paused)){ vid.src=srcUrl; vid.play().catch(()=>{}); } }')

def patch_index_round5(text, report):
    # --- (1) foco adaptativo ao formato real dos controles ---
    text = sub1(text, FOCUS_RING_OLD, FOCUS_RING_NEW, "anel R3 sem outline")
    text = sub1(text, FOCUS_SHADOW_OLD, FOCUS_SHADOW_NEW, "anel R3 por box-shadow")
    text = sub1(text, FOCUS_INPUT_OLD, FOCUS_INPUT_NEW, "inputs sem outline")
    text = sub1(text, FOCUS_ANCHOR, FOCUS_BLOCK, "bloco universal de foco R5")

    # --- (2) logos: causa raiz (sem URL fabricada) + resolucao do Stick TV ---
    text = sub1(text, LOGO_GATE_OLD, LOGO_GATE_NEW, "gate de keyword nos logos")
    text = sub1(text, XTREAM_IMG_OLD, XTREAM_IMG_NEW, "Xtream: safeURL(stream_icon) primeiro")
    text = sub1(text, M3U_IMG_OLD, M3U_IMG_NEW, "M3U: safeURL(tvg-logo) primeiro")

    # --- (3) EPG: mesmo canal -> tela cheia; canal novo -> mini -> tela cheia ---
    text = sub1(text, EPG_ANCHOR, EPG_BLOCK, "playCh confirma o canal")

    # --- (4) continuidade de reproducao ---
    text = sub1(text, PLAYURL_OLD, PLAYURL_NEW, "playURL sem parar o mini no mesmo stream")
    text = sub1(text, RESUME_OLD, RESUME_NEW, "resume sem reiniciar o mini")
    text = sub1(text, MINI_ALIVE_OLD, MINI_ALIVE_NEW, "flag vitraMiniAlive on")
    text = sub1(text, STOP_ALIVE_OLD, STOP_ALIVE_NEW, "flag vitraMiniAlive off")
    text = sub1(text, CTX_OLD, CTX_NEW, "resume no contexto do player")

    # --- (5) Hero so com wallpaper real ---
    text = sub1(text, HERO_VARS_OLD, HERO_VARS_NEW, "heroWallpaperFailed + heroHasWallpaper")
    text = sub1(text, HERO_FILTER_OLD, HERO_FILTER_NEW, "filtro de wallpaper no Hero")
    text = sub1(text, HERO_FAIL_OLD, HERO_FAIL_NEW, "falha remove do Hero")
    text = sub1(text, HERO_DEMO_OLD, HERO_DEMO_NEW, "filtro tambem no demo")

    report.append("Foco TV: anel adaptado ao formato real (box-shadow inset, sem outline)")
    report.append("Logos: sem URL fabricada + resolucao do Stick TV primeiro")
    report.append("EPG: mesmo canal -> tela cheia; novo -> mini no 1o clique")
    report.append("Continuidade: mini <-> tela cheia <-> guia sem reiniciar o stream")
    report.append("Hero: so filmes com wallpaper real (falha = fora do Hero)")
    for token in ("heroHasWallpaper", "vitraKeepStream", "playChConfirm",
                  "vitraMiniAlive", "v.indexOf(\"/\") === -1"):
        if token not in text:
            raise RuntimeError("[round5] recurso ausente no index: %s" % token)
    return text, report


def patch_player_round5(text, report):
    # o standalone usa o formato expandido e o embutido o compacto
    if text.count(PL_LOAD_OLD) == 1 and text.count(PL_LOAD_COMPACT_OLD) == 0:
        text = sub1(text, PL_LOAD_OLD, PL_LOAD_NEW, "load() nao reinicia o mesmo stream")
    elif text.count(PL_LOAD_COMPACT_OLD) == 1 and text.count(PL_LOAD_OLD) == 0:
        text = sub1(text, PL_LOAD_COMPACT_OLD, PL_LOAD_COMPACT_NEW, "load() compacto sem restart")
    else:
        raise RuntimeError("[round5 player] formato de load() nao reconhecido")
    report.append("Player: continuidade — load() reusa o mesmo stream ativo")
    if "sameSrc" not in text:
        raise RuntimeError("[round5 player] recurso ausente: sameSrc")
    return text, report
