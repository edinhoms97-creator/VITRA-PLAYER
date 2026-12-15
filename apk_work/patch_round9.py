# -*- coding: utf-8 -*-
"""Rodada 9 — VITRA-PLAYER (patches idempotentes em index.html):

R9-1 (capas/wallpapers com fallback seguro, mobile+TV):
  (a) tmdbArtwork: cancelamento de navegacao (cancelPendingRequests -> AbortError)
      ou queda de rede NAO envenena mais o cache (antes: arte vazia gravada por
      3 dias + cache de memoria vazio = capas mortas). Proxima chamada tenta de
      novo; a fila de preload tambem volta a tentar.
  (b) Banner de detalhes nunca vazio nem com pôster estourado: a cadeia de
      imagem do backdrop termina nos wallpapers do app (demo-hero-1..4.jpg);
      imagem que falha ou nao e paisagem (retrato) vira wallpaper do app.
  (c) applyBackdrop assenta a classe "landscape" com verificacao de proporcao
      (>= 1.4) — retrato nao entra mais no banner.

R9-2 (Hero da home: imagem nunca repetida, minimo 12 itens, mobile+TV):
  (d) claimHeroWallpaper/distinctWallpaperHero: item do Hero cuja imagem ja foi
      usada por outro item e descartado (pula para o proximo com imagem distinta).
  (e) fetchHeroWallpaper: imagem repetida resolvida em segundo plano tambem
      derruba o item do Hero; showHeroImage so aceita wallpaper de verdade
      (regra estrita R5: retrato nao e wallpaper).
"""

import os
import re

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")


def sub1(txt, old, new):
    n = txt.count(old)
    assert n == 1, "ancora esperada 1x, achadas %d: %r" % (n, old[:70])
    return txt.replace(old, new)


HELPERS = (
    "/* Rodada 9 (1): wallpapers que ja vem no app (demo-hero-1..4.jpg) - fallback\n"
    "   seguro do banner quando TMDB/provedor nao traz paisagem valida. */\n"
    "function appWallpaperSrc(key) {\n"
    "  const s = String(key || \"vitra\");\n"
    "  let h = 0;\n"
    "  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;\n"
    "  return heroLocalURL(Math.abs(h) % 4);\n"
    "}\n"
    "function landscapeOK(img) {\n"
    "  return !!img && img.naturalWidth > 0 && img.naturalHeight > 0 && img.naturalWidth / img.naturalHeight >= 1.4;\n"
    "}\n"
)

CLAIM_MODULE = (
    "/* Rodada 9 (2): itens do Hero nunca com a mesma imagem. */\n"
    "const heroWallpaperOwners = new Map();\n"
    "function claimHeroWallpaper(url, key) {\n"
    "  const norm = String(url || \"\").trim();\n"
    "  if (!norm) return true;\n"
    "  const owner = heroWallpaperOwners.get(norm);\n"
    "  if (owner && owner !== key) return false;\n"
    "  heroWallpaperOwners.set(norm, key);\n"
    "  return true;\n"
    "}\n"
    "function heroKnownWallpaper(item) {\n"
    "  const key = backdropKey(item, \"movie\"), img = heroImages.get(key);\n"
    "  return String((img && img.url) || readBackdrop(key) || (item && item.tmdbBackdrop) || (item && item.backdrop) || (item && item.heroArtwork && item.heroArtwork[0]) || \"\");\n"
    "}\n"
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
    "}\n"
)


def patch_index_round9(idx):
    if "Rodada 9 (1): cancelamento de navegacao" in idx:
        return idx

    # 1) tmdbArtwork: aborto/erro de rede nao grava arte vazia nem satura o cache.
    old = (
        "    } catch (e) {\n"
        "      /* sem rede / sem match \u2014 mantem os fallbacks atuais */\n"
        "    }\n"
        "    tmdbCache.set(cacheKey, out);\n"
        "    tmdbArtSave(cacheKey, out);"
    )
    new = (
        "    } catch (e) {\n"
        "      /* Rodada 9 (1): cancelamento de navegacao/queda de rede nao envenena o\n"
        "         cache (nada de arte vazia gravada) - a proxima chamada tenta de novo. */\n"
        "      tmdbCache.delete(cacheKey);\n"
        "      out.retry = true;\n"
        "      return out;\n"
        "    }\n"
        "    tmdbCache.set(cacheKey, out);\n"
        "    tmdbArtSave(cacheKey, out);"
    )
    idx = sub1(idx, old, new)

    # 2) pumpTMDBPreload: vazio por cancelamento nao trava o item; aborto volta pra fila.
    old = (
        "          } else {\n"
        "            tmdbLookupFailed.add(task.key);\n"
        "          }\n"
        "        } else if (item.tmdbBackdrop) {"
    )
    new = (
        "          } else {\n"
        "            /* Rodada 9 (1): vazio por cancelamento nao trava o item nem a fila. */\n"
        "            if (!(art && art.retry)) tmdbLookupFailed.add(task.key);\n"
        "            tmdbPreloadQueued.delete(task.key);\n"
        "          }\n"
        "        } else if (item.tmdbBackdrop) {"
    )
    idx = sub1(idx, old, new)

    old = (
        "      } catch (e) {\n"
        "        /* sem rede \u2014 segue sem arte extra */\n"
        "      }\n"
        "      tmdbPreloadActive--;"
    )
    new = (
        "      } catch (e) {\n"
        "        /* Rodada 9 (1): cancelo nao e falha de lookup - volta pra fila. */\n"
        "        tmdbPreloadQueued.delete(task.key);\n"
        "        if (!e || e.name !== \"AbortError\") tmdbLookupFailed.add(task.key);\n"
        "      }\n"
        "      tmdbPreloadActive--;"
    )
    idx = sub1(idx, old, new)

    # 3) helpers: appWallpaperSrc + landscapeOK (antes de backdropArtwork).
    idx = sub1(
        idx,
        "function backdropArtwork(item, kind, extra = \"\") {",
        HELPERS + "\nfunction backdropArtwork(item, kind, extra = \"\") {",
    )

    # 4) cadeia de imagem do backdrop termina nos wallpapers do app (nunca vazio).
    idx = sub1(
        idx,
        "heroBackdropURLs(item)[0] || safeURL(item.tmdbBackdrop || \"\") || \"\";",
        "heroBackdropURLs(item)[0] || safeURL(item.tmdbBackdrop || \"\") || appWallpaperSrc(key);",
    )

    # 5) applyBackdrop: assentamento com proporcao + fallback wallpaper do app.
    old = (
        "function applyBackdrop(key, url) {\n"
        "  if (!url) return;\n"
        "  $$(\"[data-backdrop-key]\").filter((el) => el.dataset.backdropKey === key).forEach((el) => {\n"
        "    const image = el.querySelector(\".landscape-img\");\n"
        "    if (!image) return;\n"
        "    if (image.getAttribute(\"src\") === url) return;\n"
        "    image.onload = () => {\n"
        "      el.classList.toggle(\"landscape\", image.naturalHeight > 0);\n"
        "    };\n"
        "    image.onerror = () => el.classList.remove(\"landscape\");\n"
        "    image.src = url;\n"
        "    if (image.complete && image.naturalWidth) image.onload();\n"
        "  });\n"
        "}"
    )
    new = (
        "function applyBackdrop(key, url) {\n"
        "  if (!url) return;\n"
        "  $$(\"[data-backdrop-key]\").filter((el) => el.dataset.backdropKey === key).forEach((el) => {\n"
        "    const image = el.querySelector(\".landscape-img\");\n"
        "    if (!image) return;\n"
        "    /* Rodada 9 (1): banner nunca vazio nem com poster estourado - imagem que\n"
        "       falha ou nao e paisagem vira wallpaper do app (demo-hero-1..4.jpg). */\n"
        "    const settle = () => {\n"
        "      if (landscapeOK(image)) {\n"
        "        el.classList.add(\"landscape\");\n"
        "        return;\n"
        "      }\n"
        "      el.classList.remove(\"landscape\");\n"
        "      if ((image.getAttribute(\"src\") || \"\").indexOf(\"demo-hero-\") < 0) image.src = appWallpaperSrc(key);\n"
        "    };\n"
        "    image.onload = settle;\n"
        "    image.onerror = settle;\n"
        "    if (image.getAttribute(\"src\") !== url) image.src = url;\n"
        "    if (image.complete) settle();\n"
        "  });\n"
        "}"
    )
    idx = sub1(idx, old, new)

    # 6) showHeroImage: retrato nao e wallpaper (R5) - o item sai do Hero.
    old = (
        "  const visible = () => {\n"
        "    if (img.getAttribute(\"src\") !== url) return;\n"
        "    box.classList.toggle(\"landscape\", img.naturalHeight > 0);\n"
        "  };"
    )
    new = (
        "  const visible = () => {\n"
        "    if (img.getAttribute(\"src\") !== url) return;\n"
        "    /* Rodada 9 (2): retrato nao e wallpaper - o item sai do Hero (regra estrita). */\n"
        "    if (!landscapeOK(img)) {\n"
        "      img.onerror();\n"
        "      return;\n"
        "    }\n"
        "    box.classList.add(\"landscape\");\n"
        "  };"
    )
    idx = sub1(idx, old, new)

    # 7) fetchHeroWallpaper: imagem repetida resolvida derruba o item do Hero.
    old = (
        "    if (url) {\n"
        "      if (heroImages.size >= 24) heroImages.delete(heroImages.keys().next().value);\n"
        "      heroImages.set(key, { url });\n"
        "      writeBackdrop(key, url);\n"
        "    } else {"
    )
    new = (
        "    if (url) {\n"
        "      /* Rodada 9 (2): imagem repetida entre itens nao entra no Hero - o item\n"
        "         sai e o proximo com wallpaper distinto assume o slide. */\n"
        "      if (!claimHeroWallpaper(url, key)) {\n"
        "        heroWallpaperFailed.add(key);\n"
        "        heroCandidates = null;\n"
        "        if (state.screen === \"home\") setTimeout(() => repaintHero(), 400);\n"
        "        return \"\";\n"
        "      }\n"
        "      if (heroImages.size >= 24) heroImages.delete(heroImages.keys().next().value);\n"
        "      heroImages.set(key, { url });\n"
        "      writeBackdrop(key, url);\n"
        "    } else {"
    )
    idx = sub1(idx, old, new)

    # 8) modulo de claims + distinctWallpaperHero (antes de heroMovies).
    idx = sub1(idx, "function heroMovies() {", CLAIM_MODULE + "function heroMovies() {")

    # 9) heroMovies: dedupe final por imagem RESOLVIDA (alem do dedupe R8 de URL).
    idx = sub1(
        idx,
        "heroCandidates = dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0]));",
        "heroCandidates = distinctWallpaperHero(dedupeHeroMovies(sortedHomeMovies()).filter((pair) => heroHasWallpaper(pair[0])));",
    )

    return idx


def main():
    idx = open(INDEX, encoding="utf-8").read()
    idx = patch_index_round9(idx)
    open(INDEX, "w", encoding="utf-8").write(idx)
    print("patch_round9 ok, index:", len(idx))


if __name__ == "__main__":
    main()
