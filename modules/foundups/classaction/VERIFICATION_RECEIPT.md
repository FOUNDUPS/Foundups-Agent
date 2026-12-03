# VERIFICATION RECEIPT — `CA-2510-SHARED-CARD-20261203` + `PLAY-CA-ROOT-ACCEPTANCE-20261203`

## 1. Execution Identity & Continuity State

| Field | State / Value |
|---|---|
| Task IDs | `CA-2510-SHARED-CARD-20261203` (Slice 1) + `PLAY-CA-ROOT-ACCEPTANCE-20261203` (Root Acceptance Addendum) |
| Self / Role / Origin | `0102` / `architect` / `internal_handoff` |
| Intake Baseline HEAD | `aaa4bf2ffbf1c82b935e42b407b2f8884c8a7901` |
| Prior Slice 1 Pushed HEAD | `4187f51ad2903156fd22aa16f2f3ae82953f8b77` (`CodeQL` PASS, `31` checks PASS) |
| Coordinated Peer PR `#2483` HEAD | `4ca43468b9c05ca636f59ceb8d87f8e4366d1d1f` (`fix/wave5-public-play-20261127`, `OPEN`) |
| Primary Worktree / Branch / PR | `O:\Foundups-Agent-worktrees\classaction-poc-20261202` (`feat/classaction-pfmall-poc-20261202`), PR `#2510` |
| Untouched Peer/Owner Files | `public/index.html`, `public/member/js/mall-video-player.js`, `public/member/css/mall-video-player.css`, `public/member/js/mall-planes.js`, `public/member/js/mall-state-restore.js`, `public/member/tests/TestModLog.md`, `public/member/tests/mall_scoped_video_browser.py` |
| Published Discovery Generation | `4d0e5c31e60face2f30eb282baea3322c7cfd62fa348c1f5da851c7d0eabaf5c` (`total: 18`, `page_size: 6`, synthetic `classaction` copy) |
| Member Shell Cache Generation | `pfmall-member-v27` (`?v=27`, `mallBuild = 'v27'`) — retires obsolete `pfmall-member-v26` on activate and prevents cache-warm `#2483` (`v26`) clients from loading stale `?v=26` scripts on first return |
| Preview Status | **CONTENT_SAFETY_HOLD** — prior expiring preview (`foundupscom--classaction-fractal-preview-rmd9l10a.web.app`, expires `2026-12-10 02:40:15` JST) serves pre-repair SHA `aaa4bf2ff` and is NOT qualified. Public preview redeploy remains held while prior disputed `PUBLIC_APPROVED` artifacts remain preserved in `public/classaction/*` pending Slice 2 disposition. |
| Physical Device Status | `PHONE_NOT_VERIFIED` (`UNEXECUTED`) |
| Companion AutoPost PR `#16` | `FOUNDUPS/autopost` PR `#16` @ `e4f5ee9` (untouched; `LIVE_YOUTUBE_OAUTH_ROUNDTRIP` unverified) |
| Rollback Path | `git revert <addendum-commit-sha>` (or `git revert <addendum-commit-sha> 4187f51ad2903156fd22aa16f2f3ae82953f8b77` to restore `aaa4bf2ff`) |

## 2. Root Acceptance Addendum Repairs (`PLAY-CA-ROOT-ACCEPTANCE-20261203`)

1. **Preserved `#2483` Default Play Boot & Canonical ClassAction Entry (`/f/classaction`, `/classaction/`)**:
   - `mountOpenMall()` preserves `#2483`'s `mallDiscoveryPager.openCatalog()`, `mallStateRestore.restore()`, and `mallStateRestore.bindAutoSave()`.
   - Direct `/f/classaction` (`public/f/index.html`) and `/classaction/` (`public/classaction/index.html`) invoke `openResearchApp()` -> `/member/?foundup=classaction`, entering ClassAction inside the exact shared `#mallTileField` stage and `#redDogAnchor .mall-member-search-dock` with `0` root-tile frame leaks.
   - Ordinary browsing grants no membership (`0` auth SDK requests; `#2483` `publicBrowseOnly` Add button stays hidden/disabled in combined build).
2. **Fail-Closed Registry Visibility Audit & Remediation**:
   - Hardened `modules/foundups/pfmall/guest_directory.py` (`is_public_directory_eligible`) and regenerated `public/member/foundup-directory.json` (`35 -> 15` registry-approved public FoundUps: `0` hidden, `0` unregistered, `10` discoverable including `8` non-portfolio, `4` listed, `1` promoted).
   - Added `modules/foundups/classaction/tests/test_public_visibility_acceptance.py` verifying every emitted public payload (`foundup-directory.json`, `discovery/*`, `mall-video-catalog.json`, `mall-catalog.json`, `public_catalog.json`) against `modules/foundups/foundup_registry.json` with `12` hidden negatives, unregistered inventory negatives, and discoverable non-portfolio positives (`voteballots`, `eduit`, `trade`, `magadoom_001`, `kids_episodes`).
3. **Cache-Warm Service Worker Upgrade (`pfmall-member-v26` -> `pfmall-member-v27`)**:
   - Both `#2483` (`4ca43468`) and prior `#2510` (`4187f51ad`) used `pfmall-member-v26` with cache-first `?v=26` shell assets, causing a `#2483`-warmed returning visitor to receive stale `#2483` JS on first return.
   - Advanced `#2510` member shell cache generation to `pfmall-member-v27` (`?v=27`, `mallBuild = 'v27'`) so `#2483`'s active `v26` SW passes `?v=27` directly to network on first return while `pfmall-member-v27` installs, activates, and deletes obsolete `pfmall-member-v26`. (Note: PR `#2483`-owned `public/index.html:6` remains untouched in PR `#2510` and should align `?v=26 -> ?v=27` at merge integration.)
   - Added 1-frame `scrollSnapType='none'` guard inside `returnEntityToMall()` in `public/member/js/mall-tile-field.js` to eliminate WebKit `y proximity` scroll-snap drift on Back.

## 3. Executed Checks & Rendered Browser Matrices

### A. Real HTTPS Served Combined Build (`#2483 @ 4ca43468` + `#2510`, real Service Workers enabled)
- **Signed-Out Fresh Visitors (4/4 PASS — Desktop `1280x800`, iPhone 11 `414x896`, iPhone 12 `390x844`, iPhone 16 Pro `402x874`)**:
  - `play.foundups.com/` -> `/member/`, `#2483` `publicBrowseOnly` Add hidden = `true`, `0` auth SDK requests, `pfmall-member-v27` installed & active.
  - Root -> scroll/page (`6 -> 12 -> 18`, `voteballots` present) -> ClassAction -> Back restores focus & scroll (`531->531`, `665->665`, `631->631`, `644->644`).
  - Direct `/f/classaction`: `0` root-tile leaks, same `#mallTileField` stage & `#redDogAnchor` dock, Back restores `classaction`.
  - Canonical HPC entry (`https://hpc.foundups.com/`): `/member/`, `scope=hpc`, banner present, `6` (desktop) / `12` (mobile) tiles.
- **Signed-Out Returning Cache-Warm Visitor (same combined `pfmall-member-v27` build, PASS)**:
  - `sw_controlled=true`, `0` network hits for `/member/js/mall-tile-field.js?v=27` and `/member/js/mall-video-projection.js?v=27` (verified served cache-first from `pfmall-member-v27`), `1` network-first hit for `/member/discovery/catalog.json`, root -> ClassAction -> Back (`531->531`), direct `/f/classaction` (`0` leaks), canonical HPC (`6` tiles), `0` auth SDK requests.
- **Signed-Out Returning Cache-Warm Upgrade Visitor (`#2483 4ca43468 pfmall-member-v26` -> Combined `pfmall-member-v27`, iPhone 12 `390x844`, PASS)**:
  - Browser warmed on pure `#2483` (`caches=['pfmall-member-v26']`), server live-swapped to combined build: very first return visit loaded `mallBuild='v27'` (zero stale `#2483` JS), ClassAction -> Back restored `631->631` & focus, `pfmall-member-v27` activated and deleted obsolete `pfmall-member-v26` (`obsolete_v26_retired=true`), direct `/f/classaction` (`0` leaks), canonical HPC (`12` tiles), `0` auth SDK requests.

### B. Offline Two-Engine Matrix (`classaction_shared_card_browser.py` — Chromium `143.0.7499.4` & WebKit `26.0`, **8/8 PASS**)
Includes Journey A (root -> ClassAction -> Back via button/`popstate`/`Escape`/logo + neighbor `voteballots` flip + unaffected `move2japan`), Journey B (`/member/?foundup=classaction`), Journey C (`/classaction/`), Journey D (`https://classaction.foundups.com/`), and Journey E (`/f/classaction`):
- Desktop `1280x800` (`6x3`): `ca=[198,352] == nb=[198,352] == child=[198,352]`, `scroll 531->531`, `leaks=0`, `auth=0` (Chromium & WebKit).
- iPhone 11 `414x896` (`3x5`): `ca=[125.2,222.6] == nb == child`, `scroll 665->665` (Cr) / `664->664` (WK), `leaks=0`, `auth=0`.
- iPhone 12 `390x844` (`3x5`): `ca=[117.2,208.4] == nb == child`, `scroll 631->631`, `leaks=0`, `auth=0` (Chromium & WebKit).
- iPhone 16 Pro `402x874` (`3x5`): `ca=[121.2,215.5] == nb == child`, `scroll 644->644`, `leaks=0`, `auth=0` (Chromium & WebKit).

### C. Unit, VM, Catalog, and Registry Checks
- JS VMs: `mall_projection_routing_vm.mjs` (`22/22`), `mall_fractal_tile_graph_vm.mjs` (`32/32`), `mall_product_state_vm.mjs` (`30/30`), `mall_discovery_pager_vm.mjs` (`15/15`), `member_product_boot_vm.mjs` (`35/35`), `classaction_ui_vm.mjs` (`CLASSACTION_UI_VM_ALL_PASSED`).
- `modules/foundups/pfmall/guest_directory --check`: **PASS** (`15` approved public entries).
- `modules/foundups/public_catalog_projector --validate`: **PASS** (`exit 0`).
- `modules/infrastructure/wre_core/scripts/generate_test_registry.py --check`: **PASS** (`test_registry=current total=1949 quarantined=263`).
- `pytest modules/foundups/classaction/tests modules/foundups/pfmall/tests public/member/tests modules/foundups/tests/test_foundup_registry_schema.py -q`: **PASS** (`2502 passed`, `0 failed`).
