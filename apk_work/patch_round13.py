# -*- coding: utf-8 -*-
"""Rodada 13 — VITRA-PLAYER (patches idempotentes em index.html):

R13-1 (isolamento do modo demonstração — mobile e TV):
  (a) appWallpaperSrc: wallpapers demo (demo-hero-1..4) SOMENTE em modo
      demonstração — em conta ativa/paga o Hero nunca exibe arquivo demo.
  (b) preloadHeroFallback: pré-carrega imagens demo só em demonstração.
  (c) heroCompose: itens do catálogo demo (DEMO_MOVIE_OBJECTS) entram no
      Hero somente em demonstração (reforço ao filtro do dedupeHeroMovies).

R13-2 (TMDB de Filmes exatamente como o de Séries):
  (d) openMovie() espelha openSeries() linha a linha: info do provedor
      (get_vod_info) + backdrop/capa carregam NA MESMA HORA da abertura,
      com _infoLoaded, geração (cancela se saiu da tela) e re-render
      idênticos — a qualidade de carga instantânea das séries vira padrão
      dos filmes.
  (e) updateVisibleBackdrop (mdetail) ganha o mesmo guarda de _infoLoaded
      do sdetail; geração/limpeza de "movie" espelha "series" no cancel.
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")

OPEN_MOVIE = (
    "/* Rodada 13 (2): TMDB/detalhe de Filmes exatamente como o de Series —\n"
    "   info do provedor + backdrop/capa carregam na mesma hora da abertura,\n"
    "   com _infoLoaded, geracao e re-render identicos a openSeries(). */\n"
    "async function openMovie() {\n"
    "  const selected = state.mv;\n"
    "  if (!selected) return;\n"
    "  const willLoad = app.mode === \"xtream\" && !!selected.streamId;\n"
    "  selected._infoLoaded = !willLoad;\n"
    "  app.movieLoading = willLoad;\n"
    "  if (!go(\"mdetail\")) {\n"
    "    app.movieLoading = false;\n"
    "    return;\n"
    "  }\n"
    "  const generation = ++app.movieGeneration;\n"
    "  if (!willLoad) return;\n"
    "  app.movieLoading = true;\n"
    "  rerender();\n"
    "  try {\n"
    "    const data = await api(\"get_vod_info\", { vod_id: selected.streamId });\n"
    "    if (generation !== app.movieGeneration || state.mv !== selected || state.screen !== \"mdetail\") return;\n"
    "    if (data && data.info && data.info.plot) selected.syn = esc(data.info.plot);\n"
    "    const backdrop = backdropCandidate(data && data.info) || backdropCandidate(data && data.movie_data);\n"
    "    if (backdrop) {\n"
    "      selected.backdrop = backdrop;\n"
    "    }\n"
    "    if (!selected.img) {\n"
    "      const cover = coverCandidate(data && data.info) || coverCandidate(data && data.movie_data) || coverCandidate(data);\n"
    "      if (cover) selected.img = cover;\n"
    "    }\n"
    "  } catch (e) {\n"
    "    if (e.name !== \"AbortError\" && generation === app.movieGeneration) toast(\"Não foi possível carregar detalhes: \" + e.message);\n"
    "  } finally {\n"
    "    if (generation === app.movieGeneration) {\n"
    "      app.movieLoading = false;\n"
    "      selected._infoLoaded = true;\n"
    "      if (state.screen === \"mdetail\" && state.mv === selected) rerender();\n"
    "    }\n"
    "  }\n"
    "}\n"
)


def sub1(txt, old, new, count=1):
    n = txt.count(old)
    assert n == count, "ancora esperada %dx, achadas %d: %r" % (count, n, old[:70])
    return txt.replace(old, new)


def patch_index_round13(idx):
    if "Rodada 13 (2): TMDB/detalhe de Filmes" in idx:
        return idx

    # ---- R13-1: isolamento do modo demonstração ----

    # (a) wallpapers demo só em demonstração.
    idx = sub1(idx,
               "function appWallpaperSrc(key) {\n"
               "  const s = String(key || \"vitra\");",
               "function appWallpaperSrc(key) {\n"
               "  /* Rodada 13 (1): wallpapers demo (demo-hero-1..4) somente no modo\n"
               "     demonstracao — em conta ativa/paga o Hero nunca exibe arquivo demo. */\n"
               "  if (app.mode !== \"demo\") return \"\";\n"
               "  const s = String(key || \"vitra\");")

    # (b) pré-carregamento demo só em demonstração.
    idx = sub1(idx,
               "function preloadHeroFallback(position) {\n"
               "  const url = heroLocalURL(position);",
               "function preloadHeroFallback(position) {\n"
               "  /* Rodada 13 (1): pre-load de imagem demo somente no modo demonstracao. */\n"
               "  if (app.mode !== \"demo\") return;\n"
               "  const url = heroLocalURL(position);")

    # (c) itens demo só em demonstração (recurso do compositor do Hero).
    idx = sub1(idx,
               "    const item = pair && pair[0];\n"
               "    if (!item) continue;\n"
               "    const kind = heroFolderKind(item);",
               "    const item = pair && pair[0];\n"
               "    if (!item) continue;\n"
               "    /* Rodada 13 (1): itens do catalogo demo somente no modo demonstracao. */\n"
               "    if (app.mode !== \"demo\" && DEMO_MOVIE_OBJECTS.has(item)) continue;\n"
               "    const kind = heroFolderKind(item);")

    # ---- R13-2: TMDB de Filmes = TMDB de Séries ----

    # (d) openMovie espelhando openSeries + todas as entradas de mdetail.
    idx = sub1(idx,
               "ACT.series = (t) => {\n"
               "  state.sr = S[Number(t.dataset.v)];\n"
               "  state.season = 1;\n"
               "  openSeries();\n"
               "};",
               OPEN_MOVIE +
               "\nACT.series = (t) => {\n"
               "  state.sr = S[Number(t.dataset.v)];\n"
               "  state.season = 1;\n"
               "  openSeries();\n"
               "};")

    idx = sub1(idx,
               "  movie(t) {\n"
               "    state.mv = M[+t.dataset.v];\n"
               "    go(\"mdetail\");\n"
               "  },",
               "  movie(t) {\n"
               "    state.mv = M[+t.dataset.v];\n"
               "    openMovie();\n"
               "  },")

    idx = sub1(idx,
               "      state.mv = M.find((m) => m.t === w.t) || mv(w.t, 2023, 7.8, \"Drama\", w.kind, w.hue, {});\n"
               "      go(\"mdetail\");",
               "      state.mv = M.find((m) => m.t === w.t) || mv(w.t, 2023, 7.8, \"Drama\", w.kind, w.hue, {});\n"
               "      openMovie();")

    idx = sub1(idx,
               "    state.mv = M.find((x) => x.t === w.t) || w;\n"
               "    go(\"mdetail\");",
               "    state.mv = M.find((x) => x.t === w.t) || w;\n"
               "    openMovie();")

    # (e) guarda de _infoLoaded do mdetail igual ao do sdetail.
    idx = sub1(idx,
               "  } else if (state.screen === \"mdetail\") ensureBackdrop(state.mv, \"movie\");",
               "  } else if (state.screen === \"mdetail\" && !app.movieLoading && (app.mode !== \"xtream\" || (state.mv && state.mv._infoLoaded))) ensureBackdrop(state.mv, \"movie\");")

    # geração de "movie" espelhando "series".
    idx = sub1(idx,
               "const app = { connectGeneration: 0, seriesGeneration: 0, xmlGeneration: 0,",
               "const app = { connectGeneration: 0, seriesGeneration: 0, movieGeneration: 0, xmlGeneration: 0,")

    idx = sub1(idx,
               "  app.seriesGeneration = (app.seriesGeneration || 0) + 1;\n"
               "  app.seriesLoading = false;\n"
               "  app.xmlGeneration = (app.xmlGeneration || 0) + 1;",
               "  app.seriesGeneration = (app.seriesGeneration || 0) + 1;\n"
               "  app.seriesLoading = false;\n"
               "  app.movieGeneration = (app.movieGeneration || 0) + 1;\n"
               "  app.movieLoading = false;\n"
               "  app.xmlGeneration = (app.xmlGeneration || 0) + 1;")

    return idx


def main():
    idx = open(INDEX, encoding="utf-8").read()
    idx = patch_index_round13(idx)
    open(INDEX, "w", encoding="utf-8").write(idx)
    print("patch_round13 ok, index:", len(idx))


if __name__ == "__main__":
    main()
