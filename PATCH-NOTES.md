# VITRA Player 3.0.4 — patched & re-signed APK

Direct binary patch of the original `/VITRA PLAYER/VITRA-Player.apk`
(6,941,600 bytes, SHA-256 `6573604071ad519ed36c1bd8b233cd412ea7b87fb4a7795420bfa4510d6ab5b3`).
Only 2 of the 307 ZIP entries are modified (`assets/index.html`,
`assets/primeon-player.html`); every DEX, `AndroidManifest.xml`,
`resources.arsc`, image and resource is byte-for-byte identical to the original.

## Deliverables

| File | What it is |
| --- | --- |
| `VITRA-Player-3.0.4-corrigido-v2.apk` | **Current** release APK (v1 + v2 + v3), **same key as the previous build** |
| `VITRA-Player-3.0.4-corrigido.apk` | Previous release, kept intact in the repository and in Dropbox |
| `assets-corrigidos/index.html` | Standalone patched main app |
| `assets-corrigidos/primeon-player.html` | Standalone patched native/browser player page |
| `signing/vitra-release-key.p12` | Signing key (alias `vitrarelease`, password in `signing/senha-keystore.txt`) |
| `signing/certificado.pem` | Public certificate |
| `apk_work/patch_assets.py` | Rodada 1 patcher + EPG/loading CSS base |
| `apk_work/patch_round2.py` | Rodada 2 patcher (Hero, logos, coração, loading, EPG) |
| `apk_work/build_apk.py` | ZIP rebuild + v1/v2/v3 signer + self-verifier |
| `apk_work/verify_patch.py` | Rodada 1 acceptance checker |
| `apk_work/verify_round2.py` | Rodada 2 acceptance checker + signature comparison |

## Download (Dropbox, link direto)

`https://www.dropbox.com/scl/fi/b7yn42drtco3yrrpij4tr/VITRA-Player-3.0.4-corrigido-v2.apk?rlkey=o977et8ogcr10d39yffn6dup8&dl=1`

Public, viewer, download enabled, no expiry. 6,941,440 bytes,
SHA-256 `9580f3efd1a37e6dbd7c2bfcb77928d355ac16c4142934a9c4b88062480ed737`,
Dropbox content hash `282fff267c2cb976f641badc1ce7314f58987079f33de34077abf2ce15594528`.

## Installation — update without uninstalling

The release is signed with **exactly the same key/certificate** as the previous
`VITRA-Player-3.0.4-corrigido.apk` build (preserved in the repo and Dropbox)
(`C=BR, O=VITRA, CN=VITRA Player
Patched Release`, cert SHA-256
`a22711fc13cd2c710d6e5a4b758fb20f24cb46d893232906753c057ad51f8983`).
Package, versionCode and targetSdk are unchanged, so it installs **over the
previous build as a normal update, preserving the login session and data**.

> Only if the device still has the **original** factory APK
> (`CN=VITRA Player Validation Release`) do you need to uninstall it first —
> that key is not available in the Dropbox account. Play Protect may warn about
> an unrecognized developer: choose *More details → Install anyway*.

Keep `signing/vitra-release-key.p12`. `build_apk.py` reuses it automatically,
so future builds stay updatable.

---

# Rodada 2 (this release)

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

## Verification performed

- `apksigtool verify` → `v2 verified`, `v3 verified` (independent verifier).
- `openssl cms -verify` → detached v1 PKCS#7 over `.SF` verified.
- `build_apk.py` self-check → content digest, RSA signatures over v2/v3
  signedData, certificate/public-key match, all 304 v1 entry digests,
  4-byte `STORED` alignment, 4096-byte signing block — all OK.
- `unzip -t` → no errors in any of the 307 entries.
- `verify_patch.py` (rodada 1 regression) → **all OK**.
- `verify_round2.py` (rodada 2 + identical signature) → **all OK**.
- `androguard` → `br.com.vitraplayer`, `3.0.4`, minSdk 23, targetSdk 34.
- `acorn` (ES2020) parses all `<script>` blocks in `index.html`,
  `primeon-player.html` and the embedded base64 `primePage`.

## Rebuilding

```bash
.venv/bin/python apk_work/patch_assets.py    # original APK -> patched assets
cp apk_work/patched/assets/* assets-corrigidos/
.venv/bin/python apk_work/build_apk.py       # rebuild + sign (same key) + verify
.venv/bin/python apk_work/verify_patch.py
.venv/bin/python apk_work/verify_round2.py
```

`build_apk.py` writes `VITRA-Player-3.0.4-corrigido-v2.apk` by default; pass
another filename as the first argument for a future release. The verifiers read
the same filename by default and accept `VITRA_APK=<file>` as an override.
`verify_round2.py` compares the signature against
`VITRA-Player-3.0.4-corrigido.apk` (override with `VITRA_PREV_APK`).

Requires `cryptography`, `asn1crypto`, `apksigtool`, `androguard`, `acorn` and
the original APK at `dropbox/VITRA-Player.apk` (fetch with the Dropbox
connector). No JDK, apksigner or apktool needed.
