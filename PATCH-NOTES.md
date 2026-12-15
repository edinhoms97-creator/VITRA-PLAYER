# VITRA Player 3.0.4 — patched & re-signed APK

Direct binary patch of the original `/VITRA PLAYER/VITRA-Player.apk`
(6,941,600 bytes, SHA-256 `6573604071ad519ed36c1bd8b233cd412ea7b87fb4a7795420bfa4510d6ab5b3`).
Only 2 of the 307 ZIP entries are modified (`assets/index.html`,
`assets/primeon-player.html`); every DEX, `AndroidManifest.xml`,
`resources.arsc`, image and resource is byte-for-byte identical to the original.

## Deliverables

| File | What it is |
| --- | --- |
| `VITRA-Player-3.0.4-corrigido-v8.apk` | **Current** release APK (v1 + v2 + v3 signature schemes), **same key as v7** |
| `VITRA-Player-3.0.4-corrigido-v7.apk` | Rodada 7 release, kept intact |
| `VITRA-Player-3.0.4-corrigido-v6.apk` | Rodada 6 release, kept intact |
| `VITRA-Player-3.0.4-corrigido-v5.apk` | Rodada 5 release, kept intact |
| `VITRA-Player-3.0.4-corrigido-v4.apk` | Rodada 4 release, kept intact |
| `VITRA-Player-3.0.4-corrigido-v3.apk` | Rodada 3 release, kept intact |
| `VITRA-Player-3.0.4-corrigido-v2.apk` | Rodada 2 release, kept intact in the repository and in Dropbox |
| `VITRA-Player-3.0.4-corrigido.apk` | Rodada 1 release, kept intact |
| `assets-corrigidos/index.html` | Standalone patched main app |
| `assets-corrigidos/primeon-player.html` | Standalone patched native/browser player page |
| `signing/vitra-release-key.p12` | Signing key (alias `vitrarelease`, password in `signing/senha-keystore.txt`) |
| `signing/certificado.pem` | Public certificate |
| `apk_work/patch_assets.py` | Rodada 1 patcher + EPG/loading CSS base (orchestrates all rounds) |
| `apk_work/patch_round2.py` | Rodada 2 patcher (Hero, logos, coração, loading, EPG) |
| `apk_work/patch_round3.py` | Rodada 3 patcher (11 critérios abaixo) |
| `apk_work/patch_round4.py` | Rodada 4 patcher (5 pontos do usuário + logos, ver abaixo) |
| `apk_work/patch_round5.py` | Rodada 5 patcher (5 ajustes finos, ver abaixo) |
| `apk_work/patch_round6.py` | Rodada 6 patcher (wallpaper no banner dos detalhes) |
| `apk_work/patch_round7.py` | Rodada 7 patcher (TMDB nos heroes, logos por familia, EPG livre, excluir lista, foco do player) |
| `apk_work/patch_round8.py` | Rodada 8 patcher (TMDB completo com preload, Hero 12 sem imagem repetida, nomes sem entidades HTML) |
| `apk_work/build_apk.py` | ZIP rebuild + v1/v2/v3 signer + self-verifier |
| `apk_work/verify_patch.py` | Rodada 1 acceptance checker |
| `apk_work/verify_round2.py` | Rodada 2 acceptance checker + signature comparison |
| `apk_work/verify_round3.py` | Rodada 3 acceptance checker + signature comparison |
| `apk_work/verify_round4.py` | Rodada 4 acceptance checker + signature comparison |
| `apk_work/verify_round5.py` | Rodada 5 acceptance checker + signature comparison |
| `apk_work/verify_round6.py` | Rodada 6 acceptance checker + signature comparison |
| `apk_work/verify_round7.py` | Rodada 7 acceptance checker + signature comparison |
| `apk_work/verify_round8.py` | Rodada 8 acceptance checker + signature comparison |

## Download (Dropbox, link direto)

`https://www.dropbox.com/scl/fi/j6yg0pwsr7bcy8rkve5ap/VITRA-Player-3.0.4-corrigido-v11.apk?rlkey=uggkicgp879ytt9vljf3bav3q&dl=1`

SHA-256: `1aae856517e4f6abce32223e929caf4cec1b43db346e5219dcce7bae7577336e`
(6,964,543 bytes; 307 entradas; v1 + v2 + v3; certificado idêntico aos anteriores —
update por cima, sem desinstalar)

v10 (rodada anterior): `https://www.dropbox.com/scl/fi/7ngtbjsoldo41c507u9n0/VITRA-Player-3.0.4-corrigido-v10.apk?rlkey=th2x4shq6tyjstm68ohcmkscz&dl=1`

## Rodada 11 — Séries replicado para Filmes/Hero, Hero nunca reduzido a 1 item, pastas "Lançamentos" sempre no Hero

Três ajustes (tudo das rodadas 1–10 preservado; mobile e TV):

### 1) O funcionamento de Séries replicado para Filmes e para o Hero da Home

- **Causa raiz da diferença encontrada**: nas Séries não existe banner genérico
  do servidor, então a busca TMDB (arte oficial do título) roda sempre e
  resolve rápido; nos Filmes, o banner genérico do provedor (o "collage"
  compartilhado entre vários títulos) era aceito como wallpaper FINAL e
  **bloqueava** a busca TMDB — por isso Filmes/Hero demoravam e mostravam
  imagem errada/repetida.
- Agora a **arte oficial TMDB tem prioridade e substitui o banner do provedor**
  (mesmo fluxo das séries) em Filmes, Séries e Hero; TVMaze/iTunes viram
  fallback apenas quando o TMDB não acha.
- O que já está em cache aparece **na hora** (inclusive o provisório) e o
  banner é atualizado sozinho quando a arte oficial chega (sem precisar sair
  e voltar da tela).
- As cadeias de resolução ficaram TMDB-first em tudo: banner de detalhes,
  Hero (`heroWallpaper`/`fetchHeroWallpaper`) e pré-carregamento.
- Pré-carregamento ampliado (orçamento 420 → 640 buscas) com as séries
  preservadas na frente dos filmes na fila — o comportamento das séries não
  muda.

### 2) Um erro nunca mais reduz o Hero a 1 filme/1 capa

- **Conflito de imagem não mata o item**: quando dois itens caiam na mesma
  imagem (ex.: após uma falha de rede, ambos no mesmo fallback), o segundo era
  descartado em definitivo — era isso que deixava o Hero preso em 1 item. Agora
  o conflito só **pula aquele slide**; o filme volta a concorrer quando ganhar
  wallpaper próprio.
- **Válvula de recuperação**: se a faixa do Hero encolher abaixo de 6 itens
  após erros, as falhas antigas são reabertas e o pool é refeito — impossível
  ficar preso em 1 único item.
- **Montagem/troca isolada por item**: erro em um item ou imagem pula só ele;
  os demais filmes distintos e válidos continuam na faixa (o `heroMovies()`
  nunca quebra a faixa inteira).
- Falha real (item sem wallpaper válido) continua sendo pulada — a regra
  "Hero só com wallpaper real" continua valendo.

### 3) Filmes de qualquer pasta "Lançamentos" sempre no Hero

- Qualquer pasta/categoria com **"lançamentos"/"lançamento"** (maiúsculas,
  minúsculas e acentos — "Lançamentos", "LANCAMENTOS", "Filmes Lançamentos
  2026"…) entra **sempre** no Hero quando houver itens.
- Os lançamentos são combinados com os demais filmes distintos — **sem repetir
  capa nem título equivalente** (dedupe por título/capa + regra de imagem
  nunca repetida), mantendo o Hero populado e funcional.
- A ordem vale para o Hero, para a resolução de wallpapers e para o
  pré-carregamento (lançamentos resolvem primeiro).

Validação: 9 verificadores (R3–R11) todos OK + acorn ES2020 em todos os
scripts + apksigtool v2/v3 verified + CMS PKCS7 com o certificado do app +
certificado idêntico ao v10 (mesma chave de assinatura) + `unzip -t` sem erros.

## Rodada 10 — Hero com 12 a 30 filmes + pré-carregamento adiantado dos wallpapers

Dois ajustes (tudo das rodadas 1–9 preservado; mobile e TV):

### 1) Hero da Home com 12 a 30 filmes diferentes e wallpapers visíveis

- **Pool de 12 a 30**: `HERO_MAX_SLIDES = 30` — o Hero cresce até 30 filmes
  quando o catálogo tem (o piso continua 12; catálogo menor usa o que tem).
  O dedupe antigo cortava em 20 candidatos; agora vai até 30.
- **Wallpaper igual entre filmes DISTINTOS não é mais "duplicata"**: antes,
  dois filmes diferentes que herdavam o mesmo banner genérico do servidor eram
  descartados juntos (por isso o Hero ficava preso em 1 item). Agora o item
  com imagem repetida **ganha wallpaper próprio via TMDB** e reentra no Hero
  com a arte dele; a regra "nunca a mesma imagem na tela" continua valendo
  (claim por imagem resolvida — imagem já usada fica de fora).
- **Wallpapers visíveis na mesma lógica/qualidade dos banners de Filmes e
  Séries**: a Home mostra na hora o wallpaper já resolvido (mesmo cache
  `backdrops` dos banners de detalhe), sem nova rodada de rede; se ainda não
  houver cache, o wallpaper é buscado em segundo plano e aparece quando pronto.
- **Fim da fila indiana**: o `fillHeroPool` resolve as buscas TMDB em paralelo
  (6 por vez) — antes era 1 busca por vez (>2s cada) e o Hero levava minutos
  para crescer.

### 2) Pré-carregamento adiantado dos wallpapers (em segundo plano, com cache)

- **Assim que o catálogo inicia** (cache inicial ou rede), o app dispara o
  pré-carregamento: capas, wallpapers e arte TMDB dos títulos mais prováveis
  (Hero primeiro, depois os top das telas Filmes/Séries e o catálogo).
- **Fila maior e mais rápida**: orçamento de buscas 240 → 420, concorrência
  4 → 6, listas de pré-carregamento maiores (160 filmes da Home, 200 do
  catálogo, 120 séries).
- **Itens com wallpaper repetido também são resolvidos na fila** (forçando a
  busca de arte própria) e **cada arte que chega reabre o pool do Hero** —
  antes a arte chegava em segundo plano e o Hero nunca era avisado.
- **Aquecimento do Hero** (`preloadHeroWallpapers`): os wallpapers dos itens
  do Hero são baixados/verificados em segundo plano antes de você navegar,
  deixando o cache pronto para a Home, Filmes e Séries.
- **Mais slides à frente**: o app pré-carrega os próximos 12 itens do Hero
  (antes 5) para a troca automática já entrar com imagem pronta.

Validação: 8 verificadores (R3–R10) todos OK + acorn ES2020 em todos os
scripts + apksigtool v2/v3 verified + CMS PKCS7 com o certificado do app +
certificado idêntico ao v9 (mesma chave de assinatura) + `unzip -t` sem erros.

## Rodada 9 — capas/wallpapers com fallback seguro + Hero sem imagem repetida

Dois ajustes (tudo das rodadas 1–8 preservado; mobile e TV):

### 1) Capas/wallpapers com fallback seguro (mobile + TV)

- **Causa raiz das capas mortas encontrada**: a cada navegação o app cancela
  todas as buscas pendentes (`cancelPendingRequests` → erro `AbortError`) e o
  cache do TMDB gravava o resultado **vazio** como se fosse "sem arte" — a
  capa/wallpaper ficava morta por 3 dias (e pela sessão inteira). Agora um
  cancelamento/queda de rede **não envenena o cache**: nada é gravado, a fila
  de pré-carregamento volta a aceitar o item e a próxima chamada tenta de novo.
- **Banner de detalhes (filmes e séries) nunca fica vazio nem estoura o
  pôster**: a cadeia de imagem do banner termina nos **wallpapers que já vêm
  no app** (`demo-hero-1.jpg` … `demo-hero-4.jpg`); imagem que falha ao
  carregar ou não é de verdade (retrato/proporção errada) é substituída pelo
  wallpaper do app na hora.
- O banner só assume a imagem quando ela é **paisagem de verdade** (proporção
  ≥ 1,4) — retratos não entram mais esticados; a busca em segundo plano
  (TMDB + get_vod_info + TVMaze/iTunes) continua correndo e substitui o
  wallpaper quando a arte real chega.

### 2) Hero da home sem imagem repetida, mínimo 12 itens (mobile + TV)

- **Nunca a mesma imagem em itens diferentes**: além do dedupe por URL de
  catálogo (rodada 8), agora há um "claim" por imagem RESOLVIDA — se a imagem
  de um item já foi usada por outro, esse item sai do Hero e o próximo item
  com imagem distinta entra no lugar (vale para imagens resolvidas em
  segundo plano também).
- Com o cache do TMDB sem o envenenamento, o pré-carregamento volta a
  completar o Hero até o **mínimo de 12 filmes diferentes** (sem travar em
  2 itens).
- **Sem tela preta**: o Hero mantém o fundo animado e a capa desfocada enquanto
  o wallpaper real carrega; wallpaper retrato/inválido derruba o item (regra
  estrita: Hero só com wallpaper real).

Validação: 7 verificadores (R3–R9) todos OK + acorn ES2020 em todos os
scripts + apksigtool v2/v3 verified + CMS PKCS7 com o certificado do app +
certificado idêntico ao v8 (mesma chave de assinatura) + `unzip -t` sem erros.

## Rodada 8 — TMDB completo + preload, Hero 12 sem imagem repetida, nomes sem entidades HTML

Três ajustes pedidos (tudo das rodadas anteriores preservado):

- **(1) TMDB correto + pré-carregamento** — autenticação conforme o formato
  da chave (`api_key` na query v3 **e** `Authorization: Bearer <token>` como
  fallback/chave JWT); URLs de imagem montadas pelo `/configuration` do TMDB
  (`secure_base_url` + tamanhos, com fallback no padrão
  `https://image.tmdb.org/t/p/<size><file_path>`), usando `backdrop_path`
  (wallpaper 16:9) e `poster_path` (capa). Cache persistente (`tmdbArt`, 30d
  com arte / 3d sem) e **pré-carregamento durante a montagem das listas e
  telas** (fila prioritária Hero > telas visíveis > catálogo, probe de imagem
  no navegador + `writeBackdrop`): ao abrir um filme, série ou item, a capa e
  o wallpaper já estão carregados e prontos.
- **(2) Hero da home: mínimo 12 filmes diferentes** — com wallpapers
  funcionais (candidatas verificadas; falha remove e puxa outro filme) e
  **sem nunca repetir capa nem wallpaper** entre os itens: dedupe por título/
  variante (`heroTitleKey`) e por imagem (`heroImageList` — capa OU backdrop
  repetido = descartado), com varredura ampliada (90 tentativas) para sempre
  completar a grade quando o catálogo tem filmes suficientes.
- **(3) Nomes sem entidades HTML** — `deent()` decodifica `&amp;`, `&quot;`,
  `&#039;` etc. (em até 2 passadas) na fonte: canais, categorias/pastas,
  filmes, séries, M3U e títulos/descrições do EPG (`dec`); o folder do EPG
  deixou de escapar 2x. "Filmes &amp; Series" aparece como
  **"Filmes & Series"** no guia EPG, pastas e demais telas — nomes exatamente
  iguais aos originais.

Validação: `verify_patch` … `verify_round8` (8/8 OK, com testes funcionais do
`deent` no node); `apksigtool` v2/v3 verified; CMS PKCS#7 OK; `unzip -t` OK;
JS validado com `acorn`; diff vs v7 = `assets/index.html` + 3 assinaturas (o
player não mudou).

## Rodada 7 — TMDB nos heroes, logos por familia, EPG livre, excluir lista, foco do player

Cinco ajustes pedidos (o wallpaper dos detalhes da Rodada 6 foi mantido e
estendido):

- **(A) Arte oficial do TMDB nos heros + minimo 12 wallpapers/titulos no hero
  da home** — chaves TMDB do usuario embutidas; `tmdbArtwork()` busca
  wallpapers 16:9 (`w1280`) e capas (`w780`) com match por titulo normalizado
  + ano (pt-BR). Vale para o hero da home (`heroWallpaper`) e para os heroes de
  detalhes de filmes/series (`ensureBackdrop` agora consulta o TMDB ANTES de
  TVMaze/iTunes). `fillHeroPool()` completa a grade do hero ate
  `HERO_MIN_SLIDES = 12` titulos distintos (wallpapers diferentes), usando o
  TMDB quando o catalogo nao tem arte; titulos repetidos/imagens iguais sao
  pulados.
- **(B) Heranca de logo por familia/marca normalizada** — `channelFamilyKey()`
  remove sufixos de qualidade/formato (4K, FHD, HD, SD, H265, HEVC...), UF
  (RJ, SP...), numeros de feed (SporTV 2) e "ao vivo", preservando marcas
  distintas (`globo` != `globonews` != `sportv` != `premiere`...). Canais sem
  logo herdam a logo valida de um canal da MESMA familia (Globo RJ <- Globo SP;
  "Sport TV HD" <- SporTV) e nunca cruzam marcas (GloboNews nao pega logo da
  Globo; BandNews != Band; HBO Max != HBO). A logo propria valida e sempre
  mantida. Testado: 22 casos + 5 regras duras de marca (node).
- **(C) EPG com navegacao livre (mobile e TV)** — mover o foco (setas/toque)
  no guia NAO seleciona nem troca mais o canal (antes cada passo disparava
  `selectGuide` e trocava o mini player); o cursor visual acompanha o foco e o
  mini do canal atual continua rodando. Somente o **Enter** (ou toque) roda no
  player: 1o Enter abre no mini, 2o abre em tela cheia (comportamento R5
  preservado).
- **(D) Excluir lista salva na tela de login** — cada lista em LISTAS SALVAS
  ganhou o botao **EXCLUIR**, com confirmacao em 2 passos (EXCLUIR ->
  CONFIRMAR?) para nao perder credenciais por acidente no D-pad.
- **(E) Selecao do player segue o formato do botao** — removido o outline
  retangular (`.focusable:focus` e `.guide-row:focus`) que aparecia junto da
  selecao arredondada; a selecao (box-shadow interno) segue o border-radius de
  cada botao/card em todo o app (player standalone e embutido).

Validação: `verify_patch` … `verify_round7` (7/7 OK); `apksigtool` v2/v3
verified; CMS PKCS#7 OK; `unzip -t` OK; JS validado com `acorn`; diff vs v6 =
`assets/index.html` + `assets/primeon-player.html` + 3 assinaturas.

## Rodada 6 — wallpaper real no banner da tela de detalhes (filmes e séries)

Ajuste único pedido com os prints `Screenshot_2026-12-14-23-38-39` (sem
wallpaper) e `IMG_20261214_120910` (com wallpaper — o alvo): o painel/banner
da tela de descrição agora carrega o **wallpaper horizontal real** do título,
no mobile e na TV.

- **Mesma resolução de wallpaper do app/hero**: a busca nos detalhes
  (`ensureBackdrop`) passou a usar os campos alternativos do catálogo/TMDB
  (`heroArtwork` / `heroBackdropURLs` — `backdrop_path`, `backdrop`,
  `backdrop_url`, `wallpaper`, `wallpaper_url`, caminhos relativos do TMDB) e o
  `get_vod_info` cobrindo `info` **e** `movie_data` (antes só 3 campos em
  `info`); cada candidata é validada (`verifyLandscape`) antes de entrar.
- **Render imediato**: o banner (`backdropArtwork`) já nasce com o wallpaper
  conhecido (cache/candidatas do item) e, quando a busca termina, o wallpaper
  carregado substitui a capa borrada (classe `landscape`).
- **Presença do wallpaper como no alvo (img2)**: o banner sai de `opacity:.25`
  (apagado) para `opacity:.45`, mantendo a máscara em gradiente que preserva a
  legibilidade do texto e dos botões (`ASSISTIR`, `WATCH LIST`, `VOLTAR`).
- Sem wallpaper em nenhuma fonte, o fallback atual (capa borrada) permanece.

Validação: `verify_patch` … `verify_round6` (100% OK); `apksigtool` v2/v3
verified; CMS PKCS#7 OK; `unzip -t` OK; JS validado com `acorn`; diff vs v5 =
`assets/index.html` + os 3 arquivos de assinatura (o player não mudou).

## Rodada 5 — 5 ajustes finos

1. **Foco no modo TV adaptado ao formato real dos botões.** O anel de seleção
   usava `outline` (retangular nas WebViews antigas, ignorava o desenho do
   botão). Agora é `box-shadow` inset, que acompanha o `border-radius` de cada
   controle — pílulas, ícones e cards recebem anel no próprio formato — sem
   `scale`/`transform` que desalinhasse a moldura.
2. **Logos dos canais — causa raiz (incluindo Globo).** O gerador de lista
   fabricava URLs a partir de palavras-chave do catálogo (ex.: `logo: "gen"` →
   `https://host/gen`); essa URL respondia 200 (página do servidor) e o `<img>`
   nunca disparava `onerror` — o logo ficava vazio para sempre. Agora valores
   que não parecem URL/caminho nunca viram URL, e a resolução do Stick TV
   (`safeURL(x.stream_icon)` no Xtream, `safeURL(tvg-logo)` no M3U) voltou a
   ser a primeira escolha; a lista de candidatas + retry + fallback continuam
   como reforço.
3. **Fluxo de cliques na tela EPG.** Canal atual/confirmado (veio de um canal
   em tela cheia ou já está no mini): **1 clique já abre em tela cheia**. Canal
   novo: **1 clique reproduz no mini player** e o **+1 clique abre em tela
   cheia** (a confirmação é marcada ao abrir o player).
4. **Continuidade de reprodução.** Mini → tela cheia do mesmo canal não para
   mais o mini antes (o pipeline do Media3 é reutilizado — sem reinício), e
   tela cheia → guia/tela de canais retoma o MESMO stream sem zerar o estado
   (`vitraMiniAlive`/`vitraKeepStream`); o player embutido também não reinicia
   o `<video>` quando é o mesmo stream (`sameSrc`).
5. **Hero somente com wallpaper real.** A lista do Hero agora é filtrada por
   quem tem wallpaper válido (`heroHasWallpaper`); se o wallpaper não carregar,
   o filme sai do Hero em definitivo (`heroWallpaperFailed`) e o hero rotaciona
   para o próximo — nenhum filme sem wallpaper entra em hipótese alguma.

Validação: `verify_patch` (R1), `verify_round2` (R2), `verify_round3` (R3),
`verify_round4` (R4) e `verify_round5` (R5) 100% OK; `apksigtool` v2/v3
verified; CMS PKCS#7 OK; `unzip -t` OK; JS dos 3 payloads validado com `acorn`;
diff vs v4 = apenas os 2 assets + os 3 arquivos de assinatura.

## Rodada 4 — 5 pontos do usuário + logotipos dos canais

1. **Mini player na TV reproduz agora.** A caixa do vídeo do guia usava
   `aspect-ratio` sem fallback: em WebViews antigas de TV ela colapsa a 0×0 e o
   surface nativo (Media3) ficava invisível. Correções: fallback de largura 16:9
   dentro do `@supports not (aspect-ratio)`, `startMini()` valida/recalcula o
   rect antes de enviar ao `VitraAndroid.playMini` (arredondado, com `try/catch`),
   o `fit()` re-posiciona o mini a cada reencaixe do layout e o `<video>` HTML só
   é usado quando a ponte nativa falta/lança erro.
2. **Sem tela preta ao carregar/trocar canais.** Ficam só o círculo de loading:
   `#vitra-boot` (app) e `#bootOverlay`, `html,body`, container e `#mediaWrap`
   (player) agora são transparentes. A lógica R3 “preto só no 1º canal” é
   preservada.
3. **`EPG • PROGRAMAÇÃO` e barra inferior respirados.** Paineis de 340px
   colados no rodape (`bottom:64px`), linhas/cabecalho/botoes menores
   (`.epg-row`, `#epgHead`, `.btn` 8px 15px, `#bottomBar` 11px 18px) e um bloco
   `@media(max-height:440px)` (celular paisagem / TV baixa) reduz o controle
   central (52px), a janela das 2 guias (68px) e baixa os painéis (`bottom:54px`)
   — folga real entre controle central, painel e barra. A janela base de 2 guias
   (84px, R3) e o mobile continuam intactos.
4. **`LISTA DE CANAIS` volta ao guia EPG.** O botão não abre mais painel
   sobreposto no player: um interceptador na fase de captura leva o app de volta
   à tela de guia (`vitra-player-close` com `goto:"epg"` no iframe; caixa postal
   `localStorage.vitraNav` no player nativo, consumida em
   `visibilitychange`/`focus`/`vitraNativeBack`).
5. **Hero sem tela preta.** O fundo preto foi substituído por gradiente; enquanto
   o wallpaper não carrega aparece a capa do filme (blur); o wallpaper só entra
   quando carrega de verdade (`verifyLandscape` descarta falhas) e os próximos 5
   itens são pré-carregados em segundo plano.
6. **Logotipos dos canais nos cards.** `channelLogoList()` varre 17 campos
   candidatos em 5 níveis do objeto (`stream_icon`, `tvg-logo`, `logo_url`…),
   normaliza URLs (aspas, barras, `//`, `/path` relativo ao host, variantes
   http↔https), `logoFor()` emite até 4 alternativas (`data-alts`) com retry
   automático (`vitraLogoFail`, 2,2s) e o fallback de sigla só aparece em último
   caso.

Validação: `verify_patch` (R1), `verify_round2` (R2), `verify_round3` (R3) e
`verify_round4` (R4) 100% OK; `apksigtool` v2/v3 verified; CMS PKCS#7 OK;
`unzip -t` OK; JS dos 3 payloads validado com `acorn`; diff vs v3 = apenas os 2
assets + os 3 arquivos de assinatura.

Public, viewer, download enabled, no expiry. 6,950,636 bytes, SHA-256
`b614feb31c7dfe86cfa20daec3e4ff25ab389bd061c09ed021a616db23ca06ce`,
Dropbox content hash
`c6aa8efa448288b1ddd1aed6f0f34e8834bb44112aad71f8b43d253fb166542b`.

## Installation — update without uninstalling

The release is signed with **exactly the same key/certificate** as
`VITRA-Player-3.0.4-corrigido-v2.apk` (preserved in the repo and Dropbox):
`C=BR, O=VITRA, CN=VITRA Player Patched Release`, cert SHA-256
`a22711fc13cd2c710d6e5a4b758fb20f24cb46d893232906753c057ad51f8983`.
Package, versionCode and targetSdk are unchanged, so it installs **over v2 as
a normal update, preserving the login session and data**.

> Only if the device still has the **original** factory APK
> (`CN=VITRA Player Validation Release`) do you need to uninstall it first —
> that key is not available in the Dropbox account. Play Protect may warn about
> an unrecognized developer: choose *More details → Install anyway*.

Keep `signing/vitra-release-key.p12`. `build_apk.py` reuses it automatically,
so future builds stay updatable.

---

# Rodada 3 (this release) — 11 critérios

1. **Hero em conta real/paga** — `DEMO_MOVIE_OBJECTS` exclui itens e
   wallpapers do modo demonstração; `heroTitleKey()` normaliza acentos, ano e
   sufixos `(L)` / `[LEG]` / `Dublado` / `HD`; `heroImageKey()` + `dedupeHeroMovies()`
   removem variantes e capas iguais e completam o Hero com outros filmes distintos.
2. **Foco D-pad fiel ao contorno** — anel interno `outline-offset:-2px`,
   `transform:none!important` e `box-shadow:inset` no app e no player. A moldura
   acompanha botões/cards sem `scale()` desalinhado e sem ser cortada por
   `overflow:hidden`.
3. **EPG: autoplay no mini player** — `selectGuide()` passa a chamar
   `scheduleMini()` a cada seleção de canal; o `ACT.epgselect` da rodada 2
   (1º clique autoplay / 2º player completo) foi preservado.
4. **Guia do player: 2 itens por vez** — `GUIDE_SIZE = 2`, janela fixa de
   84 px (76 px no mobile), `guideRender()` / `guideStep()` andam 1 linha por
   vez e o D-pad mantém o item selecionado inteiro, sem clipar.
5. **Lista de canais no canto esquerdo** — novo `#channelPanel` com
   `left:24px`, `bottom:68px`, `width:400px`, `max-height:28vh`, mesma
   proporção/alinhamento do `#epgPanel` (que fica à direita).
6. **Troca de canal sem caixa preta** — `#vitra-switch` / `#switchOverlay` são
   overlays **transparentes de tela inteira** com apenas o spinner; a tela
   preta (`#vitra-boot` / `#bootOverlay`) aparece **somente no 1º canal** ao
   entrar em reprodução. O app envia `channelSwitch` ao iframe e o player
   nativo usa `window.VitraBootShow(true)`.
7. **Detalhes + pasta Watch List** — `.detail-layout` / `.detail-copy`
   separam capa e textos com 48 px de gap e divisória; `mPills()` e `sPills()`
   inserem **Watch List antes de `TODOS` / `Todas`**, com filtro real via
   `mList()` / `sList()` e `state.wl`.
8. **QR Code no login** — link decodificado da imagem: `https://wa.link/dlcvup`.
   No celular vira `.qr-link[data-a=qrlink]` clicável e abre o link; em TV/Box
   (`tvLayoutEnabled()` / `tvDevice()`) permanece `.qr-static`, sem depender de
   clique.
9. **Cache da lista** — snapshot de `CH`, `M`, `S`, categorias, pills e EPG em
   blocos de 800 kB no `localStorage`; `restoreActiveSession()` restaura o
   catálogo e vai direto para a Home (`finish(true)`), com
   `refreshCachedCatalogInBackground()` atualizando Xtream/EPG em silêncio.
   `ACT.demo` / `ACT.disconnect` limpam o ponteiro do cache.
10. **Listas Salvas sem bordas cortadas** — `.saved-overlay`, `.saved-box`,
    `.saved-items` e `.saved-item` ganham padding, `box-sizing`,
    `overflow:visible` e largura integral; ajustes específicos para
    `html.tv-layout` e `@media(max-width:820px)` (mobile).
11. **Canais Recentes sem corte** — `#s-home .recent-scroll` e `.rc` ganham
    padding/margens internos e `scroll-padding`, mantendo o anel de seleção
    visível na Home.

Também foram preservados integralmente os comportamentos das rodadas 1 e 2:
`inset` expandido, play/pause centralizado, EPG mais baixo sem cobrir o botão,
logos, coração unificado, wallpapers, `• offline`, persistência de login e
foco branco `#FFFFFF`. Os `<style>` do player standalone e do `primePage`
embutido continuam byte-idênticos.

---

# Rodada 2 (previous release)

### 1. Same signature / direct update
`build_apk.py` now loads the saved PKCS#12 key instead of generating a new one.
Verified: v2 and v3 signer certificates in the new APK are byte-identical to
the previous build, the same certificate is embedded in the v1 PKCS#7 `.RSA`,
and `package`/`versionName`/`targetSdk` are unchanged.

### 2. Hero / movie wallpaper — mobile default
- `heroWallpaper()` no longer emits `hero-poster` / `hero-poster-bg` covers.
  It renders only the bundled landscape fallback + the real wallpaper.
- CSS poster overrides removed; Hero background is plain black and the
  wallpaper is shown **stretched cleanly** (`object-fit:cover`, full bleed).
- `showHeroImage()` / `applyBackdrop()` now accept any successfully loaded
  wallpaper (the old `ratio >= 1.4` gate hid many valid images).
- Wallpaper lookup now uses the **same system as the other screens**:
  `ensureBackdrop()` → cache `backdrops` → `get_vod_info` → TVMaze/iTunes,
  wired to the Hero via `data-backdrop-key`.

### 3. Channel logos — one single mobile logic
- New `channelLogoURL(info, session)`: resolves `image`, `stream_icon`,
  `stream_icon_big`, `logo`, `logo_url`, `tvg-logo`, `tvg_logo`, `icon`, etc.,
  including nested `info`/`movie_data`/`data`/`raw` objects, arrays,
  protocol-relative URLs, TMDB-relative paths and paths relative to the
  provider host (previously discarded by `safeURL` on `file://`).
- `logoFor()` is now a **single implementation** (the duplicate TV override
  was removed) and always includes `logo(c.logo, c)` as a visible fallback
  when the provider image is missing or fails.
- Applied to Xtream live channels and M3U (`tvg-logo` + aliases) at install
  time, with `raw` kept for re-resolution at render time.

### 4. Unified heart icon
`watchHeart()` (Filmes / Séries / Watch List) now uses the same
`ic("heart", 19, 2.2)` SVG as the channel `fav-button`, with an
`is-favorite` class for the filled state, instead of the `♥` / `♡` glyphs.

### 5. Black loading screen + clean controls
- New black full-screen overlay with a CSS circular spinner in both the app
  (`#vitra-boot`) and the player (`#bootOverlay`). It stays until the content
  is actually playing (`playing` / `loadeddata` events, or `VitraPlayback`
  snapshot for the native player), with a 12 s safety timeout.
- While loading, `#ui` / controls are hidden (`#app.is-booting`).
- Covers **channels, movies and series**, on mobile and TV layouts, in both
  the native WebView player and the iframe browser fallback (`primePage`).
- Removed the `toast("Proporção: … Esticar")` notice.
- Removed the `toast("Reproduzindo")` / `toast("Pausado")` texts and the
  `-10s` / `+10s` labels — play/pause capsule is icon-only.

### 6. EPG autoplay + centered folder bar
- `startMini()` no longer waits for the `confirmedGuideChannel` two-click
  gate: selecting a channel immediately plays it in the panel above the EPG.
  `ACT.epgselect` was left intact, so the 2nd click still opens the full player.
- `.epg-folder-row` is now centered (`justify-content:center`) and
  `.epg-folder` uses `width:100%;box-sizing:border-box;text-align:center`,
  matching the width of the channel buttons.

### Extra: EPG panel lower in the channels player
- `#epgPanel`: `bottom:88px → 68px`, `max-height:38vh → 28vh`,
  rows `200px → 150px`; on narrow/mobile screens `bottom:52px`,
  `max-height:24vh`, rows `110px`.
- `#centerZone{z-index:4}` guarantees the centered play/pause button is never
  covered by the EPG card.

### Preserved from rodada 1
`inset` expansion for legacy WebViews, centered Play/capsule, compact
`EPG • PROGRAMAÇÃO`, no brightness/volume UI, alternate VOD/series covers,
`• offline`, login persistence and white `#FFFFFF` focus. The standalone and
embedded player `<style>` blocks remain byte-identical.

---

## Verification performed (v3)

- `apksigtool verify` → `v2 verified`, `v3 verified` (independent verifier).
- `openssl cms -verify` → detached v1 PKCS#7 over `.SF` verified.
- `build_apk.py` self-check → content digest, RSA signatures over v2/v3
  signedData, certificate/public-key match, all 304 v1 entry digests,
  4-byte `STORED` alignment, 4096-byte signing block — all OK.
- `unzip -t` → no errors in any of the 307 entries.
- `verify_patch.py` (rodada 1 regression) → **72 checks OK**.
- `verify_round2.py` (rodada 2 + identical signature vs v2) → **55 checks OK**.
- `verify_round3.py` (11 critérios + assinatura) → **75 checks OK**.
- `androguard` → `br.com.vitraplayer`, `3.0.4`, minSdk 23, targetSdk 34.
- `acorn` (ES2020) parses all `<script>` blocks in `index.html`,
  `primeon-player.html` and the embedded base64 `primePage`, both in the
  workspace assets and inside the final APK.
- Certificados v2/v3 do v3 são byte-idênticos aos do v2 e ao
  `signing/vitra-release-key.p12`; apenas 2 assets + 3 arquivos de assinatura
  mudaram em relação ao APK original.

## Rebuilding

```bash
.venv/bin/python apk_work/patch_assets.py    # original APK -> patched assets (R1+R2+R3)
cp apk_work/patched/assets/* assets-corrigidos/
.venv/bin/python apk_work/build_apk.py       # rebuild + sign (same key) + verify
export VITRA_APK=VITRA-Player-3.0.4-corrigido-v3.apk
export VITRA_PREV_APK=VITRA-Player-3.0.4-corrigido-v2.apk
.venv/bin/python apk_work/verify_patch.py
.venv/bin/python apk_work/verify_round2.py
.venv/bin/python apk_work/verify_round3.py
```

`build_apk.py` writes `VITRA-Player-3.0.4-corrigido-v3.apk` by default; pass
another filename as the first argument for a future release. The verifiers read
the same filename by default and accept `VITRA_APK=<file>` as an override.
`verify_round2.py` / `verify_round3.py` compare the signature against
`VITRA-Player-3.0.4-corrigido-v2.apk` (override with `VITRA_PREV_APK`).

Requires `cryptography`, `asn1crypto`, `apksigtool`, `androguard`, `acorn` and
the original APK at `dropbox/VITRA-Player.apk` (fetch with the Dropbox
connector). No JDK, apksigner or apktool needed.

## Rodada 12 — Hero 12–30 por pastas (slide 5s) + cache de capas + Filmes rápido

- **Hero com 12–30 títulos distintos** (nunca mais 1): composição por pastas —
  até 5 de **Lançamentos**, até 5 de **4K/UHD**, e gêneros em lotes de
  5 títulos por pasta até completar 30 (sobras/avanço completam 12–30).
  Título/capa repetidos continuam deduplicados (sem título repetido nem mesma capa).
- **Slide automático a cada 5 segundos** mesmo com o foco do D-pad no Hero (TV);
  o foco é preservado no botão equivalente após cada troca.
- **Anti-falha (regra nova):** item sem wallpaper próprio ou que falhe mostra o
  fallback de imagem do app/item e **continua** no Hero; a falha nunca mais
  derruba a faixa nem dispara loop de repaint. (Reverte o "só wallpaper real"
  da Rodada 5 e o descarte por imagem repetida das Rodadas 8/9.)
- **Cache de todas as capas/imagens:** memória (160 itens) + localStorage
  (LRU, teto ~3,2 MB, chave `vitra.covers.v1`) — capas, logos e wallpapers já
  carregados reaparecem instantâneos, sem novo download a cada abertura ou
  troca de slide.
- **Filmes rápido:** a lista usa janela de renderização com botão
  "CARREGAR MAIS" (50 por página) — abre sem travar mesmo com milhares de
  itens; bloqueio por imagens lentas/repetidas eliminado pelo cache.

**Entrega:** `VITRA-Player-3.0.4-corrigido-v12.apk` (mesma chave de assinatura —
atualização direta por cima, sem desinstalar). Verificadores 3–12: 10/10.
Composição simulada (catálogo com 8 lançamentos, 6 4K e 5 gêneros):
**30 títulos = 5 Lançamentos + 5 4K + 20 de gêneros (Ação 5, Comédia 5,
Terror 5, Drama 5)**. Cenário extremo (12 títulos com a mesma capa do provedor):
12 permanecem no Hero (antes: 1).

Link: https://www.dropbox.com/scl/fi/g63bggr0rzfnebimgg33o/VITRA-Player-3.0.4-corrigido-v12.apk?rlkey=7swgbzgq17t8y5u5ngmyav1jj&dl=1

## Rodada 13 — Modo demonstração isolado (mobile e TV) + TMDB de Filmes = TMDB de Séries

- **Demonstração só no modo demonstração:** os wallpapers demo (`demo-hero-1..4`)
  e qualquer imagem fallback de demonstração **nunca mais aparecem** no Hero da
  Home em conta ativa/paga — em modo demo continuam como sempre. Itens do
  catálogo demo só entram no Hero em modo demonstração (filtro reforçado também
  no compositor). Vale para mobile e TV (o Hero é o mesmo nos dois).
- **TMDB de Filmes exatamente como o de Séries:** a abertura de filme agora
  usa `openMovie()`, espelho linha a linha de `openSeries()` — a info do
  provedor (`get_vod_info`) + backdrop/capa carregam **na mesma hora** da
  abertura, com `_infoLoaded`, geração (cancela ao sair da tela) e re-render
  idênticos aos das séries. As 3 entradas de detalhe (grade/Hero, Watch List,
  Salvos) passam pelo mesmo fluxo, e o `ensureBackdrop` do detalhe de filme
  ganhou o mesmo guarda de `_infoLoaded` do detalhe de série. As séries não
  mudaram nada (a qualidade de carga instantânea foi preservada).

**Entrega:** `VITRA-Player-3.0.4-corrigido-v13.apk` (mesma chave de assinatura —
atualização direta por cima, sem desinstalar). Verificadores 3–13: 11/11.

Link: https://www.dropbox.com/scl/fi/fh7q1wyscgsi9xx24o0p2/VITRA-Player-3.0.4-corrigido-v13.apk?rlkey=szm1awu9i8ntizonlng3oad7r&dl=1

## Rodada 14 — Hero 4K/gêneros sem nacionais/lançamentos + boot blindado + EPG 3 dias + player

- **Hero (mobile e TV):** nacionais e lançamentos **fora** da faixa; só títulos com
  **wallpaper válido**; composição = **até 10 de pastas `4k` + 5 de outros gêneros**;
  sem pasta 4k válida → **+10 de outros gêneros (total até 15)**; sem repetir
  item/imagem (repetida sai e a próxima entra).
- **Trava do app no mobile (até limpar cache) RESOLVIDA:** cache corrompido/incompleto
  nunca mais derruba o boot (leitura blindada + gravação segura: pedaços antes do meta);
  cache de capas com teto de tamanho; ranking do Hero memoizado (sem reordenar o
  catálogo inteiro a cada repaint).
- **EPG:** URL derivada do servidor Xtream (`xmltv.php?...&days=3` — sempre 3 dias),
  cacheado em disco; **auto-atualização a cada 3 dias** (ou quando vazio), mesmo com a
  playlist recente.
- **TMDB (Filmes e Séries):** chegada de arte agora atualiza **somente a imagem** do
  Hero/banner — nada de recarregar os componentes; a troca de slide continua mudando
  título/sinopse normalmente.
- **Séries:** foco do episódio agora marca **apenas a capa** (sem retângulo no nome).
- **Player de séries:** "PRÓXIMO EPISÓDIO" alcançável com o controle (as demais opções
  ficam exatamente como estão) + **retentativa automática**: se a mídia travar sem
  progresso, o player retoma e, se persistir, recarrega o item atual sozinho.

**Entrega:** `VITRA-Player-3.0.4-corrigido-v14.apk` (mesma chave — atualiza por cima).
Verificadores 3–14: 12/12. Simulação do Hero: com 6 títulos 4K válidos → **6 de 4K +
9 de outros gêneros = 15**; sem pasta 4K → **15 de outros gêneros**.

Link: https://www.dropbox.com/scl/fi/wdpuap49rpc8n9y8m04xj/VITRA-Player-3.0.4-corrigido-v14.apk?rlkey=lf5v9qxyedvzep49ly7las632&dl=1

## Rodada 15 — Contenção/finalização: reversão do Hero de Filmes/Séries + Hero da Home em 30 itens

- **Reversão (Filmes e Séries):** os ajustes extras do repaint do TMDB (Rodada 14-4)
  foram **desfeitos** — a chegada de arte volta a repintar o Hero/banners e o rodapé
  do `applyBackdrop` voltou ao texto original **exatamente como estava na versão que
  funcionava**. O restante estável (boot blindado, EPG 3 dias, foco do episódio,
  player) permanece intacto.
- **Hero da Home:** pasta **Lançamentos** e pasta **Nacional** (e equivalentes, com
  acentos/caixa) **anuladas por completo**; o compositor voltou a se alimentar de um
  pool COMPLETO (reordenado por gênero em ondas de 5) e o Hero **cresce até 30 itens
  distintos com wallpaper válido, sem repetir item/imagem** — a arte TMDB que chega
  (agora com repaint restaurado) completa o alvo.
- Simulação verificada: boot com 3 itens com arte → **30 itens finais**, nenhum de
  nacional/lançamentos, sem título/capa/wallpaper repetido.

**Entrega:** `VITRA-Player-3.0.4-corrigido-v15.apk` (mesma chave — atualiza por cima,
sem desinstalar). Verificadores 3–15: 13/13.

Link: https://www.dropbox.com/scl/fi/mdk4gvseinm23esr90ljy/VITRA-Player-3.0.4-corrigido-v15.apk?rlkey=mbwp17vwrmwk7vlubeqc9hxqx&dl=1

## Rodada 16 — Hero de Filmes no padrão do de Séries + seleção com o formato do botão

- **Hero de Filmes (padrão do Hero de Séries — versão de 2 versões atrás):**
  o carregamento do banner nunca mais trava: (a) saída antecipada da abertura
  nunca deixa o item bloqueado; (b) o fallback do app **só é aplicado quando
  existe** (modo demo) — em conta real a imagem nunca é zerada (`src=""`
  derrubava o formato do herói e gerava loop de erro); (c) o banner do provedor
  continua provisório até o TMDB confirmar a arte (ou dizer que não tem) —
  falha de rede do TMDB reabre a busca, como nas séries. O fluxo `openMovie()`
  espelho de `openSeries()` (R13) foi preservado integralmente.
- **Seleção com o controle adaptada ao formato do botão:** o anel de foco agora
  é `box-shadow`, que acompanha o `border-radius` — botão circular/pílula recebe
  **anel circular/pílula**; todos os `outline` retangulares foram removidos,
  inclusive o do botão do splash (`#launch-splash`), grades, dock e QR.

**Entrega:** `VITRA-Player-3.0.4-corrigido-v16.apk` (mesma chave — atualiza por
cima, sem desinstalar). Verificadores 3–16: 14/14.

Link: https://www.dropbox.com/scl/fi/56fjd4mwk9rcpd0ew83qf/VITRA-Player-3.0.4-corrigido-v16.apk?rlkey=6b7petp1rzn0c7uf92tb1z1vs&dl=1

## Rodada 17 (2026-12-15) — Hero de Filmes restaurado da versão CONFIRMADA (ponto localizado)

**Ponto/versão localizado na conversa e no histórico do repositório (o que o usuário
confirmou):** o usuário confirmou o funcionamento do Hero de Filmes na conversa da
**Rodada 13** ("esses ajustes são mais para a opção de TV... **pra celular já funciona
não mude ok**") sobre a implementação das **Rodadas 9–12** (`99a805d`..`120bbf2`), cujo
commit **R11 = `ce23e39` ("Séries replicado para Filmes/Hero (TMDB primeiro)")** é a
"versão que trouxe para Filmes o formato/comportamento do Hero de Séries" (citada na
Rodada 16). Nessa implementação, o banner do detalhe usava **o wallpaper do app
(`demo-hero-1..4.jpg` — as artes 16:9 que já vêm no APK) como "fallback seguro do
banner"** (Rodada 9) e a arte real do provedor/TMDB pintava por cima quando chegava
("banner atualizado sozinho", Rodada 11) — por isso o hero SEMPRE carregava no formato
paisagem (banner full-bleed), nunca no formato pôster.

**O que quebrou:** a Rodada 13 pediu "os wallpapers demo (demo-hero-1..4) e qualquer
imagem fallback de demonstração nunca mais aparecem no Hero **da Home** em conta
ativa/paga" — mas a implementação aplicou a guarda GLOBALMENTE (`appWallpaperSrc`
passou a retornar `""` fora do demo). O Hero dos **filmes** (detalhe) perdeu o fallback
e, quando o TMDB/provedor não traz paisagem válida, cai no formato pôster
(poster-blur + poster-main contido) — "o Hero parou de carregar no formato que estava
funcionando".

**Restauração (SÓ o Hero de Filmes — nada mais foi alterado):**
1. `detailWallpaperSrc(key)` — cópia literal da `appWallpaperSrc` da versão confirmada
   (R9/R11): retorna o wallpaper do app (`./demo-hero-N.jpg`).
2. `backdropArtwork` (o hero do detalhe de Filmes): a cadeia `known` termina em
   `detailWallpaperSrc` — a arte real (cache/tmdbBackdrop/heroArtwork/`item.backdrop`/
   heroBackdropURLs) segue em PRIORIDADE; o wallpaper é o banner provisário.
3. `applyBackdrop`/`settle` (pintor do banner do detalhe): fallback `fb =
   detailWallpaperSrc` — cópia literal do settle confirmado ("banner nunca vazio nem
   com poster estourado").
- Intocado (conforme pedido): Home hero (guarda de demo da R13 + 30 itens da R15),
  openMovie/openSeries (carregamento R13), TMDB/fila, foco do controle (R16-2),
  camada TV, player, EPG, demo.
- Suíte R3→R16: **14/14 PASS** (literais R9/R11 atualizados para a restauração).

**Artefato:** `VITRA-Player-3.0.4-corrigido-v17.apk` — 6.970.433 bytes — SHA256
`35dff9f34342d501e58ca340a7644c7d58a7ba45e28e824703ad3b6a350c87d0` — assinado com a
mesma chave (v2+v3; certificado idêntico aos v1–v16).
