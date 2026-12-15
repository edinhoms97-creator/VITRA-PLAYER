# -*- coding: utf-8 -*-
"""Rodada 15 — contenção/finalização (index.html):

R15-1 (reversão — atualização do Hero de Filmes e Séries):
      desfaz os ajustes extras do repaint do TMDB (Rodada 14-4) e restaura
      EXATAMENTE o comportamento anterior que funcionava: a chegada de arte
      volta a repintar o Hero/banners e o rodapé do applyBackdrop volta ao
      texto original. O restante estável permanece intacto.

R15-2 (Hero da Home):
      pasta Lançamentos e pasta Nacional (e quaisquer equivalentes, com
      acentos/caixa) anuladas por completo; o Hero volta a se alimentar de um
      pool COMPLETO (reordenado por gênero em ondas de 5) e a crescer até
      30 itens distintos com wallpaper válido, sem repetir item/imagem —
      a arte TMDB que chega (agora com repaint restaurado) completa o alvo.
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")

HERO_R15 = (
    "/* Rodada 15 (2): Hero da Home — 30 itens distintos com wallpaper valido\n"
    "   (sem repetir item/imagem); pasta Lancamentos/Nacional e equivalentes\n"
    "   anuladas por completo. O pool e reordenado por genero (ondas de 5) e\n"
    "   o compositor cresce ate 30 conforme a arte TMDB chega. */\n"
    "const HERO_PICK_MAX = 30;\n"
    "function heroFolderKind(item) {\n"
    "  const s = normLanc((item && item.g) || \"\") + \" \" + normLanc((item && item.cat) || \"\");\n"
    "  if (s.indexOf(\"nacional\") >= 0 || s.indexOf(\"lancament\") >= 0) return \"blocked\";\n"
    "  if (s.indexOf(\"4k\") >= 0 || s.indexOf(\"uhd\") >= 0) return \"4k\";\n"
    "  return \"genre\";\n"
    "}\n"
    "function heroCompose(list) {\n"
    "  const groups = new Map();\n"
    "  for (const pair of list) {\n"
    "    const item = pair && pair[0];\n"
    "    if (!item) continue;\n"
    "    /* Rodada 13 (1): itens do catalogo demo somente no modo demonstracao. */\n"
    "    if (app.mode !== \"demo\" && DEMO_MOVIE_OBJECTS.has(item)) continue;\n"
    "    /* Rodada 15 (2): Lancamentos/Nacional (e equivalentes) nunca entram. */\n"
    "    if (heroFolderKind(item) === \"blocked\") continue;\n"
    "    const g = normLanc((item && item.g) || \"\") || \"outros\";\n"
    "    if (!groups.has(g)) groups.set(g, []);\n"
    "    groups.get(g).push(pair);\n"
    "  }\n"
    "  const out = [];\n"
    "  let added = true;\n"
    "  while (added) {\n"
    "    added = false;\n"
    "    for (const ent of groups) {\n"
    "      const take = ent[1].splice(0, 5);\n"
    "      if (take.length) {\n"
    "        for (const p of take) out.push(p);\n"
    "        added = true;\n"
    "      }\n"
    "    }\n"
    "  }\n"
    "  return out;\n"
    "}\n"
)


def sub1(txt, old, new, count=1):
    n = txt.count(old)
    assert n == count, "ancora esperada %dx, achadas %d: %r" % (count, n, old[:70])
    return txt.replace(old, new)


def patch_index_round15(idx):
    if "Rodada 15 (2): Hero da Home" in idx:
        return idx

    # ---- R15-1: reversão do repaint do TMDB (Rodada 14-4) ----
    idx = sub1(idx,
               "              heroCandidates = null;\n"
               "              /* Rodada 14 (4): chegada de arte atualiza SOMENTE a imagem\n"
               "                 (applyBackdrop/showHeroImage) — sem recarregar componentes. */",
               "              heroCandidates = null;\n"
               "              try {\n"
               "                const hero = $(\"#hero\", scr());\n"
               "                if (state.screen === \"home\" && hero && !hero.contains(document.activeElement)) repaintHero();\n"
               "              } catch (e) {}",
               count=2)

    idx = sub1(idx,
               "        heroRetryAt.set(key, Date.now() + 20000);\n"
               "        heroCandidates = null;\n"
               "        return \"\";",
               "        heroRetryAt.set(key, Date.now() + 20000);\n"
               "        heroCandidates = null;\n"
               "        if (state.screen === \"home\") setTimeout(() => repaintHero(), 400);\n"
               "        return \"\";")

    idx = sub1(idx,
               "      el.classList.remove(\"landscape\");\n"
               "      const fb = appWallpaperSrc(key);\n"
               "      if (fb && image.getAttribute(\"src\") !== fb && (image.getAttribute(\"src\") || \"\").indexOf(\"demo-hero-\") < 0) image.src = fb;",
               "      el.classList.remove(\"landscape\");\n"
               "      if ((image.getAttribute(\"src\") || \"\").indexOf(\"demo-hero-\") < 0) image.src = appWallpaperSrc(key);")

    # ---- R15-2: Hero da Home — 30 itens, sem Lançamentos/Nacional ----
    idx = sub1(idx,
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
               "}\n",
               HERO_R15)

    return idx
