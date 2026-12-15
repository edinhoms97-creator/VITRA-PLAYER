#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rodada 3 — 11 criterios de produto no index.html e no player.

Aplicado DEPOIS de patch_assets.py (rodada 1) e patch_round2.py (rodada 2).
Todas as substituicoes exigem ocorrencia unica (sub1), para falhar alto se o
HTML/JS de origem mudar.
"""
import re

from patch_round2 import PLAYER_BOOT_SCRIPT


def sub1(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("[round3] %s: esperava 1 ocorrencia, achou %d" % (label, n))
    return text.replace(old, new, 1)


# ---------------------------------------------------------------------------
# CSS do index (itens 2, 6, 7, 8, 10, 11)
# ---------------------------------------------------------------------------
INDEX_R3_CSS = r"""
/* ==================== Rodada 3 ==================== */
/* (2) Foco D-pad: o anel acompanha fielmente o contorno/bordas do elemento.
   Sem transform/scale (que desalinha a moldura) e com anel interno, que nao
   e cortado por containers com overflow:hidden. */
[data-f]:focus,
.btn.w[data-f]:focus,
.scard[data-f]:focus,
.wcard[data-f]:focus,
.rel[data-f]:focus,
.ep[data-f]:focus,
.di[data-f]:focus,
.erow:focus,
.srow:focus,
.sbox input[data-f]:focus,
.login-input input[data-f]:focus,
.login-input .eye[data-f]:focus,
.six-grid [data-f]:focus,
.detail-hscroll [data-f]:focus,
.shared-dock .di[data-f]:focus {
  transform:none!important;
  outline:2px solid #FFFFFF!important;
  outline-offset:-2px!important;
  box-shadow:inset 0 0 0 2px rgba(255,255,255,.92),0 0 20px rgba(255,255,255,.32)!important;
  z-index:6;
}
[data-f]:focus{scroll-margin:10px}
.scr{scroll-padding:10px}

/* (7) Detalhes de filmes/series: separacao clara entre capa e informacoes */
.detail-layout{gap:48px;padding:10px 18px 14px 8px;align-items:flex-start}
.detail-poster{flex:none;width:180px;height:240px;border-radius:14px;border:1px solid rgba(255,255,255,.22);box-shadow:0 18px 42px rgba(0,0,0,.65);margin-right:10px;background:#0d0d0f}
.detail-copy{flex:1;min-width:0;padding-left:32px;border-left:1px solid rgba(255,255,255,.18)}
.detail-copy h1{margin-bottom:8px}
.detail-copy p{line-height:1.55;margin:14px 0}

/* (10) Listas Salvas: bordas da selecao nunca cortadas (mobile e TV) */
.saved-overlay{padding:24px;box-sizing:border-box}
.saved-box{width:680px;max-width:100%;height:500px;max-height:100%;box-sizing:border-box;overflow:visible;padding:30px 36px}
.saved-items{left:30px;right:30px;top:108px;bottom:84px;padding:10px 12px 14px;box-sizing:border-box;overflow-x:hidden;overflow-y:auto}
.saved-item{width:100%;margin:0 0 12px;box-sizing:border-box}
html.tv-layout .saved-overlay{padding:5%}
html.tv-layout .saved-box{max-width:92%;max-height:92%}
@media(max-width:820px){
  .saved-overlay{padding:16px}
  .saved-box{width:100%;height:100%;padding:20px 18px;border-radius:22px}
  .saved-box h2{font-size:22px}
  .saved-box p{font-size:14px}
  .saved-items{left:18px;right:18px;top:92px;bottom:72px;padding:8px 10px}
  .saved-item{padding:12px 14px;margin-bottom:10px}
  .saved-close{bottom:16px;right:18px}
}

/* (11) Home: selecao dos Canais Recentes nao pode ser cortada */
#s-home .recent-scroll{overflow-x:hidden;overflow-y:auto;padding:8px 12px 12px 8px;margin:0;box-sizing:border-box;scroll-padding:10px}
#s-home .recent-scroll .rc{width:calc(100% - 8px);margin:0 4px 11px;box-sizing:border-box}
#s-home .recent-scroll .rc:focus{transform:none}

/* (8) QR Code: clicavel somente no celular (TV/Box: imagem estatica) */
.qr-link{display:block;width:100%;height:100%;border-radius:12px;cursor:pointer}
.qr-static{display:block;width:100%;height:100%}
.qr-link:focus{outline:2px solid #FFFFFF;outline-offset:-2px;box-shadow:inset 0 0 0 2px #FFFFFF}

/* (6) Troca de canal: apenas o circulo de loading, sem caixa/tela preta */
#vitra-switch{position:fixed;top:0;right:0;bottom:0;left:0;width:100%;height:100%;z-index:99998;background:transparent;display:flex;align-items:center;justify-content:center;pointer-events:none}
#vitra-switch[hidden]{display:none!important}
#vitra-switch .vitra-boot-spin{filter:drop-shadow(0 2px 10px rgba(0,0,0,.95))}
"""

# ---------------------------------------------------------------------------
# (1) Hero: sem itens/wallpapers de demonstracao em conta paga; sem repetidos
# ---------------------------------------------------------------------------
DEMO_OBJECTS_OLD = (
    "const demoCH = CH.slice(), demoM = M.slice(), demoS = S.slice(), "
    "demoCats = CATS.slice(), demoMP = MPILLS.slice(), demoSP = SPILLS.slice();"
)
DEMO_OBJECTS_NEW = DEMO_OBJECTS_OLD + (
    "\n/* Objetos originais do catalogo de demonstracao. Em conta real/paga o Hero "
    "nunca deve exibi-los. */\nconst DEMO_MOVIE_OBJECTS = new Set(demoM);"
)

HERO_LOCAL_OLD = (
    "  const local = '<img class=\"hero-local\" data-hero-local=\"' + localIndex + "
    "'\" src=\"' + heroLocalURL(localIndex) + '\" alt=\"\">';"
)
HERO_LOCAL_NEW = (
    "  /* Conta paga: nenhum wallpaper/arquivo do modo demonstracao. */\n"
    "  const local = demo ? '<img class=\"hero-local\" data-hero-local=\"' + localIndex + "
    "'\" src=\"' + heroLocalURL(localIndex) + '\" alt=\"\">' : \"\";"
)

RECOVER_LOCAL_OLD = "    if (local) {\n      const recoverLocal = () => {"
RECOVER_LOCAL_NEW = "    if (local && app.mode === \"demo\") {\n      const recoverLocal = () => {"

HERO_MOVIES_OLD = """function heroMovies() {
  if (app.mode === "demo") return M.slice(0, 4).map((item, i) => [item, i]);
  if (!heroCandidates || heroCandidates.length && heroCandidates[0][0] !== M[heroCandidates[0][1]] || !heroCandidates.length && M.length) {
    heroCandidates = sortedHomeMovies().slice(0, 20);
  }
  return heroCandidates;
}"""

HERO_MOVIES_NEW = r"""/* Nome normalizado: minusculas, sem acentos, sem ano e sem sufixos de
   variante como "(L)", "[LEG]", " - Legendado", "(Dublado)", "(HD)". */
function heroTitleKey(item) {
  const area = document.createElement("textarea");
  area.innerHTML = String((item && item.t) || "");
  let t = area.value || area.textContent || "";
  t = t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  t = t.replace(/\(\s*(?:l|leg|legendado|dublado|dub|hd|sd|4k|full|original)\s*\)\s*$/gi, " ")
       .replace(/\[\s*(?:l|leg|legendado|dublado|dub|hd|sd|4k)\s*\]\s*$/gi, " ")
       .replace(/[\s._\-–—]+\(?\s*(?:l|leg|legendado|dub|dublado)\s*\)?\s*$/gi, " ")
       .replace(/\(\s*(?:19|20)\d{2}\s*\)\s*$/g, " ")
       .replace(/\b(?:19|20)\d{2}\b/g, " ");
  return t.replace(/[^a-z0-9]+/g, "");
}
function heroImageKey(item) {
  const raw = String((item && (item.img || item.backdrop)) || "");
  return raw ? raw.split("?")[0].toLowerCase() : "";
}
/* Pula repetidos, variantes "(L)" e titulos com a mesma capa/imagem,
   preenchendo o Hero com outros filmes distintos. */
function dedupeHeroMovies(list) {
  const names = new Set(), images = new Set(), out = [];
  for (const pair of list.slice(0, 240)) {
    const item = pair[0];
    if (!item) continue;
    if (app.mode !== "demo" && DEMO_MOVIE_OBJECTS.has(item)) continue;
    const nk = heroTitleKey(item), ik = heroImageKey(item);
    if (nk && names.has(nk)) continue;
    if (ik.length > 12 && images.has(ik)) continue;
    if (nk) names.add(nk);
    if (ik.length > 12) images.add(ik);
    out.push(pair);
    if (out.length >= 20) break;
  }
  return out;
}
function heroMovies() {
  if (app.mode === "demo") return M.slice(0, 4).map((item, i) => [item, i]);
  if (!heroCandidates || heroCandidates.length && heroCandidates[0][0] !== M[heroCandidates[0][1]] || !heroCandidates.length && M.length) {
    heroCandidates = dedupeHeroMovies(sortedHomeMovies());
  }
  return heroCandidates;
}"""

# ---------------------------------------------------------------------------
# (3) EPG: autoplay no mini player a cada selecao de canal
# ---------------------------------------------------------------------------
SELECT_GUIDE_OLD = """  ensureGuide(c);
}"""
SELECT_GUIDE_NEW = """  ensureGuide(c);
  /* Rodada 3: selecionar um canal sempre inicia/retoma o mini player. */
  scheduleMini();
}"""

# ---------------------------------------------------------------------------
# (7) Pasta "Watch List" antes de "Todos" em Filmes e Series
# ---------------------------------------------------------------------------
MPILLS_OLD = """function mPills() {
  return MPILLS.map((c) => '<div class="pl '.concat(c === state.mCat ? "on" : "", '" data-f data-k="mp-').concat(esc(c), '" data-a="mcat" data-v="').concat(esc(c), '" style="font-size:18px;text-transform:uppercase">').concat(c, "</div>")).join("");
}"""
MPILLS_NEW = r"""function isWatchListCat(v) { return String(v || "").toUpperCase() === "WATCH LIST"; }
function watchListTitles(ty) {
  return new Set(state.wl.filter((w) => w.ty === ty).map((w) => w.t));
}
function mPills() {
  const wl = '<div class="pl ol '.concat(isWatchListCat(state.mCat) ? "on" : "", '" data-f data-k="mp-WatchList" data-a="mcat" data-v="WATCH LIST" style="font-size:18px">').concat(ic("bookmark", 16), " Watch List</div>");
  return wl + MPILLS.map((c) => '<div class="pl '.concat(c === state.mCat ? "on" : "", '" data-f data-k="mp-').concat(esc(c), '" data-a="mcat" data-v="').concat(esc(c), '" style="font-size:18px;text-transform:uppercase">').concat(c, "</div>")).join("");
}"""

SPILLS_OLD = """function sPills() {
  return SPILLS.map((c) => '<div class="pl '.concat(c === state.sCat ? "on" : "", '" data-f data-k="sp-').concat(esc(c), '" data-a="scat" data-v="').concat(esc(c), '" style="height:46px;font-size:20px;padding:0 28px">').concat(c, "</div>")).join("");
}"""
SPILLS_NEW = r"""function sPills() {
  const wl = '<div class="pl ol '.concat(isWatchListCat(state.sCat) ? "on" : "", '" data-f data-k="sp-WatchList" data-a="scat" data-v="Watch List" style="height:46px;font-size:20px;padding:0 28px">').concat(ic("bookmark", 16), " Watch List</div>");
  return wl + SPILLS.map((c) => '<div class="pl '.concat(c === state.sCat ? "on" : "", '" data-f data-k="sp-').concat(esc(c), '" data-a="scat" data-v="').concat(esc(c), '" style="height:46px;font-size:20px;padding:0 28px">').concat(c, "</div>")).join("");
}"""

MLIST_OLD = """function mList() {
  const q = state.mQ.toLowerCase(), c = MPILLS.includes(state.mCat) ? state.mCat : "TODOS";
  return M.map((m, i) => [m, i]).filter(([m]) => (c === "TODOS" || (m.g.toUpperCase() === c || (app.mode === "demo" && c === "LANÇAMENTOS" && m.new))) && (!q || m.t.toLowerCase().includes(q)));
}"""
MLIST_NEW = r"""function mList() {
  const q = state.mQ.toLowerCase(), c = MPILLS.includes(state.mCat) ? state.mCat : "TODOS";
  if (isWatchListCat(state.mCat)) {
    const titles = watchListTitles("FILME");
    return M.map((m, i) => [m, i]).filter(([m]) => titles.has(m.t) && (!q || m.t.toLowerCase().includes(q)));
  }
  return M.map((m, i) => [m, i]).filter(([m]) => (c === "TODOS" || (m.g.toUpperCase() === c || (app.mode === "demo" && c === "LANÇAMENTOS" && m.new))) && (!q || m.t.toLowerCase().includes(q)));
}"""

SLIST_OLD = """function sList() {
  const q = state.sQ.toLowerCase(), c = SPILLS.includes(state.sCat) ? state.sCat : "Todas";
  return S.map((s, i) => [s, i]).filter(([s]) => (c === "Todas" || (s.cat.includes(c) || (app.mode === "demo" && c === "Em Alta" && s.hot))) && (!q || s.t.toLowerCase().includes(q)));
}"""
SLIST_NEW = r"""function sList() {
  const q = state.sQ.toLowerCase(), c = SPILLS.includes(state.sCat) ? state.sCat : "Todas";
  if (isWatchListCat(state.sCat)) {
    const titles = watchListTitles("SÉRIE");
    return S.map((s, i) => [s, i]).filter(([s]) => titles.has(s.t) && (!q || s.t.toLowerCase().includes(q)));
  }
  return S.map((s, i) => [s, i]).filter(([s]) => (c === "Todas" || (s.cat.includes(c) || (app.mode === "demo" && c === "Em Alta" && s.hot))) && (!q || s.t.toLowerCase().includes(q)));
}"""

# ---------------------------------------------------------------------------
# (8) QR Code clicavel apenas no celular
# ---------------------------------------------------------------------------
QR_HELPERS = r"""/* Link real decodificado do QR Code fornecido no login. */
const QR_LINK = "https://wa.link/dlcvup";
function vitraQrClickable() {
  if (tvLayoutEnabled() || tvDevice()) return false;
  const ua = navigator.userAgent || "";
  if (/Mobile|iPhone|iPad|iPod|Android.*Mobile/i.test(ua)) return true;
  try { if (window.matchMedia && window.matchMedia("(pointer: coarse)").matches) return true; } catch (e) {}
  return !window.VitraAndroid;
}
function vitraOpenExternal(url) {
  try {
    if (window.VitraAndroid && typeof window.VitraAndroid.openExternal === "function") {
      window.VitraAndroid.openExternal(url);
      return;
    }
    const a = document.createElement("a");
    a.href = url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    a.remove();
  } catch (e) {
    window.open(url, "_blank", "noopener,noreferrer");
  }
}
function qrCodeHTML() {
  const img = '<img src="' + QR_IMAGE + '" alt="QR Code fornecido">';
  return vitraQrClickable()
    ? '<div class="qr-link" data-f data-k="qr" data-a="qrlink" role="link" tabindex="-1" aria-label="Abrir link do QR Code">' + img + "</div>"
    : '<div class="qr-static">' + img + "</div>";
}
function qrCaption() {
  return vitraQrClickable()
    ? "Toque no QR Code para abrir o WhatsApp. Para entrar, use as credenciais ao lado."
    : "O QR fornecido abre o WhatsApp. Para entrar, use as credenciais ao lado.";
}
ACT.qrlink = () => {
  if (vitraQrClickable()) vitraOpenExternal(QR_LINK);
};
"""

# O trecho do QR e uma concatenacao de strings JS (sem aspas antes do <div>).
QR_HTML_OLD = """<div class="qr-frame"><img src="').concat(QR_IMAGE, '" alt="QR Code fornecido"></div><p class="qr-caption">O QR fornecido abre o WhatsApp. Para entrar, use as credenciais ao lado.</p></div></div>');"""
QR_HTML_NEW = """<div class="qr-frame">').concat(qrCodeHTML(), '</div><p class="qr-caption">').concat(qrCaption(), '</p></div></div>');"""

# ---------------------------------------------------------------------------
# (9) Cache da lista: entrada instantanea, atualizacao em segundo plano
# ---------------------------------------------------------------------------
CACHE_HELPERS = r"""/* === Rodada 3: cache local da playlist (canais, filmes, series, pastas, EPG).
   Evita esperar a rede ao abrir o app: os dados sao instalados antes do splash
   sumir e a lista e atualizada silenciosamente em segundo plano. O snapshot e
   dividido em blocos para respeitar o limite de ~5 MB do localStorage/WebView. === */
const VITRA_CACHE_CHUNK = 800000;
function playlistCacheKey(host, user) {
  return "vitra.playlist." + stableHash(String(host || "") + "|" + String(user || ""));
}
function vitraCacheWrite(key, text) {
  const n = Math.ceil(text.length / VITRA_CACHE_CHUNK);
  localStorage.setItem(key + ".meta", JSON.stringify({ n: n, at: Date.now() }));
  for (let i = 0; i < n; i++) localStorage.setItem(key + "." + i, text.slice(i * VITRA_CACHE_CHUNK, (i + 1) * VITRA_CACHE_CHUNK));
  localStorage.setItem("vitra.playlist.last", key);
}
function vitraCacheRead(key) {
  const meta = JSON.parse(localStorage.getItem(key + ".meta") || "null");
  if (!meta || !meta.n) return null;
  let text = "";
  for (let i = 0; i < meta.n; i++) text += localStorage.getItem(key + "." + i) || "";
  return JSON.parse(text);
}
function savePlaylistCache(kind) {
  try {
    const mode = kind || app.mode;
    if (mode === "demo" || mode === "offline") return;
    const s = app.session || {}, src = app.source || {};
    const host = s.host || src.url || src.name || "local", user = s.user || "";
    if (!CH.length && !M.length && !S.length) return;
    const slim = (list) => list.map((x) => { const o = Object.assign({}, x); delete o.raw; return o; });
    const payload = {
      at: Date.now(), kind: mode === "m3u" ? "m3u" : "xtream",
      host: host, user: user, source: app.source || null,
      ch: slim(CH), m: M.slice(), s: S.slice(),
      cats: CATS.slice(), mpills: MPILLS.slice(), spills: SPILLS.slice(),
      xml: app.xml || {}
    };
    let text = JSON.stringify(payload);
    if (text.length > 4000000) { payload.xml = {}; text = JSON.stringify(payload); }
    if (text.length > 4000000) return;
    vitraCacheWrite(playlistCacheKey(host, user), text);
  } catch (e) {}
}
function readPlaylistCache(host, user) {
  try {
    const key = host && user ? playlistCacheKey(host, user) : localStorage.getItem("vitra.playlist.last");
    if (!key) return null;
    const c = vitraCacheRead(key);
    if (!c || !Array.isArray(c.ch) || !c.ch.length) return null;
    if (Date.now() - Number(c.at || 0) > 30 * 864e5) return null;
    return c;
  } catch (e) { return null; }
}
function installCachedCatalog(c) {
  if (!c || !Array.isArray(c.ch) || !c.ch.length) return false;
  replaceArray(CH, c.ch);
  replaceArray(M, Array.isArray(c.m) ? c.m : []);
  replaceArray(S, Array.isArray(c.s) ? c.s : []);
  replaceArray(CATS, Array.isArray(c.cats) && c.cats.length ? c.cats : ["Todos"]);
  replaceArray(MPILLS, Array.isArray(c.mpills) && c.mpills.length ? c.mpills : ["TODOS"]);
  replaceArray(SPILLS, Array.isArray(c.spills) && c.spills.length ? c.spills : ["Todas"]);
  app.xml = c.xml || {};
  updatePrograms();
  state.tvCat = "Todos";
  state.mCat = "TODOS";
  state.sCat = "Todas";
  try { heroCandidates = null; heroSelectedKey = ""; state.heroI = 0; } catch (e) {}
  return true;
}
async function refreshCachedCatalogInBackground() {
  try {
    await new Promise((r) => setTimeout(r, 1500));
    await loadXtream();
    if (state.screen !== "login") rerender();
    if (app.epgURL) await loadXML(await (await request(app.epgURL)).text());
    storage.set("playlistRefreshAt", Date.now());
  } catch (e) {}
}
"""

RESTORE_FINISH_OLD = """  const finish = () => {
    const remain = Math.max(0, 900 - (Date.now() - start));"""
RESTORE_FINISH_NEW = """  const finish = (fast) => {
    const remain = fast ? 0 : Math.max(0, 900 - (Date.now() - start));"""

RESTORE_OLD = """  const account = (active == null ? void 0 : active.isLoggedIn) && Array.isArray(accounts) ? accounts.find((a) => a.host === active.host && a.user === active.user && typeof a.pass === "string") : null;
  if (!account) {
    finish();
    return;
  }"""
RESTORE_NEW = r"""  const account = (active == null ? void 0 : active.isLoggedIn) && Array.isArray(accounts) ? accounts.find((a) => a.host === active.host && a.user === active.user && typeof a.pass === "string") : null;
  /* Cache primeiro: entra na Home sem aguardar carregamento de rede. */
  const cachedList = readPlaylistCache(account && account.host, account && account.user);
  if (cachedList && installCachedCatalog(cachedList)) {
    app.session = account ? { host: account.host, user: account.user, pass: account.pass } : null;
    app.mode = cachedList.kind === "m3u" ? "m3u" : "xtream";
    app.source = cachedList.source || (app.mode === "xtream" ? { kind: "xtream" } : null);
    state.hist = [];
    state.ch = null;
    go("home", { noPush: true });
    finish(true);
    if (app.mode === "xtream") refreshCachedCatalogInBackground();
    return;
  }
  if (!account) {
    finish();
    return;
  }"""

# ---------------------------------------------------------------------------
# (6) Loading: tela preta somente no 1o canal; troca = so o spinner
# ---------------------------------------------------------------------------
BOOT_HELPERS_OLD = r"""let vitraBootTimer = 0;
function showVitraBoot() {
  const b = $("#vitra-boot");
  if (b) b.hidden = false;
  clearTimeout(vitraBootTimer);
  vitraBootTimer = setTimeout(hideVitraBoot, 12000);
}
function hideVitraBoot() {
  clearTimeout(vitraBootTimer);
  const b = $("#vitra-boot");
  if (b) b.hidden = true;
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) hideVitraBoot(); });
window.addEventListener("focus", hideVitraBoot);"""
BOOT_HELPERS_NEW = r"""let vitraBootTimer = 0, vitraPlaybackOpen = false, vitraNativePlaying = false, vitraLastOpenSwitch = false;
function showVitraBoot() {
  const switching = vitraPlaybackOpen || vitraNativePlaying || $("#player").classList.contains("on");
  vitraLastOpenSwitch = switching;
  vitraPlaybackOpen = true;
  const black = $("#vitra-boot"), spinner = $("#vitra-switch");
  if (black) black.hidden = switching;      /* tela preta SOMENTE no 1o canal */
  if (spinner) spinner.hidden = !switching; /* troca: so o circulo, sem caixa preta */
  clearTimeout(vitraBootTimer);
  vitraBootTimer = setTimeout(hideVitraBoot, 12000);
}
function hideVitraBoot() {
  clearTimeout(vitraBootTimer);
  const black = $("#vitra-boot"), spinner = $("#vitra-switch");
  if (black) black.hidden = true;
  if (spinner) spinner.hidden = true;
}
function vitraResetPlayback() {
  vitraPlaybackOpen = false;
  vitraNativePlaying = false;
  vitraLastOpenSwitch = false;
  hideVitraBoot();
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) vitraResetPlayback(); });
window.addEventListener("focus", hideVitraBoot);
const vitraNativeBackBoot = window.vitraNativeBack;
window.vitraNativeBack = () => {
  vitraResetPlayback();
  return vitraNativeBackBoot && vitraNativeBackBoot();
};
const vitraCloseBoot = closePlayer;
closePlayer = () => {
  vitraResetPlayback();
  return vitraCloseBoot();
};
ACT.closeplayer = closePlayer;"""


# ===========================================================================
# INDEX
# ===========================================================================
def patch_index_round3(text, report):
    # --- CSS (itens 2, 6, 7, 8, 10, 11) ---
    text = sub1(text, "</style>", INDEX_R3_CSS + "\n</style>", "css rodada 3")
    report.append("Foco D-pad: anel segue contorno/bordas, sem scale desalinhado")
    report.append("Detalhes: capa separada das informacoes (filmes e series)")
    report.append("Listas Salvas / Canais Recentes: bordas da selecao nao cortadas (mobile+TV)")
    report.append("Loading: overlay transparente so com spinner para troca de canal")

    # --- (1) Hero ---
    text = sub1(text, DEMO_OBJECTS_OLD, DEMO_OBJECTS_NEW, "demo movie objects")
    text = sub1(text, HERO_LOCAL_OLD, HERO_LOCAL_NEW, "hero sem wallpaper demo")
    text = sub1(text, RECOVER_LOCAL_OLD, RECOVER_LOCAL_NEW, "recoverLocal somente demo")
    text = sub1(text, HERO_MOVIES_OLD, HERO_MOVIES_NEW, "heroMovies dedupe")
    report.append("Hero conta paga: sem itens/wallpapers de demonstracao")
    report.append("Hero: nomes normalizados, variantes (L) e capas iguais removidas")

    # --- (3) EPG autoplay ---
    text = sub1(text, SELECT_GUIDE_OLD, SELECT_GUIDE_NEW, "selectGuide autoplay mini")
    report.append("EPG: selecionar canal sempre reproduz no mini player")

    # --- (7) Watch List em Filmes e Series ---
    text = sub1(text, MPILLS_OLD, MPILLS_NEW, "mPills Watch List")
    text = sub1(text, SPILLS_OLD, SPILLS_NEW, "sPills Watch List")
    text = sub1(text, MLIST_OLD, MLIST_NEW, "mList Watch List")
    text = sub1(text, SLIST_OLD, SLIST_NEW, "sList Watch List")
    report.append("Filmes/Series: pasta 'Watch List' antes de 'Todos'/'Todas', com filtro")

    # --- (8) QR Code ---
    text = sub1(text, "function loginScreen() {", QR_HELPERS + "\nfunction loginScreen() {",
                "helpers QR")
    text = sub1(text, QR_HTML_OLD, QR_HTML_NEW, "qr clicavel no mobile")
    report.append("QR Code: clicavel no celular -> https://wa.link/dlcvup; estatico na TV/Box")

    # --- (9) cache da lista ---
    text = sub1(text,
                "  installXtream(catalog(live), lc, catalog(vod), vc, catalog(series), sc);",
                "  installXtream(catalog(live), lc, catalog(vod), vc, catalog(series), sc);\n  savePlaylistCache(\"xtream\");",
                "salva cache xtream")
    text = sub1(text,
                "  app.source = source;\n  toast(\"\".concat(channels.length, \" canais carregados\"));",
                "  app.source = source;\n  savePlaylistCache(\"m3u\");\n  toast(\"\".concat(channels.length, \" canais carregados\"));",
                "salva cache m3u")
    text = sub1(text,
                "  app.xml = result;\n  updatePrograms();\n}",
                "  app.xml = result;\n  updatePrograms();\n  savePlaylistCache();\n}",
                "salva cache epg")
    text = sub1(text,
                "ACT.demo = () => {\n  storage.set(\"activeAccount\", { isLoggedIn: false });",
                "ACT.demo = () => {\n  try { localStorage.removeItem(\"vitra.playlist.last\"); } catch (e) {}\n  storage.set(\"activeAccount\", { isLoggedIn: false });",
                "demo limpa ponteiro do cache")
    text = sub1(text,
                "ACT.disconnect = () => {\n  cancelPendingRequests();\n  storage.set(\"activeAccount\", { isLoggedIn: false });",
                "ACT.disconnect = () => {\n  cancelPendingRequests();\n  try { localStorage.removeItem(\"vitra.playlist.last\"); } catch (e) {}\n  storage.set(\"activeAccount\", { isLoggedIn: false });",
                "disconnect limpa ponteiro do cache")
    text = sub1(text, RESTORE_FINISH_OLD, RESTORE_FINISH_NEW, "finish instantaneo")
    text = sub1(text, RESTORE_OLD, RESTORE_NEW, "restore cache-first")
    text = sub1(text, "async function restoreActiveSession() {",
                CACHE_HELPERS + "\nasync function restoreActiveSession() {",
                "helpers de cache")
    report.append("Cache da lista: entrada instantanea + atualizacao silenciosa em background")

    # --- (6) loading ---
    text = sub1(text, '<div id="vitra-boot" hidden><div class="vitra-boot-spin"></div></div>',
                '<div id="vitra-boot" hidden><div class="vitra-boot-spin"></div></div>\n'
                '<div id="vitra-switch" hidden><div class="vitra-boot-spin"></div></div>',
                "html vitra-switch")
    text = sub1(text, BOOT_HELPERS_OLD, BOOT_HELPERS_NEW, "helpers boot rodada 3")
    text = sub1(text,
                "function openPrimeBrowser(url, context, items, index) {\n  showVitraBoot();\n  const p = $(\"#player\");",
                "function openPrimeBrowser(url, context, items, index) {\n  vitraPlaybackOpen = true;\n  const p = $(\"#player\");",
                "marca player aberto")
    text = sub1(text,
                "  const native = window.VitraAndroid;\n  if (native) {\n    if (state.screen === \"epg\") stopMini();",
                "  const native = window.VitraAndroid;\n  if (native) {\n    vitraNativePlaying = true;\n    if (state.screen === \"epg\") stopMini();",
                "marca player nativo aberto")
    text = sub1(text,
                "tvLayout: tvLayoutEnabled() } }, \"*\"); hideVitraBoot(); };",
                "tvLayout: tvLayoutEnabled(), channelSwitch: vitraLastOpenSwitch } }, \"*\"); hideVitraBoot(); };",
                "postMessage channelSwitch")
    report.append("Loading: tela preta apenas no 1o canal; troca mostra so o loading")

    # --- validacoes ---
    for token, desc in [
        ("https://wa.link/dlcvup", "link do QR"),
        ("savePlaylistCache", "cache da lista"),
        ("vitra-switch", "overlay de troca"),
        ("Watch List", "pasta Watch List"),
        ("dedupeHeroMovies", "dedupe do Hero"),
        ("DEMO_HERO_IMAGES", "wallpapers do Hero (rodada 2)"),
        (".watch-heart", "coracao unificado (rodada 2)"),
    ]:
        if token not in text:
            raise RuntimeError("[round3] recurso ausente: %s (%s)" % (desc, token))
    if text.count("function heroWallpaper(") != 1:
        raise RuntimeError("[round3] heroWallpaper duplicado")
    return text, report


# ===========================================================================
# PLAYER (uma unica fonte: o primePage embutido passa a ser copia identica)
# ===========================================================================
PLAYER_R3_CSS = r"""
/* === Rodada 3 (player) === */
/* (2) Foco D-pad acompanha o contorno de cada botao/card */
.focusable:focus{outline:2px solid #FFFFFF!important;outline-offset:-2px!important;box-shadow:inset 0 0 0 2px rgba(255,255,255,.92),0 0 18px rgba(255,255,255,.3)!important}
/* (4) Guia EPG: exatamente 2 guias por vez, sem item cortado */
#epgRows,#channelRows{flex:none;height:84px;max-height:84px;min-height:84px;overflow:hidden;padding:0 8px 4px}
.guide-row{position:relative;box-sizing:border-box;height:40px;padding:6px 10px;line-height:16px;font-size:13px;color:var(--txt);border-radius:10px;cursor:pointer;outline:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.guide-row b{font-weight:700}
.guide-row:focus{background:rgba(255,255,255,.12);outline:2px solid #FFFFFF;outline-offset:-2px;box-shadow:inset 0 0 0 2px rgba(255,255,255,.9)}
.guide-empty{opacity:.2;cursor:default}
.guide-row .now-pct{position:absolute;left:10px;right:10px;bottom:4px;margin-top:0;height:2px}
.guide-row .now-fill{height:100%}
/* (5) Lista de canais no canto esquerdo: mesma proporcao/alinhamento do EPG */
#channelPanel{position:absolute;left:24px;right:auto;bottom:68px;width:400px;max-width:calc(100% - 24px);max-height:28vh;z-index:2;display:flex;flex-direction:column;border-radius:14px;background:var(--glass-strong);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);border:1px solid var(--stroke);overflow:hidden}
#channelHead{display:flex;flex:none;align-items:center;padding:8px 12px 6px;min-width:0}
#channelHead>*+*{margin-left:6px}
@media(max-width:820px){#epgPanel,#channelPanel{width:44%;max-width:44%}}
@media(max-width:620px){#channelPanel{bottom:52px;max-height:24vh}#epgRows,#channelRows{height:76px;max-height:76px;min-height:76px}.guide-row{height:36px;line-height:15px}}
html.tv-performance #channelPanel{-webkit-backdrop-filter:none!important;backdrop-filter:none!important}
/* (6) Troca de canal: apenas o circulo, sem caixa/tela preta */
#switchOverlay{position:fixed;top:0;right:0;bottom:0;left:0;width:100%;height:100%;z-index:9998;background:transparent;display:flex;align-items:center;justify-content:center;pointer-events:none}
#switchOverlay[hidden]{display:none!important}
#switchOverlay .boot-spinner{width:48px;height:48px;filter:drop-shadow(0 2px 10px rgba(0,0,0,.95))}
"""

PLAYER_BOOT_SCRIPT_R3 = r"""<script>
/* Rodada 3: tela preta SOMENTE no primeiro canal aberto. Nas trocas de canal
   fica apenas o circulo de loading sobre a imagem/transicao (fundo transparente,
   largura total da tela, sem caixa preta menor). */
(function () {
  "use strict";
  var ov = document.getElementById("bootOverlay"), sw = document.getElementById("switchOverlay"), root = document.getElementById("app");
  var started = false, timer = 0;
  function show(isSwitch) {
    var first = !started && !isSwitch;
    started = true;
    if (ov) ov.hidden = !first;
    if (sw) sw.hidden = first;
    if (root) root.classList.toggle("is-booting", first);
    clearTimeout(timer);
    timer = setTimeout(hide, 12000);
  }
  function hide() {
    clearTimeout(timer);
    if (ov) ov.hidden = true;
    if (sw) sw.hidden = true;
    if (root) root.classList.remove("is-booting");
  }
  window.VitraBootShow = show;
  timer = setTimeout(hide, 12000);
  /* player nativo: a bridge chama window.VitraPrimeStart (pagina persistente) */
  var start = window.VitraPrimeStart;
  if (typeof start === "function") {
    window.VitraPrimeStart = function (d) { show(); return start(d); };
  }
  /* player em iframe: o app avisa se e troca de canal */
  window.addEventListener("message", function (e) {
    if (e.source === window.parent && e.data && e.data.type === "vitra-player-start") show(e.data.data && e.data.data.channelSwitch);
  });
  var v = document.getElementById("video");
  if (v) {
    v.addEventListener("playing", hide);
    v.addEventListener("loadeddata", hide);
    v.addEventListener("error", hide);
  }
  /* player nativo nao dispara eventos no <video>: usa o snapshot da bridge */
  var tick = setInterval(function () {
    if (!started) return;
    try {
      var b = window.VitraPlayback;
      if (b && typeof b.snapshot === "function") {
        var s = JSON.parse(b.snapshot());
        if (s && !s.paused) hide();
      } else if (v && !v.paused && v.readyState >= 2) hide();
    } catch (err) {}
  }, 500);
  window.VitraBootHide = hide;
})();
</script>
"""

EPG_PANEL_OLD = r"""    <section id="epgPanel" hidden aria-label="EPG — Programação">
      <div id="epgHead">
        <span class="epg-title">EPG • PROGRAMAÇÃO</span>
        <span class="epg-hint">(Rolar para ver mais ▾)</span>
        <span class="epg-spacer"></span>
        <button id="epgUp" class="miniBtn focusable" tabindex="-1" aria-label="Subir programação"></button>
        <button id="epgDown" class="miniBtn focusable" tabindex="-1" aria-label="Descer programação"></button>
      </div>
      <div id="epgRows"></div>
    </section>"""
EPG_PANEL_NEW = r"""    <section id="epgPanel" hidden aria-label="EPG — Programação">
      <div id="epgHead">
        <span class="epg-title">EPG • PROGRAMAÇÃO</span>
        <span class="epg-hint" id="epgHint">(2 guias por vez ▾)</span>
        <span class="epg-spacer"></span>
        <button id="epgUp" class="miniBtn focusable" tabindex="-1" aria-label="Subir programação"></button>
        <button id="epgDown" class="miniBtn focusable" tabindex="-1" aria-label="Descer programação"></button>
      </div>
      <div id="epgRows"></div>
    </section>

    <section id="channelPanel" hidden aria-label="Lista de canais">
      <div id="channelHead">
        <span class="epg-title">LISTA DE CANAIS</span>
        <span class="epg-hint" id="channelHint">(2 por vez ▾)</span>
        <span class="epg-spacer"></span>
        <button id="channelUp" class="miniBtn focusable" tabindex="-1" aria-label="Subir canais"></button>
        <button id="channelDown" class="miniBtn focusable" tabindex="-1" aria-label="Descer canais"></button>
      </div>
      <div id="channelRows"></div>
    </section>"""

BUILD_EPG_OLD = r"""  function buildEpg() {
    const rows = $("epgRows");
    rows.innerHTML = "";
    MOCK.live.epg.forEach((p) => {
      const d = document.createElement("div");
      d.className = "epg-row focusable";
      d.tabIndex = -1;
      d.innerHTML = (p.tag ? "<b>" + escapeText(p.tag) + ": </b>" : "") + escapeText(p.ini) + " - " + escapeText(p.fim) + " | " + escapeText(p.nome) + (p.agora ? '<div class="now-pct"><div class="now-fill" style="width:' + p.pct + '%"></div></div>' : "");
      d.addEventListener("click", () => toast("Programa: " + p.nome));
      rows.appendChild(d);
    });
  }"""

BUILD_EPG_NEW = r"""  /* === Rodada 3: EPG e Lista de canais em janelas de exatamente 2 guias.
     A janela anda 1 linha por vez; o item selecionado nunca fica cortado. === */
  const GUIDE_SIZE = 2, guideOffset = { epgRows: 0, channelRows: 0 };
  function guideBox(id) { return document.getElementById(id); }
  function guideRows(id) { const b = guideBox(id); return b ? [].slice.call(b.children) : []; }
  function guideRender(id, items, makeRow, start) {
    const box = guideBox(id);
    if (!box) return 0;
    const list = items || [], max = Math.max(0, list.length - GUIDE_SIZE);
    let off = typeof start === "number" ? start : (guideOffset[id] || 0);
    off = Math.max(0, Math.min(off, max));
    guideOffset[id] = off;
    const active = document.activeElement;
    const slot = active && active.parentNode === box ? guideRows(id).indexOf(active) : -1;
    box.innerHTML = "";
    for (let i = 0; i < GUIDE_SIZE; i++) {
      const row = document.createElement("div"), item = list[off + i];
      row.className = "guide-row" + (item ? " focusable" : " guide-empty");
      row.tabIndex = -1;
      if (item) makeRow(row, item, off + i);
      else row.innerHTML = "&nbsp;";
      box.appendChild(row);
    }
    box.scrollTop = 0;
    const hint = document.getElementById(id === "epgRows" ? "epgHint" : "channelHint");
    if (hint) hint.textContent = list.length > GUIDE_SIZE
      ? "(" + (off + 1) + "-" + Math.min(off + GUIDE_SIZE, list.length) + " de " + list.length + " ▾)" : "";
    if (slot >= 0) {
      const target = box.children[slot];
      if (target && target.classList.contains("focusable")) focusPlayer(target);
    }
    return off;
  }
  function guideStep(id, items, makeRow, delta) {
    const list = items || [], max = Math.max(0, list.length - GUIDE_SIZE);
    const cur = guideOffset[id] || 0, next = Math.max(0, Math.min(cur + delta, max));
    if (next === cur) return false;
    const box = guideBox(id), active = document.activeElement;
    const inside = !!(box && active && active.parentNode === box);
    guideRender(id, list, makeRow, next);
    if (inside) {
      const rows = guideRows(id), target = rows[delta > 0 ? GUIDE_SIZE - 1 : 0];
      if (target && target.classList.contains("focusable")) focusPlayer(target);
    }
    return true;
  }
  function epgMakeRow(d, p) {
    d.className = "epg-row guide-row focusable";
    d.innerHTML = (p.tag ? "<b>" + escapeText(p.tag) + ": </b>" : "") + escapeText(p.ini) + " - " + escapeText(p.fim) + " | " + escapeText(p.nome) + (p.agora ? '<div class="now-pct"><div class="now-fill" style="width:' + p.pct + '%"></div></div>' : "");
    d.addEventListener("click", () => toast("Programa: " + p.nome));
  }
  function buildEpg() {
    guideRender("epgRows", MOCK.live.epg || [], epgMakeRow);
  }
  function channelMakeRow(d, item, i) {
    d.className = "channel-row guide-row focusable";
    d.innerHTML = (i === (playbackData.index || 0) ? "<b>▸ </b>" : "") + escapeText(item.title);
    d.addEventListener("click", () => { closeChannelPanel(); changeItem(i); });
  }
  function buildChannels() {
    guideRender("channelRows", playbackData.items || [], channelMakeRow);
  }
  function closeChannelPanel() {
    const p = $("channelPanel");
    if (p) p.hidden = true;
  }"""

CHANNEL_PILL_OLD = r"""      L.appendChild(pill(ICONS.list + "<span>LISTA DE CANAIS</span>", () => showItems("LISTA DE CANAIS")));"""
CHANNEL_PILL_NEW = r"""      const channelBtn = pill(ICONS.list + "<span>LISTA DE CANAIS</span>", () => {
        const p = $("channelPanel");
        if (!p) return;
        p.hidden = !p.hidden;
        channelBtn.classList.toggle("active", !p.hidden);
        if (!p.hidden) {
          const items = playbackData.items || [];
          guideOffset.channelRows = Math.max(0, Math.min(playbackData.index || 0, Math.max(0, items.length - GUIDE_SIZE)));
          buildChannels();
          const first = guideRows("channelRows").find((r) => r.classList.contains("focusable"));
          if (first) focusPlayer(first);
        }
      });
      L.appendChild(channelBtn);"""

EPG_BUTTONS_OLD = r"""  $("epgUp").innerHTML = ICONS.up;
  $("epgDown").innerHTML = ICONS.down;
  $("epgUp").addEventListener("click", () => $("epgRows").scrollBy(0, -100));
  $("epgDown").addEventListener("click", () => $("epgRows").scrollBy(0, 100));"""
EPG_BUTTONS_NEW = r"""  $("epgUp").innerHTML = ICONS.up;
  $("epgDown").innerHTML = ICONS.down;
  $("channelUp").innerHTML = ICONS.up;
  $("channelDown").innerHTML = ICONS.down;
  $("epgUp").addEventListener("click", () => guideStep("epgRows", MOCK.live.epg || [], epgMakeRow, -1));
  $("epgDown").addEventListener("click", () => guideStep("epgRows", MOCK.live.epg || [], epgMakeRow, 1));
  $("channelUp").addEventListener("click", () => guideStep("channelRows", playbackData.items || [], channelMakeRow, -1));
  $("channelDown").addEventListener("click", () => guideStep("channelRows", playbackData.items || [], channelMakeRow, 1));"""

KEYDOWN_INSERT = r"""    /* Guia EPG / Lista de canais: sobe/desce linearmente pela janela de 2 guias,
       sem pular para linhas fora da area visivel e sem cortar a selecao. */
    if ((e.key === "ArrowDown" || e.key === "ArrowUp") && document.activeElement &&
        document.activeElement.classList && document.activeElement.classList.contains("guide-row")) {
      const active = document.activeElement, id = active.parentNode.id;
      const list = id === "epgRows" ? (MOCK.live.epg || []) : (playbackData.items || []);
      const make = id === "epgRows" ? epgMakeRow : channelMakeRow;
      const rows = guideRows(id), i = rows.indexOf(active), dir = e.key === "ArrowDown" ? 1 : -1;
      const target = rows[i + dir];
      if (target && target.classList.contains("focusable")) focusPlayer(target);
      else guideStep(id, list, make, dir);
      e.preventDefault();
      return;
    }
    switch(e.key){"""

LOAD_OLD = r"""    $("epgPanel").hidden = mode !== "live";
    state.epgOn = mode === "live";"""
LOAD_NEW = r"""    $("epgPanel").hidden = mode !== "live";
    closeChannelPanel();
    state.epgOn = mode === "live";"""

# Os dois players (standalone e primePage embutido) tem o MESMO CSS/HTML, mas o
# JavaScript do embutido e minificado. Estas expressoes aceitam os dois formatos.
BUILD_EPG_RE = r"[ \t]*function buildEpg\(\)\s*\{.*?\n[ \t]*\}[ \t]*(?=\n|$)"
CHANNEL_PILL_RE = r"[ \t]*L\.appendChild\(pill\(ICONS\.list[^\n]*\)\);[ \t]*\n"
EPG_BUTTONS_RE = r"[ \t]*\$\([\"']epgUp[\"']\)\.innerHTML.*?\$\([\"']epgDown[\"']\)\.addEventListener\([^\n]*?scrollBy\(0,\s*100\)\);[ \t]*\n"
KEYDOWN_RE = r"([ \t]*remoteNavigated\s*=\s*true;\s*wake\(\);\s*\})\s*switch\s*\(e\.key\)\s*\{"
LOAD_RE = r"[ \t]*\$\([\"']epgPanel[\"']\)\.hidden\s*=\s*[^\n;]+;\s*state\.epgOn\s*=\s*[^\n;]+;"
CHANGE_ITEM_RE = r"if\s*\(NATIVE\)\s*NATIVE\.selectItem\(index\)"


def sub1re(text, pattern, new, label, flags=0):
    out, n = re.subn(pattern, lambda m: new, text, count=1, flags=flags)
    if n != 1:
        raise RuntimeError("[round3 player] %s: esperava 1 ocorrencia, achou %d" % (label, n))
    return out


def patch_player_round3(text, report):
    # --- CSS ---
    text = sub1(text,
                "#app.is-booting #ui,#app.is-booting #menuLayer{visibility:hidden;opacity:0}\n\n</style>",
                "#app.is-booting #ui,#app.is-booting #menuLayer{visibility:hidden;opacity:0}\n"
                + PLAYER_R3_CSS + "\n</style>",
                "css rodada 3 player")

    # --- HTML ---
    text = sub1(text, EPG_PANEL_OLD, EPG_PANEL_NEW, "painel de canais")
    text = sub1(text,
                '  <div id="bootOverlay"><div class="boot-spinner"></div></div>',
                '  <div id="bootOverlay" hidden><div class="boot-spinner"></div></div>\n'
                '  <div id="switchOverlay" hidden><div class="boot-spinner"></div></div>',
                "html overlays de loading")

    # --- JS (formato agnóstico) ---
    text = sub1re(text, BUILD_EPG_RE, BUILD_EPG_NEW, "buildEpg 2 guias", re.S)
    text = sub1re(text, CHANNEL_PILL_RE, CHANNEL_PILL_NEW + "\n", "botao lista de canais")
    text = sub1re(text, EPG_BUTTONS_RE, EPG_BUTTONS_NEW + "\n", "botoes up/down", re.S)

    m = re.search(KEYDOWN_RE, text, re.S)
    if not m:
        raise RuntimeError("[round3 player] ancora do D-pad nao encontrada")
    text = text[:m.start()] + m.group(1) + "\n" + KEYDOWN_INSERT + text[m.end():]

    text = sub1re(text, LOAD_RE, LOAD_NEW, "fecha painel de canais", re.S)
    text = sub1re(text, CHANGE_ITEM_RE,
                  'if(window.VitraBootShow)window.VitraBootShow(true);if(NATIVE)NATIVE.selectItem(index)',
                  "loading na troca nativa")
    report.append("Player: guia EPG e Lista de canais com 2 itens por vez, selecao inteira")
    report.append("Player: Lista de canais no canto esquerdo, mesma proporcao/alinhamento do EPG")

    # --- (6) boot: tela preta so no 1o canal ---
    text = sub1(text, PLAYER_BOOT_SCRIPT, PLAYER_BOOT_SCRIPT_R3, "boot script rodada 3")
    report.append("Player: tela preta apenas no 1o canal; troca = so loading transparente")

    # --- validacoes ---
    for token, desc in [
        ("#channelPanel{", "painel esquerdo"),
        ("GUIDE_SIZE = 2", "2 guias por vez"),
        ("switchOverlay", "overlay de troca"),
        ("channelSwitch", "flag de troca de canal"),
        ("VitraBootShow", "loading nativo"),
        ("#centerZone{z-index:4}", "play/pause preservado"),
    ]:
        if token not in text:
            raise RuntimeError("[round3 player] recurso ausente: %s (%s)" % (desc, token))
    return text, report
