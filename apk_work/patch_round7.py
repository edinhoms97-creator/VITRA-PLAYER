#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rodada 7 — 5 ajustes (index + player):

  (A) TMDB nos heroes: wallpapers/capas oficiais no hero da home e nos heroes
      de detalhes de filmes/series + MINIMO 12 wallpapers/titulos no hero da
      home (fillHeroPool completa a grade consultando o TMDB quando o catalogo
      nao tem arte).
  (B) Heranca de logo por familia/marca normalizada: canais sem logo usam a
      logo de um canal da MESMA marca (Globo RJ <- Globo SP; SporTV 2 <- SporTV)
      e nunca de marcas diferentes (GloboNews != Globo). Logo propria sempre
      mantida.
  (C) EPG: navegacao livre — mover o foco (setas/toque) nao seleciona nem troca
      o canal; somente o Enter (epgselect) roda no player (mobile e TV).
  (D) Tela de login: excluir lista salva (botao EXCLUIR com confirmacao em
      2 passos, para nao perder credenciais por acidente no D-pad).
  (E) Player: remove a selecao retangular (outline) que aparecia junto da
      selecao arredondada (box-shadow) — a selecao segue sempre o formato do
      botao (border-radius) em todo o app.

Ancoras: texto POS-rodada-6 (patch_assets chama este modulo por ultimo).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def sub1(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("[round7] ancora nao unica: %s (count=%d)" % (label, n))
    return text.replace(old, new, 1)


# ---------------------------------------------------------------------------
# (A) modulo TMDB — arte oficial para heroes
# ---------------------------------------------------------------------------
TMDB_MODULE = r'''/* Rodada 7 (A): arte oficial via TMDB — wallpapers (backdrops 16:9) e capas
   (posters) de alta qualidade para o Hero da home e para os heroes de filmes
   e series. Match por titulo normalizado + ano; cache proprio. */
const TMDB_KEY = "eec968f8871bd9acccaf19d2f9659238";
const tmdbCache = new Map();
function tmdbNorm(s) {
  return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "");
}
function tmdbQueryFor(item) {
  const area = document.createElement("textarea");
  area.innerHTML = String((item && item.t) || (item && item.name) || "");
  let t = area.value || area.textContent || "";
  t = t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  t = t.replace(/\(\s*(?:l|leg|legendado|dublado|dub|hd|sd|4k|full|original)\s*\)\s*$/gi, " ")
       .replace(/\[\s*(?:l|leg|legendado|dublado|dub|hd|sd|4k)\s*\]\s*$/gi, " ")
       .replace(/\(\s*(?:19|20)\d{2}\s*\)\s*$/g, " ")
       .replace(/\b(?:19|20)\d{2}\b/g, " ");
  return t.replace(/\s+/g, " ").trim();
}
function tmdbYearOf(item) {
  const m = String((item && item.t) || "").match(/\(((?:19|20)\d{2})\)\s*$/);
  return Number(item && item.y) || Number(m && m[1]) || 0;
}
function tmdbImage(path, size) {
  return typeof path === "string" && path ? safeURL("https://image.tmdb.org/t/p/" + size + path) : "";
}
async function tmdbArtwork(item, kind) {
  const query = tmdbQueryFor(item), year = tmdbYearOf(item), empty = { backdrop: "", poster: "" };
  if (!query) return empty;
  const cacheKey = (kind === "series" ? "tv" : "movie") + "|" + tmdbNorm(query) + "|" + year;
  if (tmdbCache.has(cacheKey)) return tmdbCache.get(cacheKey);
  const task = (async () => {
    const out = { backdrop: "", poster: "" };
    try {
      const endpoint = new URL("https://api.themoviedb.org/3/search/" + (kind === "series" ? "tv" : "movie"));
      endpoint.searchParams.set("api_key", TMDB_KEY);
      endpoint.searchParams.set("language", "pt-BR");
      endpoint.searchParams.set("include_adult", "false");
      endpoint.searchParams.set("query", query);
      if (year) endpoint.searchParams.set(kind === "series" ? "first_air_date_year" : "year", String(year));
      const data = await (await request(endpoint.toString())).json();
      const results = (data && data.results) || [];
      let best = null;
      for (const r of results.slice(0, 6)) {
        const name = kind === "series" ? r.name : r.title;
        const ry = Number(String(r.first_air_date || r.release_date || "").slice(0, 4)) || 0;
        if (tmdbNorm(name) === tmdbNorm(query) && (!year || !ry || Math.abs(ry - year) <= 1)) {
          best = r;
          break;
        }
      }
      if (!best) {
        for (const r of results.slice(0, 6)) {
          const name = kind === "series" ? r.name : r.title;
          if (tmdbNorm(name) === tmdbNorm(query)) {
            best = r;
            break;
          }
        }
      }
      if (best) {
        out.backdrop = tmdbImage(best.backdrop_path, "w1280") || tmdbImage(best.backdrop_path, "original");
        out.poster = tmdbImage(best.poster_path, "w780") || tmdbImage(best.poster_path, "original");
      }
    } catch (e) {
      /* sem rede / sem match — mantem os fallbacks atuais */
    }
    tmdbCache.set(cacheKey, out);
    if (tmdbCache.size >= 320) tmdbCache.delete(tmdbCache.keys().next().value);
    return out;
  })();
  tmdbCache.set(cacheKey, task);
  return task;
}
'''

# ---------------------------------------------------------------------------
# (A) fillHeroPool — minimo 12 wallpapers/titulos no hero da home
# ---------------------------------------------------------------------------
FILL_POOL_MODULE = r'''/* Rodada 7 (A): garante o MINIMO de 12 titulos com wallpaper no Hero da home.
   Quando o catalogo nao tem arte propria, busca a oficial no TMDB ate a grade
   completar (12 wallpapers diferentes / 12 titulos distintos). */
const HERO_MIN_SLIDES = 12;
let heroFillBusy = false;
function fillHeroPool() {
  if (heroFillBusy || app.mode === "demo" || !M.length) return;
  try {
    if (heroMovies().length >= HERO_MIN_SLIDES) return;
  } catch (e) {
    return;
  }
  heroFillBusy = true;
  (async () => {
    try {
      const seen = new Set(), seenImg = new Set();
      let attempts = 0;
      for (const pair of sortedHomeMovies()) {
        let size = 0;
        try {
          size = heroMovies().length;
        } catch (e) {
          size = 0;
        }
        if (size >= HERO_MIN_SLIDES) break;
        if (++attempts > 60) break;
        const item = pair && pair[0];
        if (!item || heroHasWallpaper(item)) continue;
        const key = backdropKey(item, "movie");
        if (heroWallpaperFailed.has(key)) continue;
        const nk = heroTitleKey(item), ik = heroImageKey(item);
        if (nk && seen.has(nk)) continue;
        if (ik.length > 12 && seenImg.has(ik)) continue;
        if (nk) seen.add(nk);
        if (ik.length > 12) seenImg.add(ik);
        const tmdb = await tmdbArtwork(item, "movie");
        if (tmdb && tmdb.backdrop) {
          item.tmdbBackdrop = item.tmdbBackdrop || tmdb.backdrop;
          item.tmdbPoster = item.tmdbPoster || tmdb.poster;
          item.heroArtwork = [tmdb.backdrop].concat(item.heroArtwork || []);
          heroCandidates = null;
          if (state.screen === "home") repaintHero();
        }
      }
    } catch (e) {
      /* sem rede — o Hero fica com os wallpapers que ja tem */
    }
    heroFillBusy = false;
  })();
}
'''

# ---------------------------------------------------------------------------
# (B) heranca de logo por familia/marca
# ---------------------------------------------------------------------------
LOGO_FAMILY_MODULE = r'''/* Rodada 7 (B): heranca de logo por familia/marca normalizada — canais sem
   logo reaproveitam a logo de um canal da MESMA marca (Globo RJ <- Globo SP,
   SporTV 2 <- SporTV, "Sport TV HD" <- SporTV) e NUNCA de marcas diferentes
   (GloboNews nunca pega logo da Globo; BandNews != Band). A logo propria do
   canal e sempre mantida quando valida. */
const CHANNEL_QUALITY = /^(4k|8k|fhd|uhd|hd|sd|hq|mq|lq|full|fullhd|1080|1080p|1080i|720|720p|2160|2160p|480p|576p|h265|h264|hevc|avc|mpeg|mpeg2|mpeg4|hdr|hdr10|dv|sdr|aac|ac3|eac3|dd|atmos|multi|dual|le|leg|dub|legendado|dublado)$/;
const CHANNEL_UF = /^(rj|sp|mg|ba|rs|sc|pr|ce|pe|df|go|am|pa|ma|rn|pb|al|se|to|mt|ms|ro|ac|ap|rr|es)$/;
function channelFamilyKey(name) {
  const area = document.createElement("textarea");
  area.innerHTML = String(name || "");
  let t = area.value || area.textContent || "";
  t = t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  t = t.replace(/\(.*?\)|\[.*?\]|\{.*?\}/g, " ").replace(/\bao\s+vivo\b/g, " ");
  t = t.replace(/\bsport\s*tv\b/g, "sportv").replace(/\brede\s+tv\b/g, "redetv");
  const tokens = t.split(/[^a-z0-9]+/).filter(Boolean), out = [];
  for (const raw of tokens) {
    let tok = raw;
    if (CHANNEL_QUALITY.test(tok)) continue;
    if (CHANNEL_UF.test(tok)) continue;
    if (tok === "tv") continue;
    if (/^[0-9]+$/.test(tok)) continue;
    tok = tok.replace(/[0-9]{1,2}$/, "");
    if (tok.length < 2) continue;
    out.push(tok);
  }
  if (out.length > 1 && out[0] === "rede") out.shift();
  const key = out.join("");
  return key.length >= 2 ? key : "";
}
let channelFamilyLogos = null;
function syncChannelFamilyLogos() {
  if (channelFamilyLogos) return channelFamilyLogos;
  const map = new Map();
  for (const c of CH) {
    const fam = channelFamilyKey((c && c.name) || "");
    if (!fam || map.has(fam)) continue;
    const urls = channelLogoList(c, app.session);
    const own = urls.length ? urls[0] : safeURL(String((c && c.image) || ""));
    if (own) map.set(fam, own);
  }
  channelFamilyLogos = map;
  return map;
}
function familyLogoURL(c) {
  const fam = channelFamilyKey((c && c.name) || "");
  return fam ? syncChannelFamilyLogos().get(fam) || "" : "";
}
'''

# ---------------------------------------------------------------------------
# (D) excluir lista salva
# ---------------------------------------------------------------------------
SAVED_DEL_ACT = r'''ACT.closesaved = () => closeSaved();
/* Rodada 7 (D): excluir lista salva em 2 passos (EXCLUIR -> CONFIRMAR?) para
   nao perder credenciais por acidente no D-pad. */
ACT.saveddel = (t) => {
  const i = Number(t.dataset.v), saved = storage.get("accounts", []);
  if (!(i >= 0) || !saved[i]) return;
  if (savedDelConfirm !== i) {
    savedDelConfirm = i;
    $$(".saved-del").forEach((b) => {
      b.textContent = b === t ? "CONFIRMAR?" : "EXCLUIR";
    });
    loginStatus("Pressione novamente para excluir esta lista.");
    return;
  }
  saved.splice(i, 1);
  storage.set("accounts", saved);
  savedDelConfirm = -1;
  toast("Lista excluída.");
  closeSaved(false);
  ACT.saved();
};
'''


def patch_index_round7(text, report):
    # ---------------- (A) TMDB ----------------
    text = sub1(
        text,
        'function backdropArtwork(item, kind, extra = "") {',
        TMDB_MODULE + '\nfunction backdropArtwork(item, kind, extra = "") {',
        "A1 modulo TMDB",
    )
    report.append("(A) modulo tmdbArtwork()/tmdbCache inserido")

    text = sub1(
        text,
        'const poster = safeURL(item.img || ""), key = backdropKey(item, kind), known = readBackdrop(key) || safeURL(item.backdrop || "") || (item.heroArtwork && item.heroArtwork[0]) || heroBackdropURLs(item)[0] || "";',
        'const poster = safeURL(item.img || item.tmdbPoster || ""), key = backdropKey(item, kind), known = readBackdrop(key) || safeURL(item.backdrop || "") || (item.heroArtwork && item.heroArtwork[0]) || heroBackdropURLs(item)[0] || safeURL(item.tmdbBackdrop || "") || "";',
        "A2 backdropArtwork known/poster",
    )
    report.append("(A) backdropArtwork: capa/wallpaper TMDB na renderizacao inicial")

    text = sub1(
        text,
        'const coverURL = !demo && item ? safeURL(String(item.img || item.cover || "")) : "";',
        'const coverURL = !demo && item ? safeURL(String(item.img || item.cover || item.tmdbPoster || "")) : "";',
        "A3 heroWallpaper coverURL",
    )
    text = sub1(
        text,
        'const known = !demo && key ? readBackdrop(key) || safeURL((item && item.backdrop) || "") || (remote ? remote.url : "") : "";',
        'const known = !demo && key ? readBackdrop(key) || safeURL((item && item.backdrop) || "") || safeURL((item && item.tmdbBackdrop) || "") || (remote ? remote.url : "") : "";',
        "A4 heroWallpaper known",
    )
    report.append("(A) hero da home: capa/wallpaper TMDB (fallback + render imediato)")

    text = sub1(
        text,
        '    try {\n      if (!found && query && kind === "series") {',
        '    try {\n'
        '      /* Rodada 7 (A): TMDB primeiro — wallpapers oficiais 16:9 para os\n'
        '         heroes (detalhes de filmes/series) antes dos fallbacks\n'
        '         TVMaze/iTunes; a capa oficial vira fallback do poster. */\n'
        '      if (!found && query) {\n'
        '        const tmdb = await tmdbArtwork(item, kind);\n'
        '        if (tmdb) {\n'
        '          if (tmdb.poster) item.tmdbPoster = item.tmdbPoster || tmdb.poster;\n'
        '          if (tmdb.backdrop) {\n'
        '            item.tmdbBackdrop = item.tmdbBackdrop || tmdb.backdrop;\n'
        '            if (tmdb.backdrop !== cached && await verifyLandscape(tmdb.backdrop)) found = tmdb.backdrop;\n'
        '          }\n'
        '        }\n'
        '      }\n'
        '      if (!found && query && kind === "series") {',
        "A5 ensureBackdrop TMDB step",
    )
    report.append("(A) ensureBackdrop: TMDB (movie/tv) antes de TVMaze/iTunes")

    text = sub1(
        text,
        "function currentHero(list) {",
        FILL_POOL_MODULE + "\nfunction currentHero(list) {",
        "A6 fillHeroPool",
    )
    text = sub1(
        text,
        "function armHero() {\n  clearTimeout(heroTimer);",
        "function armHero() {\n  fillHeroPool();\n  clearTimeout(heroTimer);",
        "A7 armHero hook",
    )
    text = sub1(
        text,
        'function repaintHero() {\n  if (state.screen !== "home" || !$("#hero", scr())) return;',
        'function repaintHero() {\n  fillHeroPool();\n  if (state.screen !== "home" || !$("#hero", scr())) return;',
        "A8 repaintHero hook",
    )
    report.append("(A) fillHeroPool: minimo HERO_MIN_SLIDES=12 wallpapers/titulos no hero")

    # ---------------- (B) logos por familia ----------------
    text = sub1(
        text,
        "function logoFor(c) {\n  const urls = channelLogoList(c, app.session), fallback = logo(c.logo, c);\n  if (!urls.length) return fallback;",
        LOGO_FAMILY_MODULE
        + "\nfunction logoFor(c) {\n"
        + "  let urls = channelLogoList(c, app.session);\n"
        + "  if (!urls.length) {\n"
        + "    /* Rodada 7 (B): sem logo propria -> herda da MESMA familia/marca. */\n"
        + "    const inherited = familyLogoURL(c);\n"
        + "    if (inherited) urls = [inherited];\n"
        + "  }\n"
        + "  const fallback = logo(c.logo, c);\n"
        + "  if (!urls.length) return fallback;",
        "B1 logoFor familia",
    )
    text = sub1(
        text,
        "function replaceArray(a, b) {\n  a.length = 0;",
        "function replaceArray(a, b) {\n  if (a === CH) channelFamilyLogos = null;\n  a.length = 0;",
        "B2 replaceArray invalida",
    )
    report.append("(B) heranca de logo por familia/marca (channelFamilyKey + familyLogoURL)")

    # ---------------- (C) EPG navegacao livre ----------------
    text = sub1(
        text,
        'let epgFocusTimer;\n'
        'stage.addEventListener("focusin", (e) => {\n'
        "  const t = e.target;\n"
        '  if (t.classList && t.classList.contains("erow") && state.screen === "epg") selectGuide(chById(t.dataset.ch));\n'
        "});",
        'let epgFocusTimer;\n'
        'stage.addEventListener("focusin", (e) => {\n'
        "  const t = e.target;\n"
        "  /* Rodada 7 (C): navegacao livre no guia — mover o foco (setas/toque)\n"
        "     NAO seleciona nem troca o canal; somente o Enter (epgselect) roda no\n"
        "     player. O cursor visual (.cur) acompanha o foco. */\n"
        '  if (t.classList && t.classList.contains("erow") && state.screen === "epg") {\n'
        '    $$("#elist .erow", scr()).forEach((r) => r.classList.toggle("cur", r === t));\n'
        "  }\n"
        "});",
        "C1 focusin livre",
    )
    text = sub1(
        text,
        "  focusEl(t);\n  if (o.focus) {",
        "  focusEl(t);\n"
        '  /* Rodada 7 (C): entrada no guia inicia/retoma o mini do canal atual —\n'
        '     a navegacao em si continua livre (so o Enter troca/roda canais). */\n'
        '  if (name === "epg" && state.ch) {\n'
        "    ensureGuide(state.ch);\n"
        "    scheduleMini();\n"
        "  }\n"
        "  if (o.focus) {",
        "C2 go() hook epg",
    )
    report.append("(C) EPG: foco livre (sem selecionar); Enter roda no player; mini na entrada")

    # ---------------- (D) excluir lista salva ----------------
    text = sub1(
        text,
        "let savedReturnFocus = null;",
        "let savedReturnFocus = null, savedDelConfirm = -1;",
        "D1 savedDelConfirm",
    )
    text = sub1(
        text,
        'function closeSaved(restore = true) {\n  const dialog = $("#saved-lists-dialog");',
        'function closeSaved(restore = true) {\n  savedDelConfirm = -1;\n  const dialog = $("#saved-lists-dialog");',
        "D2 closeSaved reset",
    )
    old_map = (
        """saved.map((a, i) => '<button class="saved-item" data-f data-k="saved-'"""
        """.concat(i, '" data-a="savedpick" data-v="').concat(i, '"><b>')"""
        """.concat(esc(a.user), "</b><small>").concat(esc(a.host), "</small></button>")).join("")"""
    )
    new_map = (
        """saved.map((a, i) => '<div class="saved-row" style="display:flex;align-items:stretch;margin:4px 4px 12px">"""
        """<button class="saved-item" style="flex:1;width:auto;margin:0" data-f data-k="saved-'"""
        """.concat(i, '" data-a="savedpick" data-v="').concat(i, '"><b>')"""
        """.concat(esc(a.user), "</b><small>").concat(esc(a.host), '</small></button>')"""
        """.concat('<button class="saved-del" style="flex:0 0 122px;margin-left:8px;border:1px solid #ffffff55;"""
        """border-radius:16px;background:#ffffff12;color:#fff;cursor:pointer;font-size:14px;"""
        """font-weight:700;letter-spacing:.5px" data-f data-k="saved-del-')"""
        """.concat(i, '" data-a="saveddel" data-v="').concat(i, '">EXCLUIR</button></div>')).join("")"""
    )
    text = sub1(text, old_map, new_map, "D3 saved.map del button")
    text = sub1(
        text,
        "ACT.closesaved = () => closeSaved();",
        SAVED_DEL_ACT,
        "D4 ACT.saveddel",
    )
    report.append("(D) login: EXCLUIR lista salva (2 passos) em LISTAS SALVAS")

    return text, report


def patch_player_round7(text, report):
    # ---------------- (E) selecao segue o formato do botao ----------------
    text = sub1(
        text,
        ".focusable:focus{outline:2px solid #FFFFFF!important;outline-offset:-2px!important;"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.92),0 0 18px rgba(255,255,255,.3)!important}",
        ".focusable:focus{outline:none!important;"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.92),0 0 18px rgba(255,255,255,.3)!important}",
        "E1 focusable outline",
    )
    text = sub1(
        text,
        ".guide-row:focus{background:rgba(255,255,255,.12);outline:2px solid #FFFFFF;outline-offset:-2px;"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.9)}",
        ".guide-row:focus{background:rgba(255,255,255,.12);outline:none;"
        "box-shadow:inset 0 0 0 2px rgba(255,255,255,.9)}",
        "E2 guide-row outline",
    )
    report.append("(E) player: removida a selecao retangular (outline); box-shadow segue o border-radius")
    return text, report
