# -*- coding: utf-8 -*-
"""Rodada 16 — Hero de Filmes no padrão do Hero de Séries + foco com o formato
do botão (index.html):

R16-1 (Hero de Filmes — padrão do Hero de Séries):
  (a) openMovie/openSeries: em qualquer saída antecipada o item nunca fica
      com _infoLoaded=false (bloqueava para sempre a carga do banner).
  (b) settle do applyBackdrop: o fallback do app só é aplicado quando EXISTE
      (modo demo) — em conta real a imagem nunca é zerada (src="" derrubava o
      formato do herói e gerava loop de erro).
  (c) banner do provedor continua provisório até o TMDB confirmar (ou dizer
      que não tem arte) — falha de rede do TMDB reabre a busca, como nas
      séries; nada de travar imagem errada para sempre.

R16-2 (seleção com o controle — adaptada ao formato do botão):
  o anel de foco passa a ser box-shadow (acompanha o border-radius — botão
  circular/pílula recebe anel circular) e o outline retangular é removido,
  inclusive no botão do splash (#launch-splash).
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")


def sub1(txt, old, new, count=1):
    n = txt.count(old)
    assert n == count, "ancora esperada %dx, achadas %d: %r" % (count, n, old[:70])
    return txt.replace(old, new)


def patch_index_round16(idx):
    if "Rodada 16 (1)" in idx:
        return idx

    # ---- R16-1 (a): saída antecipada nunca deixa _infoLoaded=false ----
    idx = sub1(idx,
               "  if (!go(\"sdetail\")) {\n"
               "    app.seriesLoading = false;\n"
               "    return;\n"
               "  }",
               "  if (!go(\"sdetail\")) {\n"
               "    app.seriesLoading = false;\n"
               "    /* Rodada 16 (1): saida antecipada nunca bloqueia a carga do banner. */\n"
               "    selected._infoLoaded = true;\n"
               "    return;\n"
               "  }")

    idx = sub1(idx,
               "  if (!go(\"mdetail\")) {\n"
               "    app.movieLoading = false;\n"
               "    return;\n"
               "  }",
               "  if (!go(\"mdetail\")) {\n"
               "    app.movieLoading = false;\n"
               "    /* Rodada 16 (1): saida antecipada nunca bloqueia a carga do banner. */\n"
               "    selected._infoLoaded = true;\n"
               "    return;\n"
               "  }")

    # ---- R16-1 (b): fallback do settle nunca zera a imagem ----
    idx = sub1(idx,
               "      el.classList.remove(\"landscape\");\n"
               "      if ((image.getAttribute(\"src\") || \"\").indexOf(\"demo-hero-\") < 0) image.src = appWallpaperSrc(key);",
               "      el.classList.remove(\"landscape\");\n"
               "      /* Rodada 16 (1): fallback so quando EXISTE (demo) — em conta real a\n"
               "         imagem nunca e zerada (src=\"\" derrubava o formato do herói). */\n"
               "      const fb = appWallpaperSrc(key);\n"
               "      if (fb && image.getAttribute(\"src\") !== fb && (image.getAttribute(\"src\") || \"\").indexOf(\"demo-hero-\") < 0) image.src = fb;")

    # ---- R16-1 (c): provisório x final (TMDB confirma, como nas séries) ----
    idx = sub1(idx,
               "    try {\n"
               "      /* Rodada 7 (A) + Rodada 11 (1): TMDB primeiro — como nas séries, a arte\n"
               "         oficial 16:9 tem prioridade e SUBSTITUI o banner genérico do provedor\n"
               "         (que antes bloqueava a busca); TVMaze/iTunes viram fallback. */\n"
               "      if (query) {\n"
               "        const tmdb = await tmdbArtwork(item, kind);\n"
               "        if (tmdb) {\n"
               "          if (tmdb.poster) item.tmdbPoster = item.tmdbPoster || tmdb.poster;\n"
               "          if (tmdb.backdrop) {\n"
               "            item.tmdbBackdrop = item.tmdbBackdrop || tmdb.backdrop;\n"
               "            if (tmdb.backdrop !== cached && await verifyLandscape(tmdb.backdrop)) found = tmdb.backdrop;\n"
               "          }\n"
               "        }\n"
               "      }",
               "    let tmdbConfirmed = false, tmdbRetry = false;\n"
               "    try {\n"
               "      /* Rodada 7 (A) + Rodada 11 (1): TMDB primeiro — como nas séries, a arte\n"
               "         oficial 16:9 tem prioridade e SUBSTITUI o banner genérico do provedor\n"
               "         (que antes bloqueava a busca); TVMaze/iTunes viram fallback. */\n"
               "      if (query) {\n"
               "        const tmdb = await tmdbArtwork(item, kind);\n"
               "        if (tmdb) {\n"
               "          if (tmdb.retry) tmdbRetry = true;\n"
               "          if (tmdb.poster) item.tmdbPoster = item.tmdbPoster || tmdb.poster;\n"
               "          if (tmdb.backdrop) {\n"
               "            item.tmdbBackdrop = item.tmdbBackdrop || tmdb.backdrop;\n"
               "            if (tmdb.backdrop !== cached && await verifyLandscape(tmdb.backdrop)) { found = tmdb.backdrop; tmdbConfirmed = true; }\n"
               "          }\n"
               "        }\n"
               "      }")

    idx = sub1(idx,
               "    if (found) {\n"
               "      if (hero) verifiedHeroBackdrops.add(found);\n"
               "      item.backdrop = found;\n"
               "      item.backdropFinal = true;\n"
               "      writeBackdrop(key, found);\n"
               "      applyBackdrop(key, found);\n"
               "    }",
               "    if (found) {\n"
               "      if (hero) verifiedHeroBackdrops.add(found);\n"
               "      item.backdrop = found;\n"
               "      /* Rodada 16 (1): o banner do provedor é provisório — só vira FINAL\n"
               "         quando o TMDB confirma (ou responde que não tem arte); falha de\n"
               "         rede do TMDB reabre a busca, como nas séries. */\n"
               "      item.backdropFinal = tmdbConfirmed || !tmdbRetry;\n"
               "      writeBackdrop(key, found);\n"
               "      applyBackdrop(key, found);\n"
               "    }")

    # ---- R16-2: foco com o formato do botão (box-shadow segue o raio) ----
    idx = sub1(idx,
               "#launch-splash button:focus{outline:2px solid #fff;outline-offset:2px}",
               "#launch-splash button:focus{outline:none;box-shadow:0 0 0 2px #fff,0 0 16px rgba(255,255,255,.35)}")

    idx = sub1(idx,
               "button[data-f]:focus{outline:2px solid #fff;outline-offset:3px}",
               "button[data-f]:focus{outline:none}")

    idx = sub1(idx,
               ".shared-dock .di[data-f]:focus,.six-grid [data-f]:focus,.detail-hscroll [data-f]:focus{transform:none;outline:2px solid #FFFFFF;outline-offset:-3px}",
               ".shared-dock .di[data-f]:focus,.six-grid [data-f]:focus,.detail-hscroll [data-f]:focus{transform:none;outline:none;box-shadow:inset 0 0 0 2px #FFFFFF,0 0 0 2px #fff,0 0 26px rgba(255,255,255,.4)!important}")

    idx = sub1(idx,
               ".qr-link:focus{outline:2px solid #FFFFFF;outline-offset:-2px;box-shadow:inset 0 0 0 2px #FFFFFF}",
               ".qr-link:focus{outline:none;box-shadow:inset 0 0 0 2px #FFFFFF}")

    idx = sub1(idx,
               ".bar-action:focus{outline:2px solid white}",
               ".bar-action:focus{outline:none;box-shadow:0 0 0 2px #fff}")

    idx = sub1(idx,
               ".file-label:focus-within{outline:2px solid white}",
               ".file-label:focus-within{outline:none;box-shadow:0 0 0 2px #fff}")

    # garantia global: nenhum anel retangular (outline) sobrevive.
    idx = sub1(idx,
               "[data-f]:focus{z-index:6;box-shadow:0 0 0 2px #fff,0 0 26px rgba(255,255,255,.4)!important;transform:translateY(-2px) scale(1.03)}",
               "/* Rodada 16 (2): selecao do controle com o formato do botao — o anel\n"
               "   (box-shadow) acompanha o border-radius; outline retangular removido. */\n"
               "[data-f]:focus{z-index:6;outline:none;box-shadow:0 0 0 2px #fff,0 0 26px rgba(255,255,255,.4)!important;transform:translateY(-2px) scale(1.03)}")

    return idx
