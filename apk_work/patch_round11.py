# -*- coding: utf-8 -*-
"""Rodada 11 — VITRA-PLAYER (patches idempotentes em index.html):

R11-1 (replicar o funcionamento de Séries para Filmes e Hero da Home):
  (a) Causa raiz da diferença encontrada: nas SÉRIES não há banner do provedor,
      então a busca TMDB (arte oficial) roda sempre e resolve rápido; nos
      FILMES o banner genérico do provedor (o "collage" compartilhado) era
      aceito como wallpaper FINAL e BLOQUEAVA a busca TMDB. Agora a arte TMDB
      tem prioridade e SUBSTITUI o banner do provedor (mesmo fluxo das séries);
      TVMaze/iTunes viram fallback.
  (b) O que já está em cache aparece na hora (inclusive o provisório) e é
      atualizado sozinho quando a arte oficial chega (applyBackdrop no pump).
  (c) Cadeias de resolução TMDB-first: backdropArtwork, heroWallpaper,
      fetchHeroWallpaper (tmdbBackdrop antes do collage do provedor).
  (d) Preload maior (budget 640) e séries preservadas na frente dos filmes no
      fim da fila; busca TMDB para todo item sem arte TMDB (como nas séries).

R11-2 (erro nunca reduz o Hero a 1 item):
  (e) Conflito de imagem (claim) não mata mais o item: só pula o slide; o filme
      volta quando ganhar wallpaper próprio.
  (f) Válvula de recuperação: se a faixa do Hero encolhe abaixo de 6 após
      erros, as falhas antigas são reabertas e o pool é refeito (nunca preso em
      1 item).
  (g) heroMovies() nunca lança erro — um item/imagem com problema pula só ele.

R11-3 (filmes de qualquer pasta "Lançamentos" sempre no Hero):
  (h) isLancamentos/lancamentosFirst: qualquer pasta com "lançamento(s)"
      (maiúsculas/minúsculas/acentos) entra primeiro na ordem do Hero, unida
      aos demais filmes distintos sem repetir capa nem título equivalente.
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")


def sub1(txt, old, new, count=1):
    n = txt.count(old)
    assert n == count, "ancora esperada %dx, achadas %d: %r" % (count, n, old[:70])
    return txt.replace(old, new)


FINAL_HELPER = (
    "/* Rodada 11 (1): cache final = arte oficial (TMDB) ou arte ja confirmada\n"
    "   pela busca. O banner generico do provedor e provisorio e a busca TMDB\n"
    "   roda por cima — mesmo fluxo das series. */\n"
    "function wallpaperIsFinal(item, cached) {\n"
    "  if (!cached) return false;\n"
    "  if (item && item.backdropFinal === true) return true;\n"
    "  if (item && item.tmdbBackdrop && String(item.tmdbBackdrop).trim() === String(cached).trim()) return true;\n"
    "  return false;\n"
    "}\n"
)

LANC_HELPERS = (
    "/* Rodada 11 (3): filmes de QUALQUER pasta \"lançamentos/lançamento\" entram\n"
    "   sempre no Hero (combinados com os demais, sem repetir capa nem título). */\n"
    "function normLanc(s) {\n"
    "  s = deent(String(s || \"\")).toLowerCase();\n"
    "  try {\n"
    "    s = s.normalize(\"NFD\").replace(/[\\u0300-\\u036f]/g, \"\");\n"
    "  } catch (e) {}\n"
    "  return s.replace(/ç/g, \"c\");\n"
    "}\n"
    "function isLancamentos(item) {\n"
    "  if (!item) return false;\n"
    "  return normLanc(item.g).indexOf(\"lancament\") >= 0 || normLanc(item.cat).indexOf(\"lancament\") >= 0;\n"
    "}\n"
    "function lancamentosFirst(list) {\n"
    "  const head = [], tail = [];\n"
    "  for (const pair of list) {\n"
    "    (isLancamentos(pair && pair[0]) ? head : tail).push(pair);\n"
    "  }\n"
    "  return head.concat(tail);\n"
    "}\n"
)


def patch_index_round11(idx):
    if "Rodada 11 (1): cache final" in idx:
        return idx

    # ---- R11-1: fluxo das series (TMDB primeiro) para Filmes/Hero ----

    # 1) helper de cache final + early-return provisório mostra na hora e segue.
    idx = sub1(idx, "const verifiedHeroBackdrops = new Set();",
               FINAL_HELPER + "const verifiedHeroBackdrops = new Set();")
    idx = sub1(idx,
               "  const key = backdropKey(item, kind), cached = readBackdrop(key);\n"
               "  if (cached && (!hero || verifiedHeroBackdrops.has(cached))) {\n"
               "    applyBackdrop(key, cached);\n"
               "    return;\n"
               "  }",
               "  const key = backdropKey(item, kind), cached = readBackdrop(key);\n"
               "  /* Rodada 11 (1): o cache provisório aparece na hora, mas a busca segue —\n"
               "     como nas séries, a arte oficial TMDB tem prioridade e substitui o banner. */\n"
               "  if (cached) applyBackdrop(key, cached);\n"
               "  if (cached && wallpaperIsFinal(item, cached) && (!hero || verifiedHeroBackdrops.has(cached))) return;")
    idx = sub1(idx,
               "    if (hero && cached && await verifyLandscape(cached)) {",
               "    if (hero && cached && wallpaperIsFinal(item, cached) && await verifyLandscape(cached)) {")

    # 2) TMDB passa a SUBSTITUIR o banner do provedor (antes era bloqueado por ele).
    idx = sub1(idx,
               "      /* Rodada 7 (A): TMDB primeiro — wallpapers oficiais 16:9 para os\n"
               "         heroes (detalhes de filmes/series) antes dos fallbacks\n"
               "         TVMaze/iTunes; a capa oficial vira fallback do poster. */\n"
               "      if (!found && query) {",
               "      /* Rodada 7 (A) + Rodada 11 (1): TMDB primeiro — como nas séries, a arte\n"
               "         oficial 16:9 tem prioridade e SUBSTITUI o banner genérico do provedor\n"
               "         (que antes bloqueava a busca); TVMaze/iTunes viram fallback. */\n"
               "      if (query) {")

    # 3) arte confirmada marca o cache como final.
    idx = sub1(idx,
               "    if (found) {\n"
               "      if (hero) verifiedHeroBackdrops.add(found);\n"
               "      item.backdrop = found;\n"
               "      writeBackdrop(key, found);\n"
               "      applyBackdrop(key, found);\n"
               "    }",
               "    if (found) {\n"
               "      if (hero) verifiedHeroBackdrops.add(found);\n"
               "      item.backdrop = found;\n"
               "      item.backdropFinal = true;\n"
               "      writeBackdrop(key, found);\n"
               "      applyBackdrop(key, found);\n"
               "    }")

    # 4) cadeias TMDB-first (antes o collage do provedor ganhava da arte oficial).
    idx = sub1(idx,
               "known = readBackdrop(key) || safeURL(item.backdrop || \"\") || (item.heroArtwork && item.heroArtwork[0]) || heroBackdropURLs(item)[0] || safeURL(item.tmdbBackdrop || \"\") || appWallpaperSrc(key);",
               "known = readBackdrop(key) || safeURL(item.tmdbBackdrop || \"\") || (item.heroArtwork && item.heroArtwork[0]) || safeURL(item.backdrop || \"\") || heroBackdropURLs(item)[0] || appWallpaperSrc(key);")
    idx = sub1(idx,
               "readBackdrop(key) || safeURL((item && item.backdrop) || \"\") || safeURL((item && item.tmdbBackdrop) || \"\") || (remote ? remote.url : \"\") : \"\";",
               "readBackdrop(key) || safeURL((item && item.tmdbBackdrop) || \"\") || safeURL((item && item.backdrop) || \"\") || (remote ? remote.url : \"\") : \"\";")
    idx = sub1(idx,
               "let url = await firstLandscape([readBackdrop(key), ...(item.heroArtwork || []), ...heroBackdropURLs(item)]);",
               "let url = await firstLandscape([item.tmdbBackdrop, readBackdrop(key), ...(item.heroArtwork || []), ...heroBackdropURLs(item)]);")

    # 5) pump: busca TMDB para todo item sem arte TMDB (como nas séries) e o
    #    banner em tela é atualizado na hora quando a arte chega.
    idx = sub1(idx,
               "        const needs = task.force === true || (!cached && !item.tmdbBackdrop && !item.backdrop && !cands.length);",
               "        const needs = task.force === true || !item.tmdbBackdrop;")
    idx = sub1(idx,
               "              preloadImageURL(item.tmdbBackdrop);\n"
               "              writeBackdrop(task.key, item.tmdbBackdrop);\n"
               "              heroCandidates = null;",
               "              preloadImageURL(item.tmdbBackdrop);\n"
               "              writeBackdrop(task.key, item.tmdbBackdrop);\n"
               "              applyBackdrop(task.key, item.tmdbBackdrop);\n"
               "              heroCandidates = null;")

    # 6) budget 420 -> 640 e séries preservadas na frente dos filmes no fim da fila.
    idx = sub1(idx, "const TMDB_LOOKUP_BUDGET = 420;", "const TMDB_LOOKUP_BUDGET = 640;")
    idx = sub1(idx,
               "  M.slice(0, 200).forEach((m) => queueTMDBArt(m, \"movie\", false));\n"
               "  S.slice(0, 120).forEach((s) => queueTMDBArt(s, \"series\", false));",
               "  S.slice(0, 120).forEach((s) => queueTMDBArt(s, \"series\", false));\n"
               "  M.slice(0, 200).forEach((m) => queueTMDBArt(m, \"movie\", false));")

    # ---- R11-2: erro nunca reduz o Hero a 1 item ----

    # 7) conflito de imagem não mata o item (só pula o slide).
    idx = sub1(idx,
               "      if (!claimHeroWallpaper(url, key)) {\n"
               "        heroWallpaperFailed.add(key);",
               "      if (!claimHeroWallpaper(url, key)) {\n"
               "        /* Rodada 11 (2): conflito de imagem não mata o item — só pula este\n"
               "           slide; o filme volta quando ganhar wallpaper próprio. */\n"
               "        heroRetryAt.set(key, Date.now() + 20000);")

    # 8) válvula de recuperação (nunca preso em 1 item).
    idx = sub1(idx,
               "function fillHeroPool() {\n"
               "  if (heroFillBusy || app.mode === \"demo\" || !M.length) return;\n"
               "  try {\n"
               "    if (heroMovies().length >= HERO_MAX_SLIDES) return;",
               "function fillHeroPool() {\n"
               "  if (heroFillBusy || app.mode === \"demo\" || !M.length) return;\n"
               "  try {\n"
               "    /* Rodada 11 (2): nunca regredir a 1 item — se a faixa encolheu demais\n"
               "       após erros, as falhas antigas voltam a ser tentadas. */\n"
               "    if (heroMovies().length < 6 && (heroWallpaperFailed.size || heroRetryAt.size)) {\n"
               "      heroWallpaperFailed.clear();\n"
               "      heroRetryAt.clear();\n"
               "      heroCandidates = null;\n"
               "    }\n"
               "    if (heroMovies().length >= HERO_MAX_SLIDES) return;")

    # 9) heroMovies() nunca lança erro (montagem/troca isolada por item).
    idx = sub1(idx,
               "function heroMovies() {\n"
               "  if (app.mode === \"demo\") return M.slice(0, 4).map((item, i) => [item, i]).filter((pair) => heroHasWallpaper(pair[0]));\n"
               "  if (!heroCandidates || heroCandidates.length && heroCandidates[0][0] !== M[heroCandidates[0][1]] || !heroCandidates.length && M.length) {\n"
               "    heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0])));\n"
               "  }\n"
               "  return heroCandidates;\n"
               "}",
               "function heroMovies() {\n"
               "  if (app.mode === \"demo\") return M.slice(0, 4).map((item, i) => [item, i]).filter((pair) => heroHasWallpaper(pair[0]));\n"
               "  /* Rodada 11 (2): montagem/troca nunca quebra a faixa — erro em um item ou\n"
               "     imagem pula só ele; os demais filmes distintos continuam no Hero. */\n"
               "  try {\n"
               "    if (!heroCandidates || heroCandidates.length && heroCandidates[0][0] !== M[heroCandidates[0][1]] || !heroCandidates.length && M.length) {\n"
               "      heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0])));\n"
               "    }\n"
               "    return heroCandidates;\n"
               "  } catch (e) {\n"
               "    return heroCandidates || [];\n"
               "  }\n"
               "}")

    # ---- R11-3: pastas "Lançamentos" sempre no Hero ----

    # 10) helpers + ordem: lançamentos primeiro (Hero, fill e preload herdam).
    idx = sub1(idx,
               "const sortedHomeMovies = () => orderItems(M.map((m, i) => [m, i]), \"rated\");",
               LANC_HELPERS + "const sortedHomeMovies = () => lancamentosFirst(orderItems(M.map((m, i) => [m, i]), \"rated\"));")

    return idx


def main():
    idx = open(INDEX, encoding="utf-8").read()
    idx = patch_index_round11(idx)
    open(INDEX, "w", encoding="utf-8").write(idx)
    print("patch_round11 ok, index:", len(idx))


if __name__ == "__main__":
    main()
