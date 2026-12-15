#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rodada 8 — 3 ajustes (index):

  (1) TMDB correto + pre-carregamento: `api_key` na query E/ou
      `Authorization: Bearer <token>` conforme o formato da chave; URLs de
      imagem via /configuration (com fallback image.tmdb.org); cache
      persistente (storage "tmdbArt") + pre-carregamento das capas/wallpapers
      durante a montagem das listas/telas (fila prioritaria, probe de imagem),
      para capa e wallpaper ja prontos ao abrir o item.
  (2) Hero da home: MINIMO 12 filmes diferentes com wallpapers funcionais —
      NUNCA repete capa nem wallpaper entre os itens (dedupe por titulo/
      variante, capa OU backdrop repetido = descartado e outro filme distinto
      entra no lugar).
  (3) Nomes sem entidades HTML: deent() decodifica `&amp;`, `&quot;`, `&#039;`
      etc. na fonte (canais, categorias/pastas, EPG, programas, filmes,
      series) e o folder do EPG deixa de escapar 2x — "Filmes &amp; Series"
      volta a aparecer como "Filmes & Series" em todas as telas.

Ancoras: texto POS-rodada-7.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patch_round7 import TMDB_MODULE, FILL_POOL_MODULE  # noqa: E402  (ancoras exatas)

# ---------------------------------------------------------------------------
# (1) bloco de auth/config/cache do TMDB (substitui o cabecalho do modulo R7)
# ---------------------------------------------------------------------------
TMDB_HEAD_OLD = (
    'const TMDB_KEY = "eec968f8871bd9acccaf19d2f9659238";\n'
    "const tmdbCache = new Map();"
)

TMDB_HEAD_NEW = r'''const TMDB_KEY = "eec968f8871bd9acccaf19d2f9659238";
const TMDB_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJlZWM5NjhmODg3MWJkOWFjY2NhZjE5ZDJmOTY1OTIzOCIsIm5iZiI6MTc5Mzk5NjQ5NC4xOCwic3ViIjoiNmFlZTM2Y2U2NDBlMzkzNTRmMTJmZjIyIiwic2NvcGVzIjpbImFwaV9yZWFkIl0sInZlcnNpb24iOjF9.T2ij4oMyMs8ZhV1hIR7Q1q6bEJIIcU14QjJyMOeUvI0";
const tmdbCache = new Map();
/* Rodada 8 (1): autenticacao conforme o formato da chave — api_key na query
   (v3) e/ou Authorization: Bearer (v4). Chave JWT vai direto no header. */
function tmdbRequest(url) {
  const jwt = TMDB_KEY.split(".").length === 3;
  const withKey = !jwt && TMDB_KEY ? url + (url.indexOf("?") >= 0 ? "&" : "?") + "api_key=" + encodeURIComponent(TMDB_KEY) : "";
  return (async () => {
    if (withKey) {
      try {
        return await (await request(withKey)).json();
      } catch (e) {
        if (!TMDB_TOKEN || (e && e.name === "AbortError")) throw e;
      }
    }
    const r = await fetch(url, { headers: { Authorization: "Bearer " + (jwt ? TMDB_KEY : TMDB_TOKEN) }, cache: "no-store" });
    if (!r.ok) throw Error("TMDB HTTP " + r.status);
    return await r.json();
  })();
}
/* Rodada 8 (1): URLs de imagem pelo /configuration do TMDB (com fallback no
   padrao https://image.tmdb.org/t/p/<size><file_path>). */
let tmdbImageConfig = null, tmdbImageConfigAt = 0, tmdbImageConfigPending = null;
function tmdbConfig() {
  if (tmdbImageConfig && Date.now() - tmdbImageConfigAt < 7 * 864e5) return Promise.resolve(tmdbImageConfig);
  if (tmdbImageConfigPending) return tmdbImageConfigPending;
  tmdbImageConfigPending = (async () => {
    try {
      const saved = storage.get("tmdbConfig", null);
      if (saved && saved.base && saved.time > Date.now() - 7 * 864e5) {
        tmdbImageConfig = saved;
      } else {
        const data = await tmdbRequest("https://api.themoviedb.org/3/configuration");
        const img = (data && data.images) || {};
        tmdbImageConfig = {
          base: safeURL(String(img.secure_base_url || img.base_url || "")) || "https://image.tmdb.org/t/p/",
          poster: Array.isArray(img.poster_sizes) && img.poster_sizes.length ? img.poster_sizes : ["w780", "w500", "original"],
          backdrop: Array.isArray(img.backdrop_sizes) && img.backdrop_sizes.length ? img.backdrop_sizes : ["w1280", "original"],
          time: Date.now()
        };
        storage.set("tmdbConfig", tmdbImageConfig);
      }
    } catch (e) {
      if (!tmdbImageConfig) tmdbImageConfig = { base: "https://image.tmdb.org/t/p/", poster: ["w780", "w500", "original"], backdrop: ["w1280", "original"], time: Date.now() };
    }
    tmdbImageConfigAt = Date.now();
    tmdbImageConfigPending = null;
    return tmdbImageConfig;
  })();
  return tmdbImageConfigPending;
}
/* Rodada 8 (1): cache persistente de arte TMDB (30d com arte, 3d sem). */
function tmdbArtLoad(key) {
  try {
    const all = storage.get("tmdbArt", null);
    const entry = all && all[key];
    if (entry && entry.art) {
      const ttl = (entry.art.backdrop || entry.art.poster) ? 30 * 864e5 : 3 * 864e5;
      if (entry.time > Date.now() - ttl) return entry.art;
    }
  } catch (e) {}
  return null;
}
function tmdbArtSave(key, art) {
  try {
    const all = storage.get("tmdbArt", {}) || {};
    all[key] = { art, time: Date.now() };
    const keys = Object.keys(all);
    if (keys.length > 400) {
      keys.sort((a, b) => ((all[a] && all[a].time) || 0) - ((all[b] && all[b].time) || 0));
      for (const k of keys.slice(0, keys.length - 400)) delete all[k];
    }
    storage.set("tmdbArt", all);
  } catch (e) {}
}
'''

TMDB_IMAGE_OLD = r'''function tmdbImage(path, size) {
  return typeof path === "string" && path ? safeURL("https://image.tmdb.org/t/p/" + size + path) : "";
}'''

TMDB_IMAGE_NEW = r'''function tmdbPickSize(sizes, preferred) {
  for (const p of preferred) if (sizes.indexOf(p) >= 0) return p;
  return sizes.indexOf("original") >= 0 ? "original" : (sizes[sizes.length - 1] || "original");
}
function tmdbImage(path, kind) {
  if (typeof path !== "string" || !path) return "";
  const cfg = tmdbImageConfig;
  const base = cfg && cfg.base ? cfg.base : "https://image.tmdb.org/t/p/";
  const preferred = kind === "poster" ? ["w780", "w500"] : ["w1280"];
  const sizes = kind === "poster" ? (cfg && cfg.poster) : (cfg && cfg.backdrop);
  return safeURL(base + (sizes ? tmdbPickSize(sizes, preferred) : preferred[0]) + path);
}'''

# ---------------------------------------------------------------------------
# (2) fillHeroPool v2 + dedupe por capa E wallpaper
# ---------------------------------------------------------------------------
FILL_POOL_V2 = r'''/* Rodada 8 (2): MINIMO 12 filmes diferentes no Hero da home — wallpapers
   funcionais (candidatas verificadas) e NUNCA repetindo capa nem wallpaper
   entre os itens; titulo duplicado/variante tambem e descartado. Se um filme
   cair (sem wallpaper), outro distinto entra no lugar. */
const HERO_MIN_SLIDES = 12;
let heroFillBusy = false;
function heroImageList(item) {
  const out = [];
  const img = String((item && item.img) || ""), bk = String((item && item.backdrop) || "");
  if (img.length > 12) out.push(img.split("?")[0].toLowerCase());
  if (bk.length > 12 && bk.split("?")[0].toLowerCase() !== out[0]) out.push(bk.split("?")[0].toLowerCase());
  return out;
}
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
        if (++attempts > 90) break;
        const item = pair && pair[0];
        if (!item || heroHasWallpaper(item)) continue;
        const key = backdropKey(item, "movie");
        if (heroWallpaperFailed.has(key)) continue;
        const nk = heroTitleKey(item), imgs = heroImageList(item);
        if (nk && seen.has(nk)) continue;
        if (imgs.some((u) => seenImg.has(u))) continue;
        if (nk) seen.add(nk);
        imgs.forEach((u) => seenImg.add(u));
        const tmdb = await tmdbArtwork(item, "movie");
        if (tmdb && tmdb.backdrop) {
          item.tmdbBackdrop = item.tmdbBackdrop || tmdb.backdrop;
          item.tmdbPoster = item.tmdbPoster || tmdb.poster;
          item.heroArtwork = [tmdb.backdrop].concat(item.heroArtwork || []);
          writeBackdrop(backdropKey(item, "movie"), tmdb.backdrop);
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
# (3) deent — entidades HTML decodificadas na fonte
# ---------------------------------------------------------------------------
DEENT_MODULE = r'''/* Rodada 8 (3): normaliza entidades HTML em nomes ("Filmes &amp; Series" ->
   "Filmes & Series") para exibicao correta em EPG, pastas, categorias e
   demais telas. Seguro: decodifica para texto e esc() protege na insercao. */
const deentArea = document.createElement("textarea");
function deent(v) {
  let s = String(v == null ? "" : v);
  for (let pass = 0; pass < 2 && /&(?:#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);/.test(s); pass++) {
    deentArea.innerHTML = s;
    const next = deentArea.value;
    if (next === s) break;
    s = next;
  }
  return s;
}
'''

# ---------------------------------------------------------------------------
# (1b) fila de pre-carregamento de arte
# ---------------------------------------------------------------------------
PRELOAD_MODULE = r'''/* Rodada 8 (1): pre-carregamento de capas/wallpapers durante a montagem das
   listas e telas — a arte fica pronta (cache de imagem do navegador +
   writeBackdrop) ANTES de o usuario abrir o filme/serie. Fila prioritaria:
   Hero > telas visiveis > catalogo; consultas TMDB com orcamento por sessao. */
const tmdbPreloadQueue = [];
const tmdbPreloadQueued = new Set();
const tmdbLookupFailed = new Set();
let tmdbPreloadActive = 0, tmdbLookupsDone = 0;
const TMDB_LOOKUP_BUDGET = 240;
function queueTMDBArt(item, kind, front) {
  if (!item || app.mode === "demo") return;
  const key = backdropKey(item, kind);
  if (tmdbPreloadQueued.has(key)) return;
  tmdbPreloadQueued.add(key);
  const entry = { item, kind, key };
  if (front) tmdbPreloadQueue.unshift(entry);
  else tmdbPreloadQueue.push(entry);
}
function preloadImageURL(url) {
  if (!url) return;
  const probe = new Image();
  probe.referrerPolicy = "no-referrer";
  probe.src = url;
}
function pumpTMDBPreload() {
  while (tmdbPreloadActive < 4 && tmdbPreloadQueue.length) {
    const task = tmdbPreloadQueue.shift();
    tmdbPreloadActive++;
    (async () => {
      try {
        const item = task.item, kind = task.kind;
        preloadImageURL(safeURL(String(item.img || item.cover || "")));
        const cands = heroBackdropURLs(item);
        if (cands.length) preloadImageURL(cands[0]);
        const cached = readBackdrop(task.key);
        if (cached) preloadImageURL(cached);
        const needs = !cached && !item.tmdbBackdrop && !item.backdrop && !cands.length;
        if (needs && tmdbLookupsDone < TMDB_LOOKUP_BUDGET && !tmdbLookupFailed.has(task.key)) {
          tmdbLookupsDone++;
          const art = await tmdbArtwork(item, kind);
          if (art && (art.backdrop || art.poster)) {
            if (art.poster) {
              item.tmdbPoster = item.tmdbPoster || art.poster;
              preloadImageURL(item.tmdbPoster);
            }
            if (art.backdrop) {
              item.tmdbBackdrop = item.tmdbBackdrop || art.backdrop;
              preloadImageURL(item.tmdbBackdrop);
              writeBackdrop(task.key, item.tmdbBackdrop);
            }
          } else {
            tmdbLookupFailed.add(task.key);
          }
        } else if (item.tmdbBackdrop) {
          preloadImageURL(item.tmdbBackdrop);
        } else if (item.tmdbPoster) {
          preloadImageURL(item.tmdbPoster);
        }
      } catch (e) {
        /* sem rede — segue sem arte extra */
      }
      tmdbPreloadActive--;
      if (tmdbPreloadQueue.length) pumpTMDBPreload();
    })();
  }
}
function preloadTMDBArt() {
  if (app.mode === "demo") return;
  try {
    heroMovies().forEach((pair) => queueTMDBArt(pair[0], "movie", true));
  } catch (e) {}
  try {
    sortedHomeMovies().slice(0, 80).forEach((pair) => queueTMDBArt(pair[0], "movie", false));
  } catch (e) {}
  M.slice(0, 120).forEach((m) => queueTMDBArt(m, "movie", false));
  S.slice(0, 80).forEach((s) => queueTMDBArt(s, "series", false));
  pumpTMDBPreload();
}
function queueVisibleTMDBArt(n) {
  if (app.mode === "demo") return;
  try {
    if (n === "home") preloadTMDBArt();
    else if (n === "movies") {
      M.slice(0, Math.min(pages.movies || 50, 60)).forEach((m) => queueTMDBArt(m, "movie", true));
      pumpTMDBPreload();
    } else if (n === "series") {
      S.slice(0, Math.min(pages.series || 50, 60)).forEach((s) => queueTMDBArt(s, "series", true));
      pumpTMDBPreload();
    } else if (n === "mdetail") {
      queueTMDBArt(state.mv, "movie", true);
      pumpTMDBPreload();
    } else if (n === "sdetail") {
      queueTMDBArt(state.sr, "series", true);
      pumpTMDBPreload();
    }
  } catch (e) {}
}
'''


def sub1(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("[round8] ancora nao unica: %s (count=%d)" % (label, n))
    return text.replace(old, new, 1)


def patch_index_round8(text, report):
    # ---------------- (1) TMDB: auth + /configuration + cache persistente ----------------
    text = sub1(text, TMDB_HEAD_OLD, TMDB_HEAD_NEW, "TMDB auth/config head")
    text = sub1(text, TMDB_IMAGE_OLD, TMDB_IMAGE_NEW, "tmdbImage config-based")
    text = sub1(
        text,
        '        out.backdrop = tmdbImage(best.backdrop_path, "w1280") || tmdbImage(best.backdrop_path, "original");\n'
        '        out.poster = tmdbImage(best.poster_path, "w780") || tmdbImage(best.poster_path, "original");',
        '        out.backdrop = tmdbImage(best.backdrop_path, "backdrop");\n'
        '        out.poster = tmdbImage(best.poster_path, "poster");',
        "tmdbImage call sites (kind)",
    )
    text = sub1(
        text,
        '      endpoint.searchParams.set("api_key", TMDB_KEY);\n',
        "",
        "tmdbArtwork sem api_key direto",
    )
    text = sub1(
        text,
        '      if (year) endpoint.searchParams.set(kind === "series" ? "first_air_date_year" : "year", String(year));\n'
        "      const data = await (await request(endpoint.toString())).json();",
        '      if (year) endpoint.searchParams.set(kind === "series" ? "first_air_date_year" : "year", String(year));\n'
        "      const data = await tmdbRequest(endpoint.toString());",
        "tmdbArtwork via tmdbRequest",
    )
    text = sub1(
        text,
        "  if (tmdbCache.has(cacheKey)) return tmdbCache.get(cacheKey);",
        "  const savedArt = tmdbArtLoad(cacheKey);\n"
        "  if (savedArt) return savedArt;\n"
        "  if (tmdbCache.has(cacheKey)) return tmdbCache.get(cacheKey);",
        "tmdbArtwork cache persistente (le)",
    )
    text = sub1(
        text,
        "    tmdbCache.set(cacheKey, out);\n    if (tmdbCache.size >= 320)",
        "    tmdbCache.set(cacheKey, out);\n    tmdbArtSave(cacheKey, out);\n    if (tmdbCache.size >= 320)",
        "tmdbArtwork cache persistente (grava)",
    )
    text = sub1(
        text,
        "  if (!query) return empty;",
        "  if (!query) return empty;\n  await tmdbConfig();",
        "tmdbArtwork espera /configuration",
    )
    report.append("(1) TMDB: api_key/Bearer conforme o formato, /configuration, cache persistente")

    # ---------------- (2) Hero: 12 filmes, sem imagem repetida ----------------
    text = sub1(text, FILL_POOL_MODULE, FILL_POOL_V2, "fillHeroPool v2")
    text = sub1(
        text,
        "    const nk = heroTitleKey(item), ik = heroImageKey(item);\n"
        "    if (nk && names.has(nk)) continue;\n"
        "    if (ik.length > 12 && images.has(ik)) continue;\n"
        "    if (nk) names.add(nk);\n"
        "    if (ik.length > 12) images.add(ik);",
        "    const nk = heroTitleKey(item), imgs = heroImageList(item);\n"
        "    if (nk && names.has(nk)) continue;\n"
        "    /* Rodada 8 (2): capa OU wallpaper repetido = filme descartado do Hero. */\n"
        "    if (imgs.some((u) => images.has(u))) continue;\n"
        "    if (nk) names.add(nk);\n"
        "    imgs.forEach((u) => images.add(u));",
        "dedupeHeroMovies capa+wallpaper",
    )
    report.append("(2) Hero: min 12 filmes, wallpapers funcionais, sem capa/wallpaper repetido")

    # ---------------- (3) deent: nomes sem entidades HTML ----------------
    text = sub1(
        text,
        'const esc = (v) => String(v == null ? "" : v).replace(/[&<>"\']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", \'"\': "&quot;", "\'": "&#39;" })[c]);',
        'const esc = (v) => String(v == null ? "" : v).replace(/[&<>"\']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", \'"\': "&quot;", "\'": "&#39;" })[c]);\n'
        + DEENT_MODULE,
        "deent module",
    )
    text = sub1(
        text,
        '  return esc((c == null ? void 0 : c.category_name) || "Outros");',
        '  return esc(deent((c == null ? void 0 : c.category_name) || "Outros"));',
        "deent categorias",
    )
    text = sub1(
        text,
        'name: esc(x.name), logo: "gen",',
        'name: esc(deent(x.name)), logo: "gen",',
        "deent canais xtream",
    )
    text = sub1(
        text,
        'mv(esc(x.name || x.title || "Filme"), esc(x.year || "\u2014")',
        'mv(esc(deent(x.name || x.title || "Filme")), esc(deent(x.year || "\u2014"))',
        "deent filmes",
    )
    text = sub1(
        text,
        'sr(esc(x.name || x.title || "S\u00e9rie"), "S\u00e9rie"',
        'sr(esc(deent(x.name || x.title || "S\u00e9rie")), "S\u00e9rie"',
        "deent series",
    )
    text = sub1(
        text,
        "name: esc(info.name), cat: esc(info.cat),",
        "name: esc(deent(info.name)), cat: esc(deent(info.cat)),",
        "deent M3U",
    )
    text = sub1(
        text,
        '      const dec = (s) => {\n'
        "        try {\n"
        '          return esc(decodeURIComponent(Array.from(atob(s), (x) => "%" + x.charCodeAt(0).toString(16).padStart(2, "0")).join("")));\n'
        "        } catch (e) {\n"
        '          return esc(s || "");\n'
        "        }\n"
        "      };",
        '      const dec = (s) => {\n'
        "        try {\n"
        '          return esc(deent(decodeURIComponent(Array.from(atob(s), (x) => "%" + x.charCodeAt(0).toString(16).padStart(2, "0")).join(""))));\n'
        "        } catch (e) {\n"
        '          return esc(deent(s || ""));\n'
        "        }\n"
        "      };",
        "deent dec ACT.ch",
    )
    text = sub1(
        text,
        '            return esc(decodeURIComponent(Array.from(bytes, (x) => "%" + x.charCodeAt(0).toString(16).padStart(2, "0")).join("")));\n'
        "          } catch (e) {\n"
        "            return esc(bytes);",
        '            return esc(deent(decodeURIComponent(Array.from(bytes, (x) => "%" + x.charCodeAt(0).toString(16).padStart(2, "0")).join(""))));\n'
        "          } catch (e) {\n"
        "            return esc(deent(bytes));",
        "deent dec ensureGuide",
    )
    text = sub1(
        text,
        '        } catch (e) {\n          return esc(s || "");\n        }\n      };\n      c.epgId = c.epgId || c.id;',
        '        } catch (e) {\n          return esc(deent(s || ""));\n        }\n      };\n      c.epgId = c.epgId || c.id;',
        "deent dec ensureGuide fallback",
    )
    text = sub1(
        text,
        "aria-label=\"Pasta '.concat(esc(sel.cat), '. Use as setas para trocar\">\u2039 &nbsp; ').concat(esc(sel.cat), ' &nbsp; \u203a</button>",
        "aria-label=\"Pasta '.concat(sel.cat, '. Use as setas para trocar\">\u2039 &nbsp; ').concat(sel.cat, ' &nbsp; \u203a</button>",
        "epg-folder sem duplo escape",
    )
    report.append("(3) deent: nomes de EPG/pastas/categorias/telas sem entidades HTML")

    # ---------------- (1b) pre-carregamento ----------------
    text = sub1(
        text,
        "function updatePrograms() {",
        PRELOAD_MODULE + "\nfunction updatePrograms() {",
        "preload module",
    )
    text = sub1(
        text,
        '  savePlaylistCache("xtream");',
        '  savePlaylistCache("xtream");\n  preloadTMDBArt();',
        "preload apos xtream",
    )
    text = sub1(
        text,
        '  savePlaylistCache("m3u");',
        '  savePlaylistCache("m3u");\n  preloadTMDBArt();',
        "preload apos m3u",
    )
    text = sub1(
        text,
        'function render(n) {\n  $("#s-" + n).innerHTML = SCREENS[n]();\n  ensureFocusKeys($("#s-" + n), n);\n  ensureFocusKeys($("#topbar"), "topbar");\n}',
        'function render(n) {\n  $("#s-" + n).innerHTML = SCREENS[n]();\n  ensureFocusKeys($("#s-" + n), n);\n  ensureFocusKeys($("#topbar"), "topbar");\n  queueVisibleTMDBArt(n);\n}',
        "preload no render",
    )
    report.append("(1) pre-carregamento: fila prioritaria + probe de imagem nas listas/telas")
    return text, report
