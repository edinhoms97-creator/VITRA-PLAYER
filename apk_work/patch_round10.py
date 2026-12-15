# -*- coding: utf-8 -*-
"""Rodada 10 — VITRA-PLAYER (patches idempotentes em index.html):

R10-1 (Hero da Home: 12 a 30 filmes diferentes, wallpapers visíveis):
  (a) HERO_MAX_SLIDES = 30 — o pool cresce de 12 ate 30 (antes parava em 12 e
      o dedupe cortava em 20).
  (b) Wallpaper IGUAL entre filmes DISTINTOS nao e mais "duplicata": o dedupe
      passa a considerar so capa+titulo; o item com wallpaper repetido nao e
      descartado — ele GANHA wallpaper proprio via TMDB (fillHeroPool) e
      reentra no Hero; a regra "nunca a mesma imagem na tela" continua valendo
      no distinctWallpaperHero (claim por imagem resolvida).
  (c) fillHeroPool resolve as buscas TMDB em PARALELO (6 por vez) — antes era
      fila indiana (1 busca por vez, >2s cada) e o Hero ficava preso em 1 item.

R10-2 (pre-carregamento adiantado dos wallpapers):
  (d) A fila de preload (pump) agora tambem RESOLVE wallpaper proprio para os
      itens com imagem repetida (force) e reabre o pool do Hero a cada arte
      que chega (heroCandidates = null + repaint) — antes a arte chegava e o
      Hero nunca era avisado.
  (e) Preload maior e mais cedo: budget 240 -> 420 buscas, concorrencia 4 -> 6,
      listas de pre-carregamento maiores; kick assim que o catalogo entra
      (cache inicial e rede); preloadHeroWallpapers() aquece os wallpapers do
      Hero em segundo plano (cache de imagem pronto antes de navegar).
  (f) A Home mostra o wallpaper ja resolvido na hora (mesmo cache readBackdrop
      do banner de Filmes/Series) e pre-carrega mais slides adiante (5 -> 12).
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")


def sub1(txt, old, new, count=1):
    n = txt.count(old)
    assert n == count, "ancora esperada %dx, achadas %d: %r" % (count, n, old[:70])
    return txt.replace(old, new)


HERO_COVER_LIST = (
    "function heroCoverList(item) {\n"
    "  const out = [], img = String((item && item.img) || \"\");\n"
    "  if (img.length > 12) out.push(img.split(\"?\")[0].toLowerCase());\n"
    "  return out;\n"
    "}\n"
)

CLAIMED_HELPER = (
    "/* Rodada 10 (1): wallpaper repetido entre filmes distintos nao e duplicata —\n"
    "   o item precisa de wallpaper proprio para entrar no Hero. */\n"
    "function heroWallpaperClaimedByOther(item) {\n"
    "  const key = backdropKey(item, \"movie\"), known = heroKnownWallpaper(item);\n"
    "  if (!known) return false;\n"
    "  const owner = heroWallpaperOwners.get(String(known).trim());\n"
    "  return !!owner && owner !== key;\n"
    "}\n"
)

FILL_POOL_V3 = """function fillHeroPool() {
  if (heroFillBusy || app.mode === "demo" || !M.length) return;
  try {
    if (heroMovies().length >= HERO_MAX_SLIDES) return;
  } catch (e) {
    return;
  }
  heroFillBusy = true;
  (async () => {
    try {
      const seen = new Set(), seenImg = new Set();
      let attempts = 0;
      try {
        heroMovies();
      } catch (e) {}
      const todo = [];
      for (const pair of sortedHomeMovies()) {
        if (todo.length >= 24) break;
        if (++attempts > 160) break;
        const item = pair && pair[0];
        if (!item) continue;
        /* Rodada 10 (1): wallpaper repetido nao e duplicata — o filme ganha
           wallpaper proprio (TMDB) em vez de ser descartado. */
        const repeated = heroWallpaperClaimedByOther(item);
        if (heroHasWallpaper(item) && !repeated) continue;
        const key = backdropKey(item, "movie");
        if (heroWallpaperFailed.has(key)) continue;
        const nk = heroTitleKey(item), imgs = heroCoverList(item);
        if (nk && seen.has(nk)) continue;
        if (imgs.some((u) => seenImg.has(u))) continue;
        if (nk) seen.add(nk);
        imgs.forEach((u) => seenImg.add(u));
        todo.push(pair);
      }
      /* Rodada 10 (2): buscas TMDB em paralelo (6 por vez) — o Hero cresce
         ate HERO_MAX_SLIDES sem fila indiana. */
      for (let i = 0; i < todo.length; i += 6) {
        let size = 0;
        try {
          size = heroMovies().length;
        } catch (e) {
          size = 0;
        }
        if (size >= HERO_MAX_SLIDES) break;
        await Promise.all(todo.slice(i, i + 6).map(async (pair) => {
          const item = pair[0];
          if (!item) return;
          try {
            const tmdb = await tmdbArtwork(item, "movie");
            if (tmdb && tmdb.backdrop) {
              const key = backdropKey(item, "movie"), norm = String(tmdb.backdrop).trim();
              const owner = heroWallpaperOwners.get(norm);
              if (owner && owner !== key) return;
              for (const ent of heroImages) {
                if (ent[0] !== key && ent[1] && String(ent[1].url).trim() === norm) return;
              }
              item.tmdbBackdrop = tmdb.backdrop;
              item.tmdbPoster = item.tmdbPoster || tmdb.poster;
              item.heroArtwork = [tmdb.backdrop].concat(item.heroArtwork || []);
              writeBackdrop(key, tmdb.backdrop);
              heroImages.delete(key);
              heroCandidates = null;
              try {
                const hero = $("#hero", scr());
                if (state.screen === "home" && hero && !hero.contains(document.activeElement)) repaintHero();
              } catch (e) {}
            }
          } catch (e) {}
        }));
      }
    } catch (e) {
      /* sem rede — o Hero fica com os wallpapers que ja tem */
    }
    heroFillBusy = false;
  })();
}
"""

PRELOAD_HERO = (
    "/* Rodada 10 (2): aquece os wallpapers do Hero em segundo plano — cache de\n"
    "   imagem pronto antes de o usuario navegar (mesma qualidade dos banners). */\n"
    "function preloadHeroWallpapers() {\n"
    "  if (app.mode === \"demo\") return;\n"
    "  try {\n"
    "    const list = heroMovies();\n"
    "    for (let i = 0; i < list.length && i < HERO_MIN_SLIDES + 12; i++) {\n"
    "      const item = list[i] && list[i][0];\n"
    "      if (!item) continue;\n"
    "      const key = backdropKey(item, \"movie\");\n"
    "      const url = readBackdrop(key);\n"
    "      if (url) {\n"
    "        preloadImageURL(url);\n"
    "        if (!heroImages.has(key)) heroImages.set(key, { url });\n"
    "      } else {\n"
    "        fetchHeroWallpaper(item);\n"
    "      }\n"
    "    }\n"
    "  } catch (e) {}\n"
    "}\n"
)


def patch_index_round10(idx):
    if "Rodada 10 (1): wallpaper repetido entre filmes" in idx:
        return idx

    # 1) HERO_MAX_SLIDES = 30 (pool de 12 ate 30).
    idx = sub1(idx, "const HERO_MIN_SLIDES = 12;",
               "const HERO_MIN_SLIDES = 12;\nconst HERO_MAX_SLIDES = 30;")

    # 2) heroCoverList: dedupe por capa (wallpaper igual nao e duplicata).
    idx = sub1(idx, "function heroImageList(item) {",
               HERO_COVER_LIST + "function heroImageList(item) {")

    # 3) dedupeHeroMovies + fillHeroPool usam a lista de capas.
    idx = sub1(idx, "const nk = heroTitleKey(item), imgs = heroImageList(item);",
               "const nk = heroTitleKey(item), imgs = heroCoverList(item);", count=2)

    # 4) teto do dedupe: 20 -> HERO_MAX_SLIDES.
    idx = sub1(idx, "    if (out.length >= 20) break;",
               "    if (out.length >= HERO_MAX_SLIDES) break;")

    # 5) helper de wallpaper repetido (antes de heroMovies).
    idx = sub1(idx, "function heroMovies() {",
               CLAIMED_HELPER + "function heroMovies() {")

    # 6) fillHeroPool v3: HERO_MAX_SLIDES + repetidos resolvidos + paralelo 6.
    start = idx.find("function fillHeroPool() {")
    assert start > 0, "fillHeroPool nao encontrada"
    end = idx.find("function currentHero(list) {", start)
    assert end > start, "currentHero nao encontrada"
    idx = idx[:start] + FILL_POOL_V3 + "\n" + idx[end:]

    # 7) queueTMDBArt: flag force para wallpaper repetido.
    idx = sub1(idx, "function queueTMDBArt(item, kind, front) {",
               "function queueTMDBArt(item, kind, front, force) {")
    idx = sub1(idx, "  const entry = { item, kind, key };",
               "  const entry = { item, kind, key, force: force === true };")

    # 8) pump: force resolve wallpaper proprio; chegada de arte reabre o Hero;
    #    concorrencia 4 -> 6.
    idx = sub1(idx,
               "        const needs = !cached && !item.tmdbBackdrop && !item.backdrop && !cands.length;",
               "        const needs = task.force === true || (!cached && !item.tmdbBackdrop && !item.backdrop && !cands.length);")
    old = (
        "            if (art.backdrop) {\n"
        "              item.tmdbBackdrop = item.tmdbBackdrop || art.backdrop;\n"
        "              preloadImageURL(item.tmdbBackdrop);\n"
        "              writeBackdrop(task.key, item.tmdbBackdrop);\n"
        "            }"
    )
    new = (
        "            if (art.backdrop) {\n"
        "              /* Rodada 10 (2): force = wallpaper repetido ganha arte\n"
        "                 propria; chegada de arte reabre o pool do Hero. */\n"
        "              if (task.force === true) {\n"
        "                item.tmdbBackdrop = art.backdrop;\n"
        "                heroImages.delete(task.key);\n"
        "              } else {\n"
        "                item.tmdbBackdrop = item.tmdbBackdrop || art.backdrop;\n"
        "              }\n"
        "              preloadImageURL(item.tmdbBackdrop);\n"
        "              writeBackdrop(task.key, item.tmdbBackdrop);\n"
        "              heroCandidates = null;\n"
        "              try {\n"
        "                const hero = $(\"#hero\", scr());\n"
        "                if (state.screen === \"home\" && hero && !hero.contains(document.activeElement)) repaintHero();\n"
        "              } catch (e) {}\n"
        "            }"
    )
    idx = sub1(idx, old, new)
    idx = sub1(idx, "  while (tmdbPreloadActive < 4 && tmdbPreloadQueue.length) {",
               "  while (tmdbPreloadActive < 6 && tmdbPreloadQueue.length) {")

    # 9) budget 240 -> 420.
    idx = sub1(idx, "const TMDB_LOOKUP_BUDGET = 240;", "const TMDB_LOOKUP_BUDGET = 420;")

    # 10) preloadHeroWallpapers + listas maiores + force nos repetidos.
    idx = sub1(idx, "function preloadTMDBArt() {", PRELOAD_HERO + "function preloadTMDBArt() {")
    idx = sub1(idx, "    sortedHomeMovies().slice(0, 80).forEach((pair) => queueTMDBArt(pair[0], \"movie\", false));",
               "    sortedHomeMovies().slice(0, 160).forEach((pair) => queueTMDBArt(pair[0], \"movie\", false, heroWallpaperClaimedByOther(pair[0])));")
    idx = sub1(idx, "M.slice(0, 120).forEach((m) => queueTMDBArt(m, \"movie\", false));",
               "M.slice(0, 200).forEach((m) => queueTMDBArt(m, \"movie\", false));")
    idx = sub1(idx, "S.slice(0, 80).forEach((s) => queueTMDBArt(s, \"series\", false));",
               "S.slice(0, 120).forEach((s) => queueTMDBArt(s, \"series\", false));")

    # 11) kick no cache inicial do catalogo.
    idx = sub1(idx,
               "  try { heroCandidates = null; heroSelectedKey = \"\"; state.heroI = 0; } catch (e) {}\n  return true;\n}",
               "  try { heroCandidates = null; heroSelectedKey = \"\"; state.heroI = 0; } catch (e) {}\n"
               "  /* Rodada 10 (2): pre-carregamento adiantado — wallpapers em segundo\n"
               "     plano assim que o catalogo entra (cache ou rede). */\n"
               "  try { preloadTMDBArt(); preloadHeroWallpapers(); } catch (e) {}\n"
               "  return true;\n}")

    # 12) Home mostra o wallpaper ja resolvido na hora (cache dos banners).
    idx = sub1(idx,
               "        const key = box.dataset.heroKey;\n"
               "        const cached = heroImages.get(key);\n"
               "        if (cached) showHeroImage(box, key, cached.url);\n"
               "        else fetchHeroWallpaper(item).then((url) => {",
               "        const key = box.dataset.heroKey;\n"
               "        /* Rodada 10 (2): mesmo cache do banner de Filmes/Series — o\n"
               "           wallpaper ja resolvido aparece na hora, sem nova rodada de rede. */\n"
               "        const warm = heroImages.get(key) || (readBackdrop(key) ? { url: readBackdrop(key) } : null);\n"
               "        if (warm) showHeroImage(box, key, warm.url);\n"
               "        else fetchHeroWallpaper(item).then((url) => {")

    # 13) pre-carrega mais slides adiante (5 -> 12).
    idx = sub1(idx, "for (let hi = 1; hi <= 5 && hi < list.length; hi++)",
               "for (let hi = 1; hi <= 12 && hi < list.length; hi++)")

    return idx


def main():
    idx = open(INDEX, encoding="utf-8").read()
    idx = patch_index_round10(idx)
    open(INDEX, "w", encoding="utf-8").write(idx)
    print("patch_round10 ok, index:", len(idx))


if __name__ == "__main__":
    main()
