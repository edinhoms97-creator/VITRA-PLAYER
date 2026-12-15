# -*- coding: utf-8 -*-
"""Rodada 14 — VITRA-PLAYER (patches idempotentes em index.html + primeon-player.html):

R14-1 (composição do Hero — mobile e TV):
  (a) nacionais/lançamentos FORA do Hero (pastas "nacional(s)"/"lançamento(s)").
  (b) exige wallpaper válido SEMPRE (heroHasWallpaper + tmdbBackdrop).
  (c) composição: até 10 de pastas 4k + 5 de outros gêneros; sem 4k válido
      -> +10 de outros gêneros (total até 15); sem repetir item/imagem.

R14-2 (trava do app no mobile até limpar cache):
  (d) leitura/escrita do cache blindadas (cache corrompido nunca derruba o
      boot); meta gravado por último; teto de tamanho no cache de capas;
      ranking do Hero memoizado (sem reordenar o catálogo a cada repaint).

R14-3 (EPG):
  (e) EPG do Xtream derivado do servidor com janela de 3 dias (&days=3);
      auto-atualização a cada 3 dias (ou quando vazio), mesmo com a playlist
      recente; horário do último carregamento registrado.

R14-4 (escopo do repaint do TMDB):
  (f) chegada de arte atualiza SOMENTE a imagem do Hero/banner (applyBackdrop/
      showHeroImage) — sem recarregar componentes; troca de slide segue
      atualizando título/sinopse normalmente.

R14-5 (foco dos episódios): anel de foco apenas na capa (.eth), sem
      retângulo em volta do nome do episódio.

R14-6 (player de séries): PRÓXIMO EPISÓDIO alcançável com o controle —
      ponte explícita de foco entre as barras inferiores, sem alterar as
      demais opções do player.
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")
PLAYER = os.path.join(BASE, "primeon-player.html")

HERO_R14 = (
    "/* Rodada 14 (1): composicao do Hero — ate 10 de pastas 4k + 5 de outros\n"
    "   generos (sem nacionais/lançamentos); sem 4k valido -> +10 de outros\n"
    "   generos (total ate 15); exige wallpaper valido e sem imagem repetida. */\n"
    "const HERO_PICK_MAX = 15;\n"
    "function heroFolderKind(item) {\n"
    "  const s = normLanc((item && item.g) || \"\") + \" \" + normLanc((item && item.cat) || \"\");\n"
    "  if (s.indexOf(\"nacional\") >= 0 || s.indexOf(\"lancament\") >= 0) return \"blocked\";\n"
    "  if (s.indexOf(\"4k\") >= 0 || s.indexOf(\"uhd\") >= 0) return \"4k\";\n"
    "  return \"genre\";\n"
    "}\n"
    "function heroCompose(list) {\n"
    "  const fourK = [], others = [];\n"
    "  for (const pair of list) {\n"
    "    const item = pair && pair[0];\n"
    "    if (!item) continue;\n"
    "    /* Rodada 13 (1): itens do catalogo demo somente no modo demonstracao. */\n"
    "    if (app.mode !== \"demo\" && DEMO_MOVIE_OBJECTS.has(item)) continue;\n"
    "    const kind = heroFolderKind(item);\n"
    "    if (kind === \"blocked\") continue;\n"
    "    if (kind === \"4k\") {\n"
    "      if (fourK.length < 10) fourK.push(pair);\n"
    "    } else if (others.length < HERO_PICK_MAX) {\n"
    "      others.push(pair);\n"
    "    }\n"
    "  }\n"
    "  return fourK.concat(others.slice(0, Math.max(5, HERO_PICK_MAX - fourK.length)));\n"
    "}\n"
)

EPG_R14 = (
    "/* Rodada 14 (3): EPG do Xtream derivado do servidor com janela de 3 dias\n"
    "   (&days=3); mantem a URL manual quando o usuario configurou uma. */\n"
    "function ensureEpgURL() {\n"
    "  if (app.epgURL) return app.epgURL;\n"
    "  const s = app.session || {};\n"
    "  if (app.mode !== \"xtream\" || !s.host || !s.user) return \"\";\n"
    "  let base = String(s.host || \"\");\n"
    "  if (!/^https?:\\/\\//i.test(base)) base = \"http://\" + base;\n"
    "  base = base.replace(/\\/+$/, \"\");\n"
    "  const url = base + \"/xmltv.php?username=\" + encodeURIComponent(String(s.user)) + \"&password=\" + encodeURIComponent(String(s.pass || \"\")) + \"&days=3\";\n"
    "  app.epgURL = url;\n"
    "  try { storage.set(\"epgURL\", url); } catch (e) {}\n"
    "  return url;\n"
    "}\n"
)


def sub1(txt, old, new, count=1):
    n = txt.count(old)
    assert n == count, "ancora esperada %dx, achadas %d: %r" % (count, n, old[:70])
    return txt.replace(old, new)


def patch_index_round14(idx):
    if "Rodada 14 (1): composicao do Hero" in idx:
        return idx

    # ---- R14-1: composição do Hero ----
    idx = sub1(idx,
               "function heroFolderKind(item) {\n"
               "  const s = normLanc((item && item.g) || \"\") + \" \" + normLanc((item && item.cat) || \"\");\n"
               "  if (s.indexOf(\"lancament\") >= 0) return \"lanc\";\n"
               "  if (s.indexOf(\"4k\") >= 0 || s.indexOf(\"uhd\") >= 0) return \"4k\";\n"
               "  return \"genre\";\n"
               "}\n",
               HERO_R14)

    # heroCompose antigo (R12) sai junto com o heroFolderKind acima? nao — corpo separado:
    idx = sub1(idx,
               "function heroCompose(list) {\n"
               "  const lanc = [], uhd = [], overflow = [], groups = new Map();\n"
               "  for (const pair of list) {\n"
               "    const item = pair && pair[0];\n"
               "    if (!item) continue;\n"
               "    /* Rodada 13 (1): itens do catalogo demo somente no modo demonstracao. */\n"
               "    if (app.mode !== \"demo\" && DEMO_MOVIE_OBJECTS.has(item)) continue;\n"
               "    const kind = heroFolderKind(item);\n"
               "    if (kind === \"lanc\") (lanc.length < 5 ? lanc : overflow).push(pair);\n"
               "    else if (kind === \"4k\") (uhd.length < 5 ? uhd : overflow).push(pair);\n"
               "    else {\n"
               "      const g = normLanc((item && item.g) || \"\") || \"outros\";\n"
               "      if (!groups.has(g)) groups.set(g, []);\n"
               "      groups.get(g).push(pair);\n"
               "    }\n"
               "  }\n"
               "  const out = lanc.concat(uhd);\n"
               "  let added = true;\n"
               "  while (out.length < HERO_MAX_SLIDES && added) {\n"
               "    added = false;\n"
               "    for (const ent of groups) {\n"
               "      if (out.length >= HERO_MAX_SLIDES) break;\n"
               "      const take = ent[1].splice(0, 5);\n"
               "      if (take.length) {\n"
               "        for (const p of take) out.push(p);\n"
               "        added = true;\n"
               "      }\n"
               "    }\n"
               "  }\n"
               "  for (const ent of groups) {\n"
               "    for (const p of ent[1]) out.push(p);\n"
               "  }\n"
               "  /* Rodada 12 (1): sobra de Lançamentos/4K completa 12-30 quando os\n"
               "     gêneros não bastam (anti-falha: nunca 1 título). */\n"
               "  for (const p of overflow) out.push(p);\n"
               "  return out;\n"
               "}\n",
               "")

    # wallpaper válido obrigatório (com tmdbBackdrop) + sem repetir imagem.
    idx = sub1(idx,
               "  return !!(readBackdrop(key) || (item.heroArtwork && item.heroArtwork.length) || heroBackdropURLs(item).length);",
               "  return !!(readBackdrop(key) || safeURL((item && item.tmdbBackdrop) || \"\") || (item.heroArtwork && item.heroArtwork.length) || heroBackdropURLs(item).length);")

    idx = sub1(idx,
               "    if (app.mode !== \"demo\" && DEMO_MOVIE_OBJECTS.has(item)) continue;\n"
               "    const nk = heroTitleKey(item), imgs = heroCoverList(item);",
               "    if (app.mode !== \"demo\" && DEMO_MOVIE_OBJECTS.has(item)) continue;\n"
               "    /* Rodada 14 (1): so titulos com wallpaper valido. */\n"
               "    if (!heroHasWallpaper(item)) continue;\n"
               "    const nk = heroTitleKey(item), imgs = heroCoverList(item);")

    idx = sub1(idx,
               "    imgs.forEach((u) => images.add(u));\n"
               "    out.push(pair);\n"
               "    if (out.length >= HERO_MAX_SLIDES) break;",
               "    imgs.forEach((u) => images.add(u));\n"
               "    out.push(pair);\n"
               "    if (out.length >= HERO_PICK_MAX) break;")

    idx = sub1(idx,
               "function distinctWallpaperHero(list) {\n"
               "  /* Rodada 12 (1): nunca derruba itens — imagem repetida/faltando usa o\n"
               "     fallback do app/item e o título continua; quem tem wallpaper próprio\n"
               "     (distinto) aparece primeiro. */\n"
               "  heroWallpaperOwners.clear();\n"
               "  const head = [], tail = [];\n"
               "  for (const pair of list) {\n"
               "    const item = pair && pair[0];\n"
               "    if (!item) continue;\n"
               "    const known = heroKnownWallpaper(item);\n"
               "    if (known && !claimHeroWallpaper(known, backdropKey(item, \"movie\"))) tail.push(pair);\n"
               "    else head.push(pair);\n"
               "  }\n"
               "  return head.concat(tail);\n"
               "}",
               "function distinctWallpaperHero(list) {\n"
               "  /* Rodada 14 (1): sem repetir o mesmo item/imagem — wallpaper ja usado\n"
               "     por outro item derruba a repetida (o compositor tem itens de sobra). */\n"
               "  heroWallpaperOwners.clear();\n"
               "  const out = [];\n"
               "  for (const pair of list) {\n"
               "    const item = pair && pair[0];\n"
               "    if (!item) continue;\n"
               "    const known = heroKnownWallpaper(item);\n"
               "    if (known && !claimHeroWallpaper(known, backdropKey(item, \"movie\"))) continue;\n"
               "    out.push(pair);\n"
               "  }\n"
               "  return out;\n"
               "}")

    idx = sub1(idx,
               "    if (heroMovies().length >= HERO_MAX_SLIDES) return;",
               "    if (heroMovies().length >= HERO_PICK_MAX) return;")

    # ---- R14-2: boot blindado + memo do ranking ----
    idx = sub1(idx,
               "function vitraCacheWrite(key, text) {\n"
               "  const n = Math.ceil(text.length / VITRA_CACHE_CHUNK);\n"
               "  localStorage.setItem(key + \".meta\", JSON.stringify({ n: n, at: Date.now() }));\n"
               "  for (let i = 0; i < n; i++) localStorage.setItem(key + \".\" + i, text.slice(i * VITRA_CACHE_CHUNK, (i + 1) * VITRA_CACHE_CHUNK));\n"
               "  localStorage.setItem(\"vitra.playlist.last\", key);\n"
               "}",
               "function vitraCacheWrite(key, text) {\n"
               "  /* Rodada 14 (2): gravacao em ordem segura — os pedacos entram ANTES do\n"
               "     meta; cache interrompido nunca vira JSON quebrado no boot (trava). */\n"
               "  try {\n"
               "    const n = Math.ceil(text.length / VITRA_CACHE_CHUNK);\n"
               "    for (let i = 0; i < n; i++) localStorage.setItem(key + \".\" + i, text.slice(i * VITRA_CACHE_CHUNK, (i + 1) * VITRA_CACHE_CHUNK));\n"
               "    localStorage.setItem(key + \".meta\", JSON.stringify({ n: n, at: Date.now() }));\n"
               "    localStorage.setItem(\"vitra.playlist.last\", key);\n"
               "  } catch (e) {}\n"
               "}")

    idx = sub1(idx,
               "function vitraCacheRead(key) {\n"
               "  const meta = JSON.parse(localStorage.getItem(key + \".meta\") || \"null\");\n"
               "  if (!meta || !meta.n) return null;\n"
               "  let text = \"\";\n"
               "  for (let i = 0; i < meta.n; i++) text += localStorage.getItem(key + \".\" + i) || \"\";\n"
               "  return JSON.parse(text);\n"
               "}",
               "function vitraCacheRead(key) {\n"
               "  /* Rodada 14 (2): cache corrompido/incompleto nunca derruba o boot —\n"
               "     leitura blindada; em falha o cache invalido e ignorado. */\n"
               "  try {\n"
               "    const meta = JSON.parse(localStorage.getItem(key + \".meta\") || \"null\");\n"
               "    if (!meta || !meta.n || meta.n > 4000) return null;\n"
               "    let text = \"\";\n"
               "    for (let i = 0; i < meta.n; i++) {\n"
               "      const part = localStorage.getItem(key + \".\" + i);\n"
               "      if (part == null) return null;\n"
               "      text += part;\n"
               "    }\n"
               "    return JSON.parse(text);\n"
               "  } catch (e) {\n"
               "    try { localStorage.removeItem(key + \".meta\"); } catch (e2) {}\n"
               "    return null;\n"
               "  }\n"
               "}")

    idx = sub1(idx,
               "  coverDisk = {};\n"
               "  try {\n"
               "    const raw = localStorage.getItem(COVER_KEY);\n"
               "    if (raw) coverDisk = JSON.parse(raw) || {};\n"
               "  } catch (e) {\n"
               "    coverDisk = {};\n"
               "  }",
               "  coverDisk = {};\n"
               "  try {\n"
               "    const raw = localStorage.getItem(COVER_KEY);\n"
               "    /* Rodada 14 (2): valor gigante/corrompido nao trava o boot. */\n"
               "    if (raw && raw.length < 5000000) coverDisk = JSON.parse(raw) || {};\n"
               "    else if (raw) localStorage.removeItem(COVER_KEY);\n"
               "  } catch (e) {\n"
               "    coverDisk = {};\n"
               "    try { localStorage.removeItem(COVER_KEY); } catch (e2) {}\n"
               "  }")

    idx = sub1(idx,
               "function replaceArray(a, b) {\n"
               "  if (a === CH) channelFamilyLogos = null;",
               "let homeListVersion = 0;\n"
               "function replaceArray(a, b) {\n"
               "  if (a === CH) channelFamilyLogos = null;\n"
               "  if (a === M) homeListVersion++;")

    idx = sub1(idx,
               "const sortedHomeMovies = () => heroCompose(lancamentosFirst(orderItems(M.map((m, i) => [m, i]), \"rated\")));",
               "let homeListCache = null, homeListStamp = -1;\n"
               "const sortedHomeMovies = () => {\n"
               "  /* Rodada 14 (2): memo do ranking do Hero — o catalogo grande nao e\n"
               "     reordenado a cada repaint (trava no mobile). */\n"
               "  if (homeListCache && homeListStamp === homeListVersion) return homeListCache;\n"
               "  homeListStamp = homeListVersion;\n"
               "  homeListCache = heroCompose(lancamentosFirst(orderItems(M.map((m, i) => [m, i]), \"rated\")));\n"
               "  return homeListCache;\n"
               "};")

    # ---- R14-4: repaint do TMDB só troca imagem ----
    idx = sub1(idx,
               "              heroCandidates = null;\n"
               "              try {\n"
               "                const hero = $(\"#hero\", scr());\n"
               "                if (state.screen === \"home\" && hero && !hero.contains(document.activeElement)) repaintHero();\n"
               "              } catch (e) {}",
               "              heroCandidates = null;\n"
               "              /* Rodada 14 (4): chegada de arte atualiza SOMENTE a imagem\n"
               "                 (applyBackdrop/showHeroImage) — sem recarregar componentes. */",
               count=2)

    idx = sub1(idx,
               "        heroCandidates = null;\n"
               "        if (state.screen === \"home\") setTimeout(() => repaintHero(), 400);",
               "        heroCandidates = null;")

    idx = sub1(idx,
               "      el.classList.remove(\"landscape\");\n"
               "      if ((image.getAttribute(\"src\") || \"\").indexOf(\"demo-hero-\") < 0) image.src = appWallpaperSrc(key);",
               "      el.classList.remove(\"landscape\");\n"
               "      const fb = appWallpaperSrc(key);\n"
               "      if (fb && image.getAttribute(\"src\") !== fb && (image.getAttribute(\"src\") || \"\").indexOf(\"demo-hero-\") < 0) image.src = fb;")

    # ---- R14-5: foco do episódio só na capa ----
    idx = sub1(idx,
               "input[data-f]:focus{outline:none;box-shadow:inset 0 0 0 2px #FFFFFF}",
               "input[data-f]:focus{outline:none;box-shadow:inset 0 0 0 2px #FFFFFF}\n"
               "/* Rodada 14 (5): foco do episodio apenas na capa (sem retangulo no nome). */\n"
               ".ep[data-f]:focus{transform:none!important;box-shadow:none!important;outline:none!important}\n"
               ".ep[data-f]:focus .eth{box-shadow:0 0 0 2px #fff,0 0 26px rgba(255,255,255,.4)!important;transform:translateY(-2px) scale(1.03)}")

    # ---- R14-3: EPG ----
    idx = sub1(idx,
               "async function loadXML(text) {",
               EPG_R14 + "async function loadXML(text) {")

    idx = sub1(idx,
               "  app.xml = result;\n"
               "  updatePrograms();\n"
               "  savePlaylistCache();",
               "  app.xml = result;\n"
               "  updatePrograms();\n"
               "  storage.set(\"epgLoadedAt\", Date.now());\n"
               "  savePlaylistCache();")

    idx = sub1(idx,
               "    if (app.epgURL) {\n"
               "      const session = app.session;",
               "    ensureEpgURL();\n"
               "    if (app.epgURL) {\n"
               "      const session = app.session;")

    idx = sub1(idx,
               "  if (state.screen !== \"login\") rerender();\n"
               "  if (app.epgURL) await loadXML(await (await request(app.epgURL)).text());\n"
               "  toast(\"Lista e EPG atualizados\");",
               "  if (state.screen !== \"login\") rerender();\n"
               "  ensureEpgURL();\n"
               "  if (app.epgURL) await loadXML(await (await request(app.epgURL)).text());\n"
               "  toast(\"Lista e EPG atualizados\");")

    idx = sub1(idx,
               "    await loadXtream();\n"
               "    if (state.screen !== \"login\") rerender();\n"
               "    if (app.epgURL) await loadXML(await (await request(app.epgURL)).text());\n"
               "    storage.set(\"playlistRefreshAt\", Date.now());",
               "    await loadXtream();\n"
               "    if (state.screen !== \"login\") rerender();\n"
               "    ensureEpgURL();\n"
               "    if (app.epgURL) await loadXML(await (await request(app.epgURL)).text());\n"
               "    storage.set(\"playlistRefreshAt\", Date.now());")

    idx = sub1(idx,
               "  const last = Number(storage.get(\"playlistRefreshAt\", 0));",
               "  /* Rodada 14 (3): EPG auto-atualiza a cada 3 dias (ou quando vazio),\n"
               "     mesmo com a playlist recente — janela sempre de 3 dias. */\n"
               "  try {\n"
               "    const epgUrl = ensureEpgURL();\n"
               "    const epgAt = Number(storage.get(\"epgLoadedAt\", 0));\n"
               "    if (epgUrl && (!Object.keys(app.xml || {}).length || Date.now() - epgAt >= 3 * 864e5)) {\n"
               "      await loadXML(await (await request(epgUrl)).text());\n"
               "    }\n"
               "  } catch (e) {}\n"
               "  const last = Number(storage.get(\"playlistRefreshAt\", 0));")

    return idx


WATCHDOG = (
    "\n    /* Rodada 14 (7): retentativa automatica do player — se a midia travar\n"
    "       sem progresso, tenta retomar e, se persistir, recarrega o item atual\n"
    "       e volta a funcionar. */\n"
    "    (function () {\n"
    "      if (window.__vitraWatchdog) return;\n"
    "      window.__vitraWatchdog = 1;\n"
    "      let lastPos = -1, lastAdvance = Date.now(), tries = 0;\n"
    "      setInterval(function () {\n"
    "        try {\n"
    "          if (document.hidden) return;\n"
    "          const v = document.getElementById(\"video\");\n"
    "          if (!v) return;\n"
    "          const snap = (typeof playbackSnapshot !== \"undefined\" && playbackSnapshot) || null;\n"
    "          const pos = snap && Number.isFinite(snap.current) ? Number(snap.current) : (Number(v.currentTime) || 0);\n"
    "          const playing = snap ? snap.paused === false : (v.paused === false && !v.ended);\n"
    "          if (playing && pos !== lastPos) { lastPos = pos; lastAdvance = Date.now(); tries = 0; return; }\n"
    "          if (playing && Date.now() - lastAdvance > 12000) {\n"
    "            lastAdvance = Date.now();\n"
    "            tries++;\n"
    "            const keep = pos;\n"
    "            setTimeout(function () {\n"
    "              try {\n"
    "                if (tries >= 2 && typeof NATIVE !== \"undefined\" && NATIVE && typeof NATIVE.selectItem === \"function\" && typeof playbackData !== \"undefined\" && playbackData && typeof playbackData.index === \"number\") {\n"
    "                  if (window.VitraBootShow) window.VitraBootShow(true);\n"
    "                  NATIVE.selectItem(playbackData.index);\n"
    "                  setTimeout(function () { if (window.VitraBootShow) window.VitraBootShow(false); }, 1200);\n"
    "                } else {\n"
    "                  try { v.pause(); } catch (e) {}\n"
    "                  try { v.load(); } catch (e) {}\n"
    "                  const pr = v.play();\n"
    "                  if (pr && pr.catch) pr.catch(function () {});\n"
    "                  if (keep > 10) { try { v.currentTime = keep; } catch (e) {} }\n"
    "                }\n"
    "              } catch (e) {}\n"
    "            }, 350);\n"
    "            if (tries > 6) tries = 0;\n"
    "          }\n"
    "        } catch (e) {}\n"
    "      }, 4000);\n"
    "    })();"
)

BRIDGE = (
    "    /* Rodada 14 (6): PRÓXIMO EPISÓDIO alcancavel — ponte explicita entre as\n"
    "       barras inferior-esquerda e inferior-direita (sem alterar as demais\n"
    "       opcoes do player). */\n"
    "    const inL = cur && cur.closest && cur.closest(\"#bottomLeft\");\n"
    "    const inR = cur && cur.closest && cur.closest(\"#bottomRight\");\n"
    "    if (inL || inR) {\n"
    "      const rectOf = (el) => el.getBoundingClientRect();\n"
    "      const litems = els.filter((el) => el.closest(\"#bottomLeft\"));\n"
    "      const ritems = els.filter((el) => el.closest(\"#bottomRight\"));\n"
    "      if (dir === \"right\" && inL && litems.length && cur === litems.reduce((a, el) => (!a || rectOf(el).right > rectOf(a).right) ? el : a, null)) {\n"
    "        const target = ritems[0];\n"
    "        if (target) {\n"
    "          focusPlayer(target);\n"
    "          return;\n"
    "        }\n"
    "      }\n"
    "      if (dir === \"left\" && inR && ritems.length && cur === ritems.reduce((a, el) => (!a || rectOf(el).left < rectOf(a).left) ? el : a, null)) {\n"
    "        const target = litems[litems.length - 1];\n"
    "        if (target) {\n"
    "          focusPlayer(target);\n"
    "          return;\n"
    "        }\n"
    "      }\n"
    "    }"
)


def patch_player_round14(pl):
    if "Rodada 14 (6)" in pl:
        return pl

    # (6) ponte de foco bottomLeft <-> bottomRight (variantes com e sem formatacao)
    anchors = [
        ("    const cur = document.activeElement;\n    let idx = els.indexOf(cur), best = -1, bestD = 1e9;",
         "    const cur = document.activeElement;\n" + BRIDGE + "\n    let idx = els.indexOf(cur), best = -1, bestD = 1e9;"),
        ("  const cur=document.activeElement;\n  let idx=els.indexOf(cur), best=-1, bestD=1e9;",
         "  const cur=document.activeElement;\n" + BRIDGE + "\n  let idx=els.indexOf(cur), best=-1, bestD=1e9;"),
    ]
    done = False
    for old, new in anchors:
        if pl.count(old) == 1:
            pl = pl.replace(old, new)
            done = True
            break
    assert done, "ancora do moveFocus nao encontrada (nem formatada nem minificada)"

    # (7) watchdog com retentativa (dentro do load: escopo do player)
    anchors = [
        ("function load(mode, srcUrl) {\n    MODE = mode;",
         "function load(mode, srcUrl) {" + WATCHDOG + "\n    MODE = mode;"),
        ("function load(mode, srcUrl){\n  MODE=mode;",
         "function load(mode, srcUrl){" + WATCHDOG + "\n  MODE=mode;"),
    ]
    done = False
    for old, new in anchors:
        if pl.count(old) == 1:
            pl = pl.replace(old, new)
            done = True
            break
    assert done, "ancora do load nao encontrada (nem formatada nem minificada)"
    return pl


def main():
    idx = open(INDEX, encoding="utf-8").read()
    idx = patch_index_round14(idx)
    open(INDEX, "w", encoding="utf-8").write(idx)
    print("patch_round14 index ok:", len(idx))
    try:
        pl = open(PLAYER, encoding="utf-8").read()
        pl = patch_player_round14(pl)
        open(PLAYER, "w", encoding="utf-8").write(pl)
        print("patch_round14 player ok:", len(pl))
    except FileNotFoundError:
        print("player nao encontrado (ok em re-execucoes parciais)")


if __name__ == "__main__":
    main()
