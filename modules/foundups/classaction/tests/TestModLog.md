# ClassAction Test ModLog

## 2026-12-03 — Root Acceptance Visibility & Cache-Warm `v27` Coverage (`PLAY-CA-ROOT-ACCEPTANCE-20261203`)
- Added `modules/foundups/classaction/tests/test_public_visibility_acceptance.py` (`4/4 PASS`) joining every emitted public payload (`public/member/foundup-directory.json`, `public/member/discovery/*`, `public/member/mall-video-catalog.json`, `public/member/mall-catalog.json`, `public/f/public_catalog.json`) against `modules/foundups/foundup_registry.json`, enforcing `12` hidden negatives, unregistered inventory negatives, and discoverable non-portfolio positives (`voteballots`, `eduit`, `trade`, `magadoom_001`, `kids_episodes`).
- Extended `public/member/tests/classaction_shared_card_browser.py` with Journey E (`/f/classaction` direct entry -> `/member/?foundup=classaction` on shared stage & dock with `0` root-tile leaks -> Back focus restore) across all 8 Chromium & WebKit Desktop/iPhone 11/12/16 Pro runs.
- Updated `mall_product_state_vm.mjs` (`30/30 PASS`, asserting `pfmall-member-v27` install and `pfmall-member-v26` retirement on activate), `mall_fractal_tile_graph_vm.mjs` (`32/32 PASS`, asserting `15` registry-approved entries with hidden/unregistered negatives), `test_mall_fractal_tile_graph.py`, and `test_mall_tile_field.py` for `v27`; refreshed `WSP_Test_Registry.json`.

## 2026-12-03 — Slice 1 Shared Public Mall Browser & Routing Proof (`CA-2510-SHARED-CARD-20261203`)
- Added `public/member/tests/classaction_shared_card_browser.py` offline Playwright proof running both Chromium and WebKit across Desktop (`1280x800`), iPhone 11 (`414x896`), iPhone 12 (`390x844`), and iPhone 16 Pro (`402x874`) (`8/8 PASS`): verifies exact ClassAction vs neighboring `voteballots` vs synthetic child pixel geometry, `#mallTileField` node identity on child swap, zero root-tile frame leaks on `/member/?foundup=classaction`, `/classaction/`, and `https://classaction.foundups.com/` via pre-load `MutationObserver`, Back restoration (button, `popstate`, `Escape`, logo), unaffected `voteballots` flip & `move2japan` video lane, and `0` auth SDK requests.
- Updated `public/member/tests/mall_projection_routing_vm.mjs` (`22/22 PASS`) for shared `mallDiscoveryPager` + `mallTileField.initialize(..., { entityPortraitField: true, initialEntityId })` boot and `/member/?foundup=classaction` routing.
- Hardened `public/member/tests/mall_fractal_tile_graph_vm.mjs` (`32/32 PASS`) and `modules/foundups/pfmall/tests/test_mall_video_player.py` to resolve CodeQL alerts; all 6 JS VMs (`mall_projection_routing`, `mall_fractal_tile_graph`, `mall_product_state`, `mall_discovery_pager`, `member_product_boot`, `classaction_ui_vm`) and `generate_test_registry.py --check` pass.

## 2026-12-03 — Architectural Repair Coverage (`CA-FRACTAL-M2M-REPAIR-v4` + `ADDENDUM-v4.1`)
- Extended `public/member/tests/mall_projection_routing_vm.mjs` (22/22 checks) to assert `classaction-fractal-preview` resolves `/member/` to `'mall'` (no `/?signin=required` redirect) and `/classaction/attorney-gate` + `/classaction/feedback` redirect into pure Fractal tile hashes with zero SDK script loads.
- Added Check #32 to `public/member/tests/mall_fractal_tile_graph_vm.mjs` (32/32 checks) verifying the 35-FoundUp `PLAY FOUNDUPS` grid without 6-card cutoff, live search/sort across all 35 tiles, in-Mall click transition to ClassAction Level-1/2 tiles (`CUBE-CA-001..004` with traction, `+ Propose / Launch` membership gate vs member Red Dog CA-v1 form), Split/Full-Screen toggle, and `TILE-DOC-01` -> `Record Video (60s AutoPost)` handoff.
- Updated `modules/foundups/classaction/tests/test_classaction_contracts.py` for `CUBE-CA-003`, `CUBE-CA-004`, and `TILE-PLUS-PROPOSE`; full targeted pytest run passed (2498 passed).

## 2026-12-03 — Full ClassAction Fractal Integration & Backend Workflow Suite (`CA-FRACTAL-FULL-20261202`)
- Added `test_classaction_full_workflows.py` covering public editions, reaction service, SQLite WAL + FAM `InMemoryAgentMarket` workflows, Red Dog/CA-v1 promotion, Attorney vetting/ballots, FastAPI RS256 `/pfmall/classaction/*` endpoints, operator-only 403 enforcement, and negative discovery isolation.
- Extended `public/classaction/tests/classaction_ui_vm.mjs` and `public/member/tests/mall_fractal_tile_graph_vm.mjs` + `mall_projection_routing_vm.mjs` for 6 open docs, scoped Video empty state, React handoff, superseded Read source, Back anchor restore, and `FOUNDUP_SCOPE_REGISTRY`.

## 2026-12-02 — Initial Stage 1/2 Fixture-Backed Suite (`CA-HIVE-POC-20261202`)
- Created `test_classaction_contracts.py`, `test_classaction_gate_and_quarantine.py`, and `test_classaction_ui_contract.py`.
- Reused `ClerkIntakePolicy` RS256 verification and `cryptography` Ed25519 keys ephemerally in test fixtures only (no committed private keys).

