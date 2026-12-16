# ClassAction Test ModLog

## 2026-12-17 — Restore six legacy UI test fixtures

The legacy directory was ignored in the composed branch. All four UI contract
checks failed in an isolated checkout. Restore the six tracked test assets from
3bd7edd513 under tests only, with end-of-file whitespace normalized. The
ClassAction and WAVE host suites then passed 64 tests before whitespace cleanup.
WSP 22, 50 and 97.

## 2026-12-17 — Cross-Client AutoPost + Mall Integration Suite (`autopost-mall-integration-20261217`)

- Added `modules/foundups/classaction/tests/test_autopost_mall_integration.py` (`3/3 PASS`) invoking `public/member/tests/mall_autopost_bridge_vm.mjs` (`4/4 PASS`) and testing FastAPI `/pfmall/classaction/reactions/{intent,attach,moderate,withdraw,provider-sync}` + `GET /pfmall/classaction/reactions` with synthetic media & mocked YouTube verifier: direct entry, malformed/cross-origin caller rejection, stale document edition rejection (`422`), wrong principal (`403`/`409`), wrong tenant (`403`), mid-session revoked access (`403`), repeated submit idempotency (`201` -> `200`, `409` conflict), partial attach policy failure (`422`) and verifier outage (`503`), provider drift delisting, zero private leaks, and explicit WAVE `/api/wave/attachments` `503` separation.
- Reconciled `test_public_visibility_acceptance.py` hidden-registry count assertion (`>= 12`) with current `origin/main` (`17` hidden entries in `foundup_registry.json`).
- WSP 22/50/97.

## 2026-12-03 — Manifest-Approved Public Docs, WikiTube Canvas & Fail-Closed Team Auth Coverage (`PLAY-CA-PUBLIC-DOCS-TEAM-20261203`)
- Added `modules/foundups/classaction/tests/test_public_docs_and_team_auth.py` (`8/8 PASS`): verifies manifest approval requirement (raw registry row or hidden row fails closed), exact freshness match of `public/member/discovery/docs/classaction.public.json`, read-only skill contract (`executable_from_reader == False`), explicit `missing_sources`, zero private/real-case leakage across emitted public indexes, and harmless private team fixture direct-route + contextual Gate authorization (`503` unconfigured, `401` guest, `403` ordinary admitted member with spoofed membership/payment/BYO-compute/tile hints, `200` only for separately granted FoundUp or site team roles, `auto_submit == False`).
- Extended `public/member/tests/classaction_shared_card_browser.py` (`8/8 PASS` across Chromium & WebKit × Desktop `1280x800`, iPhone 11, iPhone 12, iPhone 16 Pro): verifies 4 manifest-approved public docs/skill + 1 locked `Team Workspace` tile + strictly `1` `.mall-grid-add-video` Plus button, opening in `#videoPlayerFullscreen` WikiTube Canvas (`.video-player-queue-rail` switching, `executable=false` skill banner, `Full-screen section -> Videos -> Read Source` exact Canvas/doc/section/`scrollTop` restoration with `0px` drift), contextual Gate preservation & zero leaks, layered `Escape`, and root Back + direct `/f/classaction` + `/classaction/` zero-leak entry.
- Refreshed `WSP_Test_Registry.json`; full `pytest` (`2510 passed`), all JS VMs, and combined `#2483 + #2510` HTTPS acceptance harness pass.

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
