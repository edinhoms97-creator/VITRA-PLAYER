# -*- coding: utf-8 -*-
"""Rodada 12 — VITRA-PLAYER (patches idempotentes em index.html):

R12-1 (Hero: 12-30 títulos, slide 5s, composição por pastas — nunca 1 título):
  (a) Causas-raiz do Hero travar em 1 título (encontradas):
      - itens só entravam com wallpaper próprio + o claim derruba duplicatas
        (quando o TMDB não resolve, a lista inteira colapsava para 1);
      - o armHero NÃO avançava o slide quando o foco estava no Hero (TV):
        a tela ficava "mostrando apenas 1 título" para sempre.
  (b) heroCompose: até 5 títulos de pastas "lançamentos", até 5 de pastas
      "4k/uhd" e lotes de 5 por gênero/pasta até 12-30 (o restante completa).
  (c) Regra anti-falha: item sem wallpaper próprio ou que falhe mostra o
      fallback de imagem do app/item e CONTINUA no Hero (sem abortar montagem,
      sem loop de repaint); distinctWallpaperHero só ORDENA (nunca derruba).
  (d) Slide automático de 5s mesmo com foco no Hero (foco preservado no botão
      equivalente após a troca).

R12-2 (cache de todas as capas + agilidade em Filmes):
  (e) coverCache: toda imagem que já carregou (capas, logos, wallpapers) fica
      em memória + localStorage (LRU, teto ~3,2 MB) e reaparece instantânea,
      sem novo download a cada abertura/troca de slide.
  (f) Filmes: mGrid passa a usar a paginação existente (pages + CARREGAR MAIS)
      — a lista abre rápida, sem travar com milhares de cartões/imagens.
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")


def sub1(txt, old, new, count=1):
    n = txt.count(old)
    assert n == count, "ancora esperada %dx, achadas %d: %r" % (count, n, old[:70])
    return txt.replace(old, new)


COVER_CACHE_MODULE = (
    "/* Rodada 12 (2): cache de capas/imagens — memória + localStorage (LRU).\n"
    "   Toda imagem que já carregou uma vez reaparece instantaneamente, sem novo\n"
    "   download a cada abertura ou troca de slide. */\n"
    "const coverMem = new Map();\n"
    "const COVER_KEY = \"vitra.covers.v1\";\n"
    "const COVER_MEM_MAX = 160;\n"
    "const COVER_DISK_MAX = 3200000;\n"
    "let coverDisk = null, coverDiskTimer = 0;\n"
    "function coverDiskLoad() {\n"
    "  if (coverDisk) return coverDisk;\n"
    "  coverDisk = {};\n"
    "  try {\n"
    "    const raw = localStorage.getItem(COVER_KEY);\n"
    "    if (raw) coverDisk = JSON.parse(raw) || {};\n"
    "  } catch (e) {\n"
    "    coverDisk = {};\n"
    "  }\n"
    "  return coverDisk;\n"
    "}\n"
    "function coverDiskSave() {\n"
    "  if (coverDiskTimer) return;\n"
    "  coverDiskTimer = setTimeout(() => {\n"
    "    coverDiskTimer = 0;\n"
    "    try {\n"
    "      const d = coverDiskLoad();\n"
    "      let urls = Object.keys(d), total = 0;\n"
    "      for (const u of urls) total += String((d[u] && d[u].d) || \"\").length;\n"
    "      if (total > COVER_DISK_MAX) {\n"
    "        urls = urls.sort((a, b) => Number((d[a] && d[a].at) || 0) - Number((d[b] && d[b].at) || 0));\n"
    "        while (urls.length && total > COVER_DISK_MAX) {\n"
    "          const old = urls.shift(), rec = d[old];\n"
    "          total -= String((rec && rec.d) || \"\").length;\n"
    "          delete d[old];\n"
    "        }\n"
    "      }\n"
    "      localStorage.setItem(COVER_KEY, JSON.stringify(d));\n"
    "    } catch (e) {}\n"
    "  }, 2500);\n"
    "}\n"
    "function coverCacheSrc(u) {\n"
    "  const url = String(u || \"\");\n"
    "  if (!url || url.indexOf(\"data:\") === 0 || url.indexOf(\"http\") !== 0) return url;\n"
    "  const hit = coverMem.get(url) || coverDiskLoad()[url];\n"
    "  const data = typeof hit === \"string\" ? hit : hit && hit.d;\n"
    "  if (data) {\n"
    "    coverMem.set(url, data);\n"
    "    return data;\n"
    "  }\n"
    "  return url;\n"
    "}\n"
    "function coverCachePut(url, data) {\n"
    "  const u = String(url || \"\");\n"
    "  if (!u || !data || String(data).indexOf(\"data:\") !== 0) return;\n"
    "  coverMem.set(u, String(data));\n"
    "  if (coverMem.size > COVER_MEM_MAX) coverMem.delete(coverMem.keys().next().value);\n"
    "  const d = coverDiskLoad();\n"
    "  d[u] = { d: String(data), at: Date.now() };\n"
    "  coverDiskSave();\n"
    "}\n"
    "document.addEventListener(\"load\", (e) => {\n"
    "  const t = e.target;\n"
    "  if (!t || !t.tagName || t.tagName !== \"IMG\") return;\n"
    "  const url = String(t.getAttribute(\"src\") || \"\");\n"
    "  if (!url || url.indexOf(\"http\") !== 0 || coverMem.has(url)) return;\n"
    "  try {\n"
    "    fetch(url, { credentials: \"omit\" }).then((r) => (r && r.ok ? r.blob() : null)).then((b) => {\n"
    "      if (!b || b.size > 900000) return;\n"
    "      const fr = new FileReader();\n"
    "      fr.onload = () => coverCachePut(url, String(fr.result || \"\"));\n"
    "      fr.readAsDataURL(b);\n"
    "    }).catch(() => {});\n"
    "  } catch (e) {}\n"
    "}, true);\n"
)

HERO_COMPOSE = (
    "/* Rodada 12 (1): composição do Hero por pastas — até 5 de Lançamentos,\n"
    "   até 5 de 4K/UHD e lotes de 5 por gênero/pasta até 12-30 títulos\n"
    "   distintos; o restante completa (nunca 1 título). */\n"
    "function heroFolderKind(item) {\n"
    "  const s = normLanc((item && item.g) || \"\") + \" \" + normLanc((item && item.cat) || \"\");\n"
    "  if (s.indexOf(\"lancament\") >= 0) return \"lanc\";\n"
    "  if (s.indexOf(\"4k\") >= 0 || s.indexOf(\"uhd\") >= 0) return \"4k\";\n"
    "  return \"genre\";\n"
    "}\n"
    "function heroCompose(list) {\n"
    "  const lanc = [], uhd = [], overflow = [], groups = new Map();\n"
    "  for (const pair of list) {\n"
    "    const item = pair && pair[0];\n"
    "    if (!item) continue;\n"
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
    "}\n"
)


def patch_index_round12(idx):
    if "Rodada 12 (2): cache de capas/imagens" in idx:
        return idx

    # ---- R12-2: cache de capas + agilidade em Filmes ----

    # 1) módulo de cache + img() usa a fonte em cache.
    idx = sub1(idx,
               'const img = (u, st = "") => \'<img src="\'.concat(esc(u), \'" referrerpolicy="no-referrer" alt="" loading="lazy" style="\').concat(st, \'" onerror="this.remove()">\');',
               COVER_CACHE_MODULE +
               'const img = (u, st = "") => \'<img src="\'.concat(esc(coverCacheSrc(u)), \'" referrerpolicy="no-referrer" alt="" loading="lazy" style="\').concat(st, \'" onerror="this.remove()">\');')

    # 2) mGrid com a paginação existente (pages + CARREGAR MAIS).
    idx = sub1(idx,
               "function mGrid() {\n"
               "  const l = mList();\n"
               "  return l.length ? l.map(([m, i]) => mCard(m, i)).join(\"\") : '<div class=\"empty\">Nenhum filme encontrado</div>';\n"
               "}",
               "function mGrid() {\n"
               "  /* Rodada 12 (2): janela de renderização (pages + CARREGAR MAIS) — a\n"
               "     lista de Filmes abre rápida, sem travar com milhares de cartões/imagens. */\n"
               "  return pageItems(mList(), \"movies\", ([m, i]) => mCard(m, i), \"Nenhum filme encontrado\");\n"
               "}")

    # ---- R12-1: Hero 12-30 por pastas, anti-falha, slide 5s ----

    # 3) composição por pastas (Lançamentos ≤5, 4K ≤5, gêneros em lotes de 5).
    idx = sub1(idx,
               'const sortedHomeMovies = () => lancamentosFirst(orderItems(M.map((m, i) => [m, i]), "rated"));',
               HERO_COMPOSE +
               'const sortedHomeMovies = () => heroCompose(lancamentosFirst(orderItems(M.map((m, i) => [m, i]), "rated")));')

    # 4) heroMovies: sem o filtro de wallpaper (anti-falha: fallback e continua).
    idx = sub1(idx,
               "      heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0])));",
               "      /* Rodada 12 (1): sem filtro de wallpaper — item sem imagem própria\n"
               "         usa o fallback do app/item e continua (nunca 1 título). */\n"
               "      heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies()));")

    # 5) distinctWallpaperHero: só ORDENA (nunca derruba).
    idx = sub1(idx,
               "function distinctWallpaperHero(list) {\n"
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
               "}",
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
               "}")

    # 6) heroWallpaper: fallback do app no fim da cadeia (banner nunca vazio).
    idx = sub1(idx,
               'readBackdrop(key) || safeURL((item && item.tmdbBackdrop) || "") || safeURL((item && item.backdrop) || "") || (remote ? remote.url : "") : "";',
               'readBackdrop(key) || safeURL((item && item.tmdbBackdrop) || "") || safeURL((item && item.backdrop) || "") || (remote ? remote.url : "") || appWallpaperSrc(key) : "";')

    # 7) updateVisibleBackdrop: fallback do app quando a busca não achou imagem.
    idx = sub1(idx,
               'if (state.screen === "home" && app.mode !== "demo") showHeroImage($("#hero .hero-wallpaper", scr()), key, url);',
               'if (state.screen === "home" && app.mode !== "demo") showHeroImage($("#hero .hero-wallpaper", scr()), key, url || appWallpaperSrc(key));')

    # 8) falha de wallpaper: sem loop de repaint, item continua (fallback).
    idx = sub1(idx,
               "    } else {\n"
               "      if (heroRetryAt.size >= 48) heroRetryAt.delete(heroRetryAt.keys().next().value);\n"
               "      heroRetryAt.set(key, Date.now() + 30000);\n"
               "      /* Rodada 5 (5): wallpaper invalido/nao carregou — o filme sai do\n"
               "         Hero em definitivo (regra estrita: so wallpaper real). */\n"
               "      heroWallpaperFailed.add(key);\n"
               "      heroCandidates = null;\n"
               "      if (state.screen === \"home\") setTimeout(() => repaintHero(), 400);\n"
               "    }",
               "    } else {\n"
               "      if (heroRetryAt.size >= 48) heroRetryAt.delete(heroRetryAt.keys().next().value);\n"
               "      heroRetryAt.set(key, Date.now() + 45000);\n"
               "      /* Rodada 12 (1): item sem wallpaper próprio continua no Hero com o\n"
               "         fallback do app/item — sem loop de repaint, sem derrubar a faixa. */\n"
               "      heroWallpaperFailed.add(key);\n"
               "    }")

    # 9) slide automático de 5s mesmo com foco no Hero.
    idx = sub1(idx,
               "    if (state.screen !== \"home\" || !hero || $(\"#player\").classList.contains(\"on\")) return;\n"
               "    // Never change the title while the viewer is about to activate its controls.\n"
               "    if (hero.contains(document.activeElement)) armHero();\n"
               "    else advanceHero(1);",
               "    if (state.screen !== \"home\" || !hero || $(\"#player\").classList.contains(\"on\")) return;\n"
               "    /* Rodada 12 (1): transição automática a cada 5 segundos mesmo com o\n"
               "       foco no Hero (o foco é preservado no botão equivalente após a troca). */\n"
               "    advanceHero(1);")

    # 10) repaintHero preserva o foco no botão equivalente.
    idx = sub1(idx,
               "function repaintHero() {\n"
               "  fillHeroPool();\n"
               "  if (state.screen !== \"home\" || !$(\"#hero\", scr())) return;\n"
               "  swap(\"#hero\", homeHero());\n"
               "  updateVisibleBackdrop();\n"
               "  armHero();\n"
               "}",
               "function repaintHero() {\n"
               "  fillHeroPool();\n"
               "  if (state.screen !== \"home\" || !$(\"#hero\", scr())) return;\n"
               "  /* Rodada 12 (1): troca de slide preserva o foco no botão equivalente. */\n"
               "  const active = document.activeElement;\n"
               "  const heroBox = $(\"#hero\", scr());\n"
               "  const keepKey = active && heroBox && heroBox.contains(active) ? String(active.getAttribute(\"data-k\") || \"\") : \"\";\n"
               "  swap(\"#hero\", homeHero());\n"
               "  if (keepKey) {\n"
               "    const els = $$(\"#hero [data-k]\", scr());\n"
               "    for (const el of els) {\n"
               "      if (el.getAttribute(\"data-k\") === keepKey) {\n"
               "        focusEl(el);\n"
               "        break;\n"
               "      }\n"
               "    }\n"
               "  }\n"
               "  updateVisibleBackdrop();\n"
               "  armHero();\n"
               "}")

    return idx


def main():
    idx = open(INDEX, encoding="utf-8").read()
    idx = patch_index_round12(idx)
    open(INDEX, "w", encoding="utf-8").write(idx)
    print("patch_round12 ok, index:", len(idx))


if __name__ == "__main__":
    main()
