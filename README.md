# VITRA-PLAYER

Patched VITRA Player 3.0.4 APK for legacy Android TV WebViews (multi-device:
TV and mobile layouts, via the in-app mobile/TV settings).

- **`VITRA-Player-3.0.4-corrigido-v8.apk`** — current release APK, signed with
  the same key as v7 (installs as an update, keeps the session)
- **`VITRA-Player-3.0.4-corrigido-v7.apk`** — rodada 7 release, preserved
- **`VITRA-Player-3.0.4-corrigido-v6.apk`** — rodada 6 release, preserved
- **`VITRA-Player-3.0.4-corrigido-v5.apk`** — rodada 5 release, preserved
- **`VITRA-Player-3.0.4-corrigido-v4.apk`** — rodada 4 release, preserved
- **`VITRA-Player-3.0.4-corrigido-v3.apk`** — rodada 3 release, preserved
- **`VITRA-Player-3.0.4-corrigido-v2.apk`** — rodada 2 release, preserved
- **`VITRA-Player-3.0.4-corrigido.apk`** — rodada 1 release, preserved
- **`assets-corrigidos/`** — standalone patched `index.html` and `primeon-player.html`
- **`PATCH-NOTES.md`** — full change list (rodadas 1, 2 e 3), install notes and verification
- **`apk_work/`** — patch/build/verify scripts and intermediate files
- **`signing/`** — the release key used to sign this and future builds

See `PATCH-NOTES.md` for the rodada 11 release (3 ajustes): o funcionamento de
Séries replicado para Filmes e Hero (arte oficial TMDB tem prioridade e
substitui o banner genérico do provedor — cache aparece na hora e atualiza
sozinho), um erro nunca mais reduz o Hero a 1 item (conflito de imagem só pula
o slide, válvula de recuperação, montagem isolada por item) e filmes de qualquer
pasta "Lançamentos" entram sempre no Hero combinados sem repetir capa/título —
mobile e TV. Tudo das rodadas 1–10 preservado.

Download (Dropbox, link direto):
`https://www.dropbox.com/scl/fi/j6yg0pwsr7bcy8rkve5ap/VITRA-Player-3.0.4-corrigido-v11.apk?rlkey=uggkicgp879ytt9vljf3bav3q&dl=1`

### Rodada 12 (Hero 12–30 por pastas + cache de capas)
- Hero por pastas: até 5 Lançamentos + até 5 4K + gêneros em lotes de 5 até 12–30; slide automático de 5s (mesmo com foco na TV).
- Item sem wallpaper/falho usa fallback e continua — nunca mais Hero com 1 título.
- Cache de todas as capas (memória + localStorage) e Filmes paginado (CARREGAR MAIS).
- APK: https://www.dropbox.com/scl/fi/g63bggr0rzfnebimgg33o/VITRA-Player-3.0.4-corrigido-v12.apk?rlkey=7swgbzgq17t8y5u5ngmyav1jj&dl=1

### Rodada 13 (demo isolado + TMDB Filmes = Séries)
- Wallpapers/itens/fallback de demonstração aparecem APENAS no modo demonstração (mobile e TV).
- Filme abre com `openMovie()` — espelho de `openSeries()`: info + backdrop/capa na mesma hora, `_infoLoaded`/geração/re-render idênticos.
- APK: https://www.dropbox.com/scl/fi/fh7q1wyscgsi9xx24o0p2/VITRA-Player-3.0.4-corrigido-v13.apk?rlkey=szm1awu9i8ntizonlng3oad7r&dl=1

### Rodada 14 (Hero 4K/gêneros + boot blindado + EPG 3 dias + player)
- Hero: sem nacionais/lançamentos, só wallpaper válido, 10 de 4K + 5 de outros gêneros (+10 sem 4K → até 15).
- Trava do mobile resolvida (cache blindado); EPG 3 dias com auto-atualização; TMDB troca só a imagem; episódio foca só a capa; próximo episódio alcançável + retentativa no player.
- APK: https://www.dropbox.com/scl/fi/wdpuap49rpc8n9y8m04xj/VITRA-Player-3.0.4-corrigido-v14.apk?rlkey=lf5v9qxyedvzep49ly7las632&dl=1

### Rodada 15 (release final de contenção)
- Reversão do Hero de Filmes/Séries (repaint do TMDB volta ao comportamento anterior que funcionava).
- Hero da Home: Lançamentos/Nacional anulados por completo; 30 itens distintos com wallpaper válido, sem repetir item/imagem.
- APK: https://www.dropbox.com/scl/fi/mdk4gvseinm23esr90ljy/VITRA-Player-3.0.4-corrigido-v15.apk?rlkey=mbwp17vwrmwk7vlubeqc9hxqx&dl=1

### Rodada 16 (Hero de Filmes + foco com formato do botão)
- Hero de Filmes no padrão do de Séries: carga do banner nunca trava; imagem nunca zerada; TMDB confirma o banner final.
- Seleção do controle adaptada ao formato dos botões (anel circular/pílula; sem retângulo no splash).
- APK: https://www.dropbox.com/scl/fi/56fjd4mwk9rcpd0ew83qf/VITRA-Player-3.0.4-corrigido-v16.apk?rlkey=6b7petp1rzn0c7uf92tb1z1vs&dl=1

## Rodada 17 (2026-12-15) — Hero de Filmes restaurado (versão confirmada)

- **Ponto localizado e copiado:** a confirmação do usuário na conversa (Rodada 13 —
  "pra celular já funciona não mude ok") sobre as **Rodadas 9–12** (R11 = `ce23e39`,
  "Séries replicado para Filmes/Hero" — "a versão que trouxe para Filmes o formato/
  comportamento do Hero de Séries"): o banner do detalhe usava o **wallpaper do app**
  (`demo-hero-1..4.jpg`) como fallback seguro, com arte real (provedor/TMDB) por cima.
- A guarda de demo da Rodada 13 ("nunca mais no Hero da Home") foi aplicada por engano
  também ao Hero dos filmes → formato pôster. Restaurado **SÓ esse Hero** (função
  `detailWallpaperSrc` + cadeia `known` + settle do `applyBackdrop`).
- Nada mais foi alterado (Home 30 itens, carregamento, TMDB, foco, TV, player, EPG, demo).
- Suíte R3→R16: **14/14 PASS**.
- **APK (mesma chave — instala por cima):**
  https://www.dropbox.com/scl/fi/zgrqzyljp6wwthplk24jo/VITRA-Player-3.0.4-corrigido-v17.apk?rlkey=vp6pq69tdodx66c2b4rjm5suz&dl=1
