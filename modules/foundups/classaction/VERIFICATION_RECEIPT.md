# VERIFICATION RECEIPT — `CA-2510-SHARED-CARD-20261203` (Slice 1: Shared Public Mall Card & Child Swap)

## 1. Execution Identity & Continuity State

| Field | State / Value |
|---|---|
| Task ID | `CA-2510-SHARED-CARD-20261203` — **Slice 1** (`O:(1)` + CodeQL remediation) |
| Self / Role / Origin | `0102` / `architect` / `internal_handoff` |
| Intake Baseline HEAD | `aaa4bf2ffbf1c82b935e42b407b2f8884c8a7901` (`feat/classaction-pfmall-poc-20261202`, verified clean before Slice 1 edits) |
| Primary Repo / PR | `FOUNDUPS/Foundups-Agent` — `https://github.com/FOUNDUPS/Foundups-Agent/pull/2510` |
| Primary Worktree & Branch | `O:\Foundups-Agent-worktrees\classaction-poc-20261202` (`feat/classaction-pfmall-poc-20261202`; root `O:\Foundups-Agent` untouched) |
| Coordinated Peer PR | `PR #2483` (`fix/wave5-public-play-20261127` @ `4ca43468b9c05ca636f59ceb8d87f8e4366d1d1f`) — owns `public/index.html`, distinct public Play entry, discovery/scroll, and `mall-video-player.js` |
| Companion Repo / PR | `FOUNDUPS/autopost` — `https://github.com/FOUNDUPS/autopost/pull/16` @ `e4f5ee9` (untouched in Slice 1; real YouTube upload remains unverified) |
| Published Discovery Generation | `4d0e5c31e60face2f30eb282baea3322c7cfd62fa348c1f5da851c7d0eabaf5c` (`total: 18`, `page_size: 6`, `classaction` on `catalog/0002.json` next to `voteballots`) |
| Preview Status | **CONTENT_SAFETY_HOLD** — existing expiring preview (`https://foundupscom--classaction-fractal-preview-rmd9l10a.web.app`, expires `2026-12-10 02:40:15` JST) serves pre-repair SHA `aaa4bf2ff` and is NOT qualified for Slice 1. Public preview redeploy is held because `public/classaction/open-research.json` and `public/classaction/js/classaction-data.js` still retain prior disputed `PUBLIC_APPROVED` text pending Slice 2 disposition (preserved without blind deletion). |
| Release Status | `SLICE_1_VERIFIED_LOCAL_PR_UPDATED` (`SLICE_2_PENDING`, `PRODUCTION_MERGE_HELD`, `LIVE_DNS_CUTOVER_HELD`) |
| Physical Device Status | `PHONE_NOT_VERIFIED` (`UNEXECUTED` — Playwright Desktop + iPhone 11/12/16 Pro viewports in Chromium & WebKit do not substitute for physical device hardware) |
| Rollback Path | `git revert <slice1-commit-sha>` (reverts cleanly to `aaa4bf2ffbf1c82b935e42b407b2f8884c8a7901` without touching `origin/main`, PR `#2483`, or production hosting) |

## 2. Slice 1 Scope & Architectural Alignment

- **Shared Public Mall Reuse (No Duplicate Renderer)**: Restored `mountOpenMall()` in `public/member/js/mall-video-projection.js` and `public/member/index.html` to mount the existing `mallDiscoveryPager` + `mallTileField.initialize(..., { entityPortraitField: true, catalogPager, initialEntityId })` portrait grid (`#mallTileField.mall-entity-portrait-grid`) and shared dock (`#redDogAnchor .mall-member-search-dock`). Removed Slice-0 duplicate directory/resize/dock-hiding overrides from public entry while preserving legacy research files and tests without blind deletion.
- **One Normal Responsive ClassAction Card (Synthetic Text)**: Updated `classaction` copy in `public/member/mall-video-catalog.json` to clearly labelled synthetic Slice-1 UI proof text (leaving all 17 existing entries untouched) and regenerated bounded discovery pages via `scripts/refresh_mall_catalog.py --public-pages-only --apply`. Added `.mall-tile.theme-classaction` with `background-image:` longhand matching PR `#2483`.
- **Children-Only Swap, Zero Root-Tile Frame Leak, Exact Back Restoration**: Implemented `openEntityChildren`, `returnEntityToMall`, `pendingInitialEntityId`, `bindEntityChildHistory`, `isEntityContainerScope`, and `whenInitialEntityReady` in `public/member/js/mall-tile-field.js`. Direct entry (`/member/?foundup=classaction`, `/classaction/`, `https://classaction.foundups.com/`) skips root-tile painting completely (`0` root tiles ever enter `#mallTileField` before Back, verified via pre-load `MutationObserver`). Back (`Back to Mall` button, Browser Back `popstate`, `Escape`, header logo click) restores the original `#mallTileField` node, `classaction` tile, focus, and scroll position.
- **PR `#2483` Coordination**: Zero edits to `public/index.html`, `public/member/js/mall-video-player.js`, `public/member/css/mall-video-player.css`, `public/member/js/mall-planes.js`, `public/member/js/mall-state-restore.js`, `public/member/tests/TestModLog.md`, or the separate HPC player lane.
- **CodeQL Remediation (22/22 Alerts Addressed)**:
  - `public/member/tests/mall_fractal_tile_graph_vm.mjs`: replaced regex HTML stripping with character-scanner loop (`js/incomplete-multi-character-sanitization`, HIGH).
  - `modules/foundups/pfmall/tests/test_mall_video_player.py`: removed redundant bare substring check while retaining exact `OPEN_MALL_ORIGIN` constant assertion (`py/incomplete-url-substring-sanitization`, HIGH).
  - `modules/foundups/pfmall/http_api.py`: replaced all 20 `detail=str(exc)` responses on `/pfmall/classaction/*` routes with static snake_case error codes and constant-tuple allowlist `_safe_workflow_state_detail` (`py/stack-trace-exposure`, 20 MEDIUM).

## 3. Executed Checks & Rendered Browser Matrix (Slice 1)

### Offline Playwright Real-DOM Matrix (`C:/Python312/python.exe -B public/member/tests/classaction_shared_card_browser.py`) — **8 / 8 PASS**
Verified signed-out public root -> ClassAction vs neighboring `voteballots` geometry -> child swap on exact same `#mallTileField` -> Back (`Back to Mall`, `popstate`, `Escape`, header logo) -> unaffected `voteballots` flip & `move2japan` video lane (`6` videos) -> direct entry (`/member/?foundup=classaction`, `/classaction/`, `https://classaction.foundups.com/`) with pre-load `MutationObserver` (`0` root-tile leaks, `0` auth SDK requests, `0` page/console errors):

| Engine | Viewport | Density | ClassAction Card (px) | Neighbor `voteballots` (px) | Child Card (px) | Scroll Restore (px) | Direct / Alias / Host Leaks | Auth SDK Reqs |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Chromium `143.0.7499.4` | Desktop `1280x800` | `6x3` | `198.0 x 352.0` | `198.0 x 352.0` | `198.0 x 352.0` | `531 -> 531` | `0 / 0 / 0` | `0` |
| Chromium `143.0.7499.4` | iPhone 11 `414x896` | `3x5` | `125.2 x 222.6` | `125.2 x 222.6` | `125.2 x 222.6` | `665 -> 665` | `0 / 0 / 0` | `0` |
| Chromium `143.0.7499.4` | iPhone 12 `390x844` | `3x5` | `117.2 x 208.4` | `117.2 x 208.4` | `117.2 x 208.4` | `631 -> 631` | `0 / 0 / 0` | `0` |
| Chromium `143.0.7499.4` | iPhone 16 Pro `402x874` | `3x5` | `121.2 x 215.5` | `121.2 x 215.5` | `121.2 x 215.5` | `644 -> 644` | `0 / 0 / 0` | `0` |
| WebKit `26.0` | Desktop `1280x800` | `6x3` | `198.0 x 352.0` | `198.0 x 352.0` | `198.0 x 352.0` | `531 -> 531` | `0 / 0 / 0` | `0` |
| WebKit `26.0` | iPhone 11 `414x896` | `3x5` | `125.2 x 222.6` | `125.2 x 222.6` | `125.2 x 222.6` | `664 -> 664` | `0 / 0 / 0` | `0` |
| WebKit `26.0` | iPhone 12 `390x844` | `3x5` | `117.2 x 208.4` | `117.2 x 208.4` | `117.2 x 208.4` | `631 -> 631` | `0 / 0 / 0` | `0` |
| WebKit `26.0` | iPhone 16 Pro `402x874` | `3x5` | `121.2 x 215.5` | `121.2 x 215.5` | `121.2 x 215.5` | `644 -> 644` | `0 / 0 / 0` | `0` |

### Unit, VM, Catalog, and Registry Checks
- `node public/member/tests/mall_projection_routing_vm.mjs`: **PASS** (`22/22`).
- `node public/member/tests/mall_fractal_tile_graph_vm.mjs`: **PASS** (`32/32`).
- `node public/member/tests/mall_product_state_vm.mjs`: **PASS** (`30/30`).
- `node public/member/tests/mall_discovery_pager_vm.mjs`: **PASS** (`15/15`).
- `node public/member/tests/member_product_boot_vm.mjs`: **PASS** (`35/35`).
- `node public/classaction/tests/classaction_ui_vm.mjs`: **PASS** (`CLASSACTION_UI_VM_ALL_PASSED`).
- `O:\Foundups-Agent\.venv\Scripts\python.exe -B -m pytest modules/foundups/classaction/tests modules/foundups/pfmall/tests public/member/tests modules/foundups/tests/test_foundup_registry_schema.py -q`: **PASS** (`2498 passed`, `0 failed`).
- `O:\Foundups-Agent\.venv\Scripts\python.exe -B -m modules.foundups.public_catalog_projector.src.projector --validate`: **PASS** (`exit 0`).
- `O:\Foundups-Agent\.venv\Scripts\python.exe -B modules/infrastructure/wre_core/scripts/generate_test_registry.py --check`: **PASS** (`test_registry=current total=1948 quarantined=263`).
- Diff secret/private-locator scan: **PASS** (`0` hits).

## 4. Open Gates & Next Slice
1. **GitHub PR `#2510` Protected Checks**: Verify `CodeQL`, `Analyze (*)`, and `GitGuardian` pass on pushed Slice 1 commit.
2. **Slice 2 (`O:(2)`)**: After Slice 1 passes review, mount synthetic/vetted public documents inside the existing WikiTube canvas (`#videoPlayerFullscreen` in `public/member/js/mall-video-player.js`) and chapter/document rail with `Full-screen section -> Videos -> Read Source` restoring Canvas, document, section, and reading position; one existing-style Plus for eligible users; original alpha-code/member gating and server-side ownership.
3. **Content-Safe Preview, Physical Phone Walkthrough (`PHONE_NOT_VERIFIED`), and Live YouTube OAuth (`LIVE_YOUTUBE_OAUTH_ROUNDTRIP`)**: Explicitly held until content-safety clearance/disposition and device testing complete.
