#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rodada 6 — wallpaper real no banner da tela de detalhes (filmes e series).

Ajuste unico: o painel/banner de detalhes passa a carregar o wallpaper
horizontal do titulo com a MESMA logica de busca/resolucao/fallback usada
no app (hero): campos alternativos do catalogo (heroArtwork/heroBackdropURLs,
incluindo TMDB) e get_vod_info cobrindo info E movie_data. O wallpaper
carregado aparece com mais presenca (opacity .45) no banner, preservando a
legibilidade do texto e dos botoes (ASSISTIR / WATCH LIST / VOLTAR).

Aplicado DEPOIS das rodadas 1-5. Substituicoes com ocorrencia unica (sub1).
"""
import re


def sub1(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("[round6] %s: esperava 1 ocorrencia, achou %d" % (label, n))
    return text.replace(old, new, 1)


# --- busca de wallpaper nos detalhes: mesma resolucao do app/hero ---
ENSURE_OLD = '''    let found = backdropCandidate(item);
    if (hero && found && (found === cached || !await verifyLandscape(found))) found = "";
    if (!found && kind === "movie" && app.mode === "xtream" && app.session && item.streamId) {
      try {
        const result = await api("get_vod_info", { vod_id: item.streamId });
        found = backdropCandidate(result.info);
      } catch (e) {
        if (e.name === "AbortError") return;
      }
    }
    if (found && !await verifyLandscape(found)) found = "";'''

ENSURE_NEW = '''    /* Rodada 6: mesma resolucao de wallpaper do app/hero nos detalhes —
       campos alternativos do catalogo (heroArtwork/heroBackdropURLs, TMDB) e
       get_vod_info cobrindo info E movie_data. */
    const candidates = [backdropCandidate(item), ...(item.heroArtwork || []), ...heroBackdropURLs(item)].filter(Boolean);
    let found = "";
    for (const url of candidates) {
      if (url === cached) continue;
      if (await verifyLandscape(url)) {
        found = url;
        break;
      }
    }
    if (!found && kind === "movie" && app.mode === "xtream" && app.session && item.streamId) {
      try {
        const result = await api("get_vod_info", { vod_id: item.streamId });
        const more = [...heroBackdropURLs(result && result.info), ...heroBackdropURLs(result && result.movie_data), backdropCandidate(result && result.info), backdropCandidate(result && result.movie_data)].filter(Boolean);
        for (const url of more) {
          if (url === cached) continue;
          if (await verifyLandscape(url)) {
            found = url;
            break;
          }
        }
      } catch (e) {
        if (e.name === "AbortError") return;
      }
    }
    if (found && !await verifyLandscape(found)) found = "";'''

# --- render do banner: usa o wallpaper ja conhecido (cache/candidatas) ---
ARTWORK_OLD = ('const poster = safeURL(item.img || ""), key = backdropKey(item, kind), '
               'known = readBackdrop(key) || safeURL(item.backdrop || "");')
ARTWORK_NEW = ('const poster = safeURL(item.img || ""), key = backdropKey(item, kind), '
               'known = readBackdrop(key) || safeURL(item.backdrop || "") '
               '|| (item.heroArtwork && item.heroArtwork[0]) || heroBackdropURLs(item)[0] || "";')

# --- banner com a presenca do wallpaper como no comportamento desejado ---
CSS_OLD = '.detail-backdrop{position:absolute;top:0;right:0;bottom:0;left:0;bottom:auto;height:245px;opacity:.25;'
CSS_NEW = '.detail-backdrop{position:absolute;top:0;right:0;bottom:0;left:0;bottom:auto;height:245px;opacity:.45;'


def patch_index_round6(text, report):
    text = sub1(text, ENSURE_OLD, ENSURE_NEW, "ensureBackdrop com resolucao do hero")
    text = sub1(text, ARTWORK_OLD, ARTWORK_NEW, "backdropArtwork com candidatas")
    text = sub1(text, CSS_OLD, CSS_NEW, "banner com wallpaper mais presente")

    report.append("Detalhes (filmes/series): wallpaper real no banner, resolucao do app/hero")
    for token in ("heroArtwork || []), ...heroBackdropURLs(item)", "opacity:.45",
                  "heroBackdropURLs(result && result.movie_data)"):
        if token not in text:
            raise RuntimeError("[round6] recurso ausente: %s" % token)
    return text, report
