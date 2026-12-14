# VITRA Player 3.0.4 — patched & re-signed APK

Direct binary patch of the original `/VITRA PLAYER/VITRA-Player.apk`
(6,941,600 bytes, SHA-256 `6573604071ad519ed36c1bd8b233cd412ea7b87fb4a7795420bfa4510d6ab5b3`).
Only 2 of the 307 ZIP entries were modified (`assets/index.html`,
`assets/primeon-player.html`); every DEX, `AndroidManifest.xml`,
`resources.arsc`, image and resource is byte-for-byte identical to the original.

## Deliverables

| File | What it is |
| --- | --- |
| `VITRA-Player-3.0.4-corrigido.apk` | Installable, re-signed APK (v1 + v2 + v3) |
| `assets-corrigidos/index.html` | Standalone patched main app |
| `assets-corrigidos/primeon-player.html` | Standalone patched native-player page |
| `signing/vitra-release-key.p12` | Signing key used (alias `vitrarelease`, password in `signing/senha-keystore.txt`) |
| `signing/certificado.pem` | Public certificate |
| `apk_work/patch_assets.py` | Asset patcher (idempotent) |
| `apk_work/build_apk.py` | ZIP rebuild + v1/v2/v3 signer + self-verifier |
| `apk_work/verify_patch.py` | Acceptance-criteria checker for the final APK |

## IMPORTANT — installation

The original VITRA private key (`CN=VITRA Player Validation Release`) is **not**
available anywhere in the Dropbox account. This APK is therefore signed with a
new, purpose-made key (`C=BR, O=VITRA, CN=VITRA Player Patched Release`).
Android will refuse to install it as an **update** over an existing VITRA
installation:

1. **Uninstall** the current VITRA Player from the device first.
2. Install `VITRA-Player-3.0.4-corrigido.apk`.
3. Log in again (uninstalling clears the app's local login data).
4. Play Protect may warn about an unrecognized developer — choose
   *More details → Install anyway*.

Keep `signing/vitra-release-key.p12`: any future patched build must use the
same key so it can be installed as an update over this one. `build_apk.py`
reuses the saved key automatically.

## What was changed

1. **Legacy WebView `inset` positioning.** All 28 CSS `inset:` declarations in
   `index.html` and all 8 in each player page were expanded to explicit
   `top/right/bottom/left`. Old WebViews ignore `inset`, which left overlays,
   the hero, `#centerZone` and the EPG panel unpositioned. `box-shadow: inset`,
   `env(safe-area-inset-bottom)` and the JS `safeInsets` / `vitraSetInsets`
   bridge were deliberately preserved. A legacy-safe
   `bottom:18px; bottom:max(18px,env(...))` fallback was added.

2. **Centered Play / capsule controls.** `#centerZone` now resolves to a real
   full-bleed flex container on old WebViews, so the live Play button is
   centered and the VOD/series `back10 / play / forward10` capsule is centered.
   The capsule spacing no longer depends on flex `gap` (unsupported by old
   flexbox): it uses `.ctrlCapsule>*+*{margin-left:...}` as in the PRIME ON
   reference.

3. **Compact `EPG • PROGRAMAÇÃO`.** Card is `400px` wide, `max-height:38vh`,
   rows capped at `200px`, with `*+*` margins instead of `gap`, and no
   `clamp()` / `min()` / `max()` in the panel rules.

4. **No brightness/volume UI.** Removed the `#dim` overlay CSS + `<div>` and
   the dead `sun`/`vol` icon definitions. Native volume plumbing
   (`playbackSnapshot.volume`, `NATIVE.setVolume`) is untouched.

5. **Alternate VOD/series covers before generic art.** New `coverCandidate()`
   resolves provider cover fields from nested `info` / `movie_data` / `data`
   objects, arrays, protocol-relative URLs and TMDB-relative paths
   (`cover`, `cover_big`, `poster`, `stream_icon`, `movie_image`,
   `backdrop_path`, ...). Wired into VOD mapping, series mapping,
   `get_series_info()` detail covers and episode thumbnails.

6. **Preserved intentionally:** `• offline`, Hero wallpapers / backdrop
   helpers, login persistence (`storage`, `accounts`, `activeAccount`) and the
   white `#FFFFFF` focus ring.

Both copies of the player were kept in sync — the base64 `primePage` embedded
in `index.html` (browser fallback) and the standalone `primeon-player.html`
(native WebView). Their `<style>` blocks are byte-identical after patching.

## Packaging & signing

- Original ZIP order (307 entries), compression methods, flags, timestamps and
  external attributes preserved; all `STORED` entry data offsets remain
  4-byte aligned (needed for uncompressed `resources.arsc` on Android 11+).
- No Zip64, no data descriptors. The APK Signing Block is 4096 bytes with the
  verity padding pair, matching the original layout.
- Old v1 `MANIFEST.MF` / `VITRA-TE.SF` / `VITRA-TE.RSA` and the old v2/v3
  signing block were removed and fully regenerated (304 MANIFEST sections,
  CRLF, `X-Android-APK-Signed: 2, 3`, detached SHA-256 PKCS#7).
- v2 signedData carries the `0xbeeff00d` stripping-protection attribute;
  v3 signer covers API 24–2147483647.

### Verification performed

- `unzip -t` — no errors in any of the 307 entries.
- `apksigtool verify` — `v2 verified`, `v3 verified` (independent verifier).
- `openssl cms -verify` — detached v1 PKCS#7 over `.SF` verified.
- Recomputed chunked SHA-256 content digest, RSA signatures over v2/v3
  signedData, certificate/public-key match, all 304 v1 entry digests,
  4-byte alignment and asset contents — all OK (see `build_apk.py`).
- `androguard` — package `br.com.vitraplayer`, version `3.0.4` (code 5),
  minSdk 23, targetSdk 34 unchanged.
- `acorn` (ES2020) parses all three `<script>` blocks (index, standalone
  player, embedded `primePage`).
- `verify_patch.py` — all acceptance criteria (inset, centering, compact EPG,
  no brightness/volume UI, alternate covers, `• offline` / Hero / login /
  `#FFFFFF` preservation, app identity, 307-entry ZIP diff) report **OK**.

## Rebuilding

```bash
.venv/bin/python apk_work/patch_assets.py   # writes apk_work/patched/assets/
.venv/bin/python apk_work/build_apk.py      # rebuilds + signs + verifies
```

Requires `cryptography` and `asn1crypto` (for verification) plus the original
APK at `dropbox/VITRA-Player.apk`. No JDK, apksigner or apktool needed.
