# -*- coding: utf-8 -*-
"""Verificador da Rodada 15 (contenção/finalização) — VITRA-PLAYER.

R15-1: reversão da atualização do Hero de Filmes/Séries — os repaints de
       chegada de arte voltam (2x try/repaint + 1x setTimeout) e o rodapé do
       applyBackdrop volta ao texto original; o marcador do 14 (4) sai.
R15-2: Hero da Home — HERO_PICK_MAX = 30; pool completo reordenado por gênero
       (sem truncar); pasta Lançamentos/Nacional e equivalentes anuladas;
       sem repetir item/imagem; wallpaper válido obrigatório.
"""
import base64
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "apk_work", "patched", "assets", "index.html")
PLAYER = os.path.join(ROOT, "apk_work", "patched", "assets", "primeon-player.html")

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def only(pat, text):
    return re.findall(pat, text) == [m for m in re.findall(pat, text)][:1] and len(re.findall(pat, text)) == 1


s = open(INDEX, encoding="utf-8").read()
p = open(PLAYER, encoding="utf-8").read()

print("== R15-1: reversão do repaint do TMDB (Hero de Filmes/Séries) ==")
check("repaint de chegada de arte restaurado (2x)",
      s.count('if (state.screen === "home" && hero && !hero.contains(document.activeElement)) repaintHero();') == 2)
check("setTimeout(() => repaintHero(), 400) restaurado",
      s.count("setTimeout(() => repaintHero(), 400)") == 1)
check("rodape do applyBackdrop restaurado (fallback so quando existe — R16)",
      s.count('if (fb && image.getAttribute("src") !== fb && (image.getAttribute("src") || "").indexOf("demo-hero-") < 0) image.src = fb;') == 1)
check("marcador 14 (4) de imagem-only ausente",
      "Rodada 14 (4): chegada de arte" not in s)

print("== R15-2: Hero da Home — 30 itens, sem Lançamentos/Nacional ==")
check("HERO_PICK_MAX = 30", "const HERO_PICK_MAX = 30;" in s)
check("marcador Rodada 15 (2)", "Rodada 15 (2): Hero da Home" in s)
check("heroFolderKind bloqueia nacional/lancament",
      's.indexOf("nacional") >= 0 || s.indexOf("lancament") >= 0) return "blocked"' in s)
check("heroCompose pula bloqueados", 'if (heroFolderKind(item) === "blocked") continue;' in s)
check("heroCompose sem truncamento fourK/15", "fourK" not in s)
check("dedupe exige wallpaper valido", "if (!heroHasWallpaper(item)) continue;" in s)
check("distinctWallpaperHero descarta imagem repetida",
      'if (known && !claimHeroWallpaper(known, backdropKey(item, "movie"))) continue;' in s)
check("fillHeroPool mira HERO_PICK_MAX (30)",
      "if (heroMovies().length >= HERO_PICK_MAX) return;" in s and
      "if (size >= HERO_MAX_SLIDES) break;" in s)

print("== estável preservado ==")
check("EPG 3 dias", "days=3" in s)
check("boot blindado", "cache corrompido/incompleto nunca derruba o boot" in s)
check("foco do episodio na capa", ".ep[data-f]:focus .eth" in s)
try:
    emb = base64.b64decode(re.search(r'const primePage = "([A-Za-z0-9+/=]+)";', s).group(1)).decode("utf8")
except Exception:  # noqa: BLE001
    emb = ""
check("player standalone: ponte de foco (14-6)", "Rodada 14 (6)" in p and 'closest("#bottomRight")' in p)
check("player embutido: ponte de foco (14-6)", "Rodada 14 (6)" in emb and 'closest("#bottomRight")' in emb)
check("player standalone: retentativa (14-7)", "Rodada 14 (7)" in p and "__vitraWatchdog" in p)
check("player embutido: retentativa (14-7)", "Rodada 14 (7)" in emb and "__vitraWatchdog" in emb)

print("== node: montagem do Hero da Home (30 itens) ==")
JS = r"""
const assert = (c, m) => { if (!c) { console.error("FAIL " + m); process.exit(1); } };
function normLanc(s){ return String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase(); }
function heroFolderKind(item) {
  const s = normLanc((item && item.g) || "") + " " + normLanc((item && item.cat) || "");
  if (s.indexOf("nacional") >= 0 || s.indexOf("lancament") >= 0) return "blocked";
  if (s.indexOf("4k") >= 0 || s.indexOf("uhd") >= 0) return "4k";
  return "genre";
}
function heroCompose(list) {
  const groups = new Map();
  for (const pair of list) {
    const item = pair && pair[0];
    if (!item) continue;
    if (heroFolderKind(item) === "blocked") continue;
    const g = normLanc((item && item.g) || "") || "outros";
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g).push(pair);
  }
  const out = [];
  let added = true;
  while (added) {
    added = false;
    for (const ent of groups) {
      const take = ent[1].splice(0, 5);
      if (take.length) { for (const p of take) out.push(p); added = true; }
    }
  }
  return out;
}
function heroTitleKey(item){
  let t = String((item && item.t) || "").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  t = t.replace(/\(\s*(?:19|20)\d{2}\s*\)\s*$/g, " ").replace(/\b(?:19|20)\d{2}\b/g, "");
  return t.replace(/[^a-z0-9]+/g, "");
}
function heroCoverList(item){
  const out = [], img = String((item && item.img) || "");
  if (img.length > 12) out.push(img.split("?")[0].toLowerCase());
  return out;
}
function heroHasWallpaper(item){ return !!(item && item.art); }
function heroKnownWallpaper(item){ return String((item && item.art) || ""); }
const heroWallpaperOwners = new Map();
function claimHeroWallpaper(url, key) {
  const norm = String(url || "").trim();
  if (!norm) return true;
  const owner = heroWallpaperOwners.get(norm);
  if (owner && owner !== key) return false;
  heroWallpaperOwners.set(norm, key);
  return true;
}
function dedupeHeroMovies(list) {
  const names = new Set(), images = new Set(), out = [];
  for (const pair of list.slice(0, 240)) {
    const item = pair[0];
    if (!item) continue;
    if (!heroHasWallpaper(item)) continue;
    const nk = heroTitleKey(item), imgs = heroCoverList(item);
    if (nk && names.has(nk)) continue;
    if (imgs.some((u) => images.has(u))) continue;
    if (nk) names.add(nk);
    imgs.forEach((u) => images.add(u));
    out.push(pair);
    if (out.length >= 30) break;
  }
  return out;
}
function distinctWallpaperHero(list) {
  heroWallpaperOwners.clear();
  const out = [];
  for (const pair of list) {
    const item = pair && pair[0];
    if (!item) continue;
    const known = heroKnownWallpaper(item);
    if (known && !claimHeroWallpaper(known, "k" + pair[1])) continue;
    out.push(pair);
  }
  return out;
}
/* catalogo simulado: 6 pastas; 2 bloqueadas; alguns titulos/imagens repetidos */
const folders = ["Nacional", "Lançamentos 2026", "Filmes 4K", "Ação", "Comédia", "Drama", "Terror"];
const M = [];
for (let f = 0; f < folders.length; f++) {
  for (let i = 0; i < 80; i++) {
    M.push({ g: folders[f], cat: "", t: "Filme " + f + "-" + i + (i % 7 === 0 ? " (2024)" : ""),
             img: "http://x/" + f + "-" + i + ".jpg", art: "" });
  }
}
/* duplicatas de titulo/capa propositalmente espalhadas (devem cair) */
M[5 * 80 + 10].t = M[3 * 80 + 5].t + " (2024)";
M[6 * 80 + 11].img = M[3 * 80 + 6].img;
/* so 3 itens chegam com arte valida no boot (o caso real relatado) */
M[3*80+1].art = "http://a/1.jpg"; M[3*80+2].art = "http://a/2.jpg"; M[4*80+1].art = "http://a/3.jpg";
const pool = heroCompose(M.map((m, i) => [m, i]));
assert(pool.length > 300, "pool completo (nao truncado)");
assert(pool.every((pr) => heroFolderKind(pr[0]) !== "blocked"), "sem nacionais/lancamentos no pool");
function heroMovies(){ return distinctWallpaperHero(dedupeHeroMovies(pool)); }
let hero = heroMovies();
assert(hero.length === 3, "boot: 3 itens com arte (transiente)");
/* fillHeroPool simulado: TMDB entrega arte propria ate o alvo de 30 */
let seq = 0;
for (let cycle = 0; cycle < 200 && heroMovies().length < 30; cycle++) {
  const inHero = new Set(heroMovies().map((pr) => pr[1]));
  let changed = false;
  for (const pair of pool) {
    if (heroMovies().length >= 30) break;
    if (inHero.has(pair[1])) continue;
    const item = pair[0];
    const repeated = item.art && heroWallpaperOwners.has(String(item.art).trim());
    if (heroHasWallpaper(item) && !repeated) continue;
    item.art = "http://tmdb/" + (++seq) + ".jpg";
    changed = true;
  }
  if (!changed) break;
}
hero = heroMovies();
assert(hero.length === 30, "Hero alcancou 30 itens (veio " + hero.length + ")");
const names = new Set(), covers = new Set(), walls = new Set();
for (const pair of hero) {
  const item = pair[0];
  assert(heroFolderKind(item) !== "blocked", "sem pasta nacional/lancamento no Hero");
  assert(heroHasWallpaper(item), "todo slide com wallpaper valido");
  const nk = heroTitleKey(item);
  if (nk) { assert(!names.has(nk), "sem item repetido"); names.add(nk); }
  for (const u of heroCoverList(item)) { assert(!covers.has(u), "sem capa repetida"); covers.add(u); }
  const w = heroKnownWallpaper(item).trim();
  { assert(!walls.has(w), "sem wallpaper repetido"); walls.add(w); }
}
console.log("OK hero=30 distintos, sem bloqueados, sem repetir item/capa/wallpaper");
"""
r = subprocess.run(["node", "-e", JS], capture_output=True, text=True, cwd=ROOT)
sys.stdout.write((r.stdout or "") + (r.stderr or ""))
check("node: hero da home = 30 itens distintos", r.returncode == 0)

print("== APK R15 (se presente) ==")
APKS = [os.path.join(ROOT, n) for n in sorted(os.listdir(ROOT)) if n.endswith("-v15.apk")]
if APKS:
    apk = APKS[-1]
    try:
        with zipfile.ZipFile(apk) as z:
            names = z.namelist()
            idx = z.read("assets/index.html").decode("utf-8", "replace")
        check("v15: reversao dentro do APK", "Rodada 15 (2): Hero da Home" in idx and
              "setTimeout(() => repaintHero(), 400)" in idx)
        check("v15: assets chaveados", "assets/index.html" in names and "assets/primeon-player.html" in names)
    except Exception as e:  # noqa: BLE001
        check("v15: leitura do APK (%s)" % e, False)

print()
if fails:
    print("FAIL — itens:", len(fails))
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("OK — Rodada 15 verificada")
