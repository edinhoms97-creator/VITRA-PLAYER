# -*- coding: utf-8 -*-
"""Rodada 17 — VITRA-PLAYER (patch idempotente em index.html):

Restaura APENAS o Hero dos filmes (banner do detalhe) da implementação
CONFIRMADA pelo usuário — Rodadas 9–12 (commits 99a805d..120bbf2; R11
"Séries replicado para Filmes/Hero"), o ponto da conversa em que o usuário
confirmou o funcionamento ("pra celular já funciona não mude ok"): o banner
do detalhe usava o wallpaper do app (demo-hero-1..4.jpg) como "fallback
seguro do banner" (Rodada 9) e a arte real (provedor/TMDB) pintava por cima
quando chegava ("banner atualizado sozinho", Rodada 11).

A Rodada 13 pediu "os wallpapers demo... nunca mais aparecem no Hero DA HOME"
e a implementação aplicou a guarda GLOBALMENTE (appWallpaperSrc) — o Hero dos
filmes (detalhe) perdeu o fallback e "parou de carregar no formato que estava
funcionando" (formato pôster em vez do banner paisagem).

Mudanças — SÓ a superfície do Hero de Filmes (detalhe):
  (a) detailWallpaperSrc(key): cópia literal da appWallpaperSrc confirmada.
  (b) backdropArtwork (hero do detalhe): cadeia `known` termina em
      detailWallpaperSrc (a cópia da versão confirmada) — arte real segue em
      prioridade; o wallpaper é o banner provisório, como confirmado.
  (c) applyBackdrop/settle (pintor do banner do detalhe): fallback fb =
      detailWallpaperSrc — cópia literal do settle da versão confirmada.
Nada mais muda: Home hero (R13-1/R15-2 intactos), openMovie/openSeries
(carregamento v13 intacto), TMDB/fila, foco (R16-2), camada TV.
"""

import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patched", "assets")
INDEX = os.path.join(BASE, "index.html")

WALLPAPER_FN = (
    "\n/* Rodada 17 (1): Hero dos filmes restaurado da versao confirmada\n"
    "   (Rodadas 9-12 - commit ce23e39, 'Séries replicado para Filmes/Hero'):\n"
    "   o wallpaper do app (demo-hero-1..4.jpg - artes 16:9 que ja vem no APK)\n"
    "   e o fallback seguro do banner do DETALHE. Arte real (provedor/TMDB)\n"
    "   continua em prioridade e pinta por cima quando chega. A guarda de\n"
    "   demonstracao da Rodada 13 vale para o Hero DA HOME - o Hero dos filmes\n"
    "   (detalhe) recupera o banner exatamente como o usuario confirmou. */\n"
    "function detailWallpaperSrc(key) {\n"
    "  const s = String(key || \"vitra\");\n"
    "  let h = 0;\n"
    "  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;\n"
    "  return heroLocalURL(Math.abs(h) % 4);\n"
    "}\n"
)


def apply():
    with open(INDEX, encoding="utf-8") as fh:
        h = fh.read()
    orig = h

    # (a) a função nova entra junto da appWallpaperSrc (uma única vez)
    if "function detailWallpaperSrc" not in h:
        old = "function appWallpaperSrc(key) {\n  /* Rodada 13 (1): wallpapers demo (demo-hero-1..4) somente no modo\n"
        assert h.count(old) == 1, "appWallpaperSrc R13 unica"
        h = h.replace(old, WALLPAPER_FN + "\nfunction appWallpaperSrc(key) {\n  /* Rodada 13 (1): wallpapers demo (demo-hero-1..4) somente no modo\n")

    # (b) backdropArtwork: cadeia known termina no wallpaper do detalhe (cópia
    #     da versão confirmada) — era appWallpaperSrc (guardada desde a R13).
    old = "|| heroBackdropURLs(item)[0] || appWallpaperSrc(key);"
    if h.count(old) == 1:
        h = h.replace(old, "|| heroBackdropURLs(item)[0] || detailWallpaperSrc(key);")
    assert "heroBackdropURLs(item)[0] || detailWallpaperSrc(key);" in h, "backdropArtwork known restaurado"

    # (c) settle do applyBackdrop: fallback do banner = cópia da versão confirmada
    old = "      const fb = appWallpaperSrc(key);\n      if (fb && image.getAttribute(\"src\") !== fb"
    assert h.count(old) == 1, "settle fb unico"
    h = h.replace(old, "      const fb = detailWallpaperSrc(key);\n      if (fb && image.getAttribute(\"src\") !== fb")

    if h != orig:
        with open(INDEX, "w", encoding="utf-8") as fh:
            fh.write(h)
    print("R17: wallpaper do banner do detalhe restaurado =", h.count("detailWallpaperSrc(key)"),
          "usos + fn; known restaurado =", "heroBackdropURLs(item)[0] || detailWallpaperSrc(key);" in h)


if __name__ == "__main__":
    apply()
