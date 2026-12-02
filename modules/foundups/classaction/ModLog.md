# ClassAction FoundUp ModLog

## 2026-12-03 — Architectural Repair (`CA-FRACTAL-M2M-REPAIR-v4` + `ADDENDUM-v4.1`)
- **Why**: Fix four live defects on PR #2510: prevent `play.foundups.com` and `classaction-fractal-preview` from redirecting guests to `/?signin=required`, rebrand Mall root to `PLAY FOUNDUPS`, keep the existing 6 featured FoundUps while projecting all 35 codebase/registry FoundUps without a 6-card cutoff, eliminate the 11-pill `/classaction/attorney-gate` breakout page in favor of 100% pure Play FoundUps fractal tiles, add Starlink Ukraine (`CUBE-CA-003`), Starlink Launch/FCC (`CUBE-CA-004`), traction strips, HPC-style `+ Propose / Launch` membership gate, and preserve Split/Full-Screen Doc <-> Video <-> 60s AutoPost camera switching.
- **What Changed**:
  - Updated `public/member/js/mall-video-projection.js`, `public/member/index.html`, `public/f/index.html`, and `public/classaction/index.html` so `play.foundups.com` / `classaction-fractal-preview` land on `/member/` (`PLAY FOUNDUPS` guest directory), while all `/classaction/*` routes redirect into `/member/?foundup=classaction&fractal=1` and preserve the anchor hash.
  - Updated `modules/foundups/pfmall/guest_directory.py` to build a 35-entry `PLAY FOUNDUPS` `mall.guest_directory.v1` JSON (`public/member/foundup-directory.json`) keeping the featured 6 cards first and adding all remaining registry/codebase FoundUps (`ClassAction`, `HPC`, `Vote`, `Voice`, `Shop`, `Shield`, `GetK`, `GotJunk`, `MAGADOOM`, `AmIBot`, `Layer Command`, `Hornet Hunter`, etc.).
  - Extended `modules/foundups/classaction/src/public_editions.py`, `graph_contract.py`, `guest_research.py`, `public/classaction/js/classaction-data.js`, and `modules/foundups/pfmall/fractal_tile_graph.py` with `CUBE-CA-003`, `CUBE-CA-004`, explicit traction strips, `TILE-PLUS-PROPOSE`, and Level-2 action tiles (`harmed`, `attorney_portal`, `add_documentation`, `assign_compute`, `reaction_video`, `skills_feedback`); regenerated `public/classaction/open-research.json` and `fractal_tile_graph.public.json`.
  - Updated `public/member/js/mall-tile-field.js` (`mountGuestDirectory`, `buildClassActionWorkflowHtml`, `searchCatalog`/`setProjection` in guest directories, Split/Full-Screen canvas toggle, `Record Video (60s AutoPost)` bridge, in-place ClassAction transition), `public/member/js/mall-tile-graph-client.js`, `public/member/css/mall-tile-field.css`, and `public/member/member-sw.js`.
- **Evidence**: Verified via JS VMs (`mall_projection_routing_vm.mjs` 22/22, `mall_fractal_tile_graph_vm.mjs` 32/32, `mall_product_state_vm.mjs` 30/30, `classaction_ui_vm.mjs`), `guest_directory --check`, `public_catalog_projector --validate`, `pytest` (2498 passed), and `generate_test_registry.py --check`. Live preview checks recorded in `VERIFICATION_RECEIPT.md`.

## 2026-12-03 — Full ClassAction Fractal Integration & Scoped Unlisted Video Reactions (`CA-FRACTAL-FULL-20261202`)
- **Why**: Merge the 4-state Fractal Tile Graph onto current `main`, publicly expose all 6 open `TILE-DOC-00..05` editions with strict case isolation, enable Document <-> scoped Video switching with 60-second unlisted AutoPost reaction handoff, and add durable SQLite WAL + RS256 FastAPI endpoints for reactions, documentation, FAM compute, Red Dog proposals, and revocable Attorney vetting/ballots.
- **What Changed**:
  - Merged 4-state Fractal frontend into `public/member/` (`index.html`, `member-sw.js`, `mall-state-restore.js`, `mall-tile-field.css`, `mall-tile-field.js`, `account-concierge.js`) and refactored `mall-video-projection.js` to data-driven `FOUNDUP_SCOPE_REGISTRY`.
  - Created `modules/foundups/classaction/src/public_editions.py`, `reaction_service.py`, and `workflows_service.py` (backed by real `InMemoryAgentMarket`).
  - Integrated ClassAction Fractal tiles + 6 open editions + `principal_only` counsel boundary into `modules/foundups/pfmall/fractal_tile_graph.py` and `modules/foundups/foundup_registry.json` (`classaction_ca_001`, `classaction_ca_002`).
  - Added `/pfmall/classaction/*` endpoints to `modules/foundups/pfmall/http_api.py` with fail-closed Clerk RS256 auth and operator authorization on moderation, provider sync, proposal promotion, and attorney vetting.
  - Updated `public/classaction/` UI + `public/member/` Fractal ClassAction Document/Video/React/Read-source/Back flows.
  - Added end-to-end backend/HTTP suite `modules/foundups/classaction/tests/test_classaction_full_workflows.py` and companion AutoPost reaction handoff modules (`feat/classaction-unlisted-reaction-20261202`).
- **Evidence**: Recorded in `VERIFICATION_RECEIPT.md` and `wsp97_execution_receipt.json`.

## 2026-12-02 — Stage 1 POC + Stage 2 Contracts + Stage 3 Specification (`CA-HIVE-POC-20261202`)
- **Why**: Integrate `classaction` as a first-class FoundUp inside p.fMALL with mobile walkthrough, case-scoped public research, synthetic-only Stage 1 flows, `foundups.com` gate reuse, and reviewable Stage 2 governance contracts under WSP 00/15/22/49/50/77/80/97/99.
- **What Changed**:
  - Created `modules/foundups/classaction/foundup_manifest.json` and WSP 49 documentation (`README.md`, `INTERFACE.md`, `ROADMAP.md`, `ModLog.md`, `requirements.txt`, `memory/README.md`).
  - Implemented Stage 2 Python contract modules in `modules/foundups/classaction/src/` (`graph_contract.py`, `gate_adapter.py`, `intake_adapters.py`, `proposal_quarantine.py`, `attorney_vetting.py`, `crypto_watermark_opsec.py`).
  - Added fixture-backed unit tests in `modules/foundups/classaction/tests/`.
  - Added 4 skills in `.claude/skills/` and regenerated `.agents/skills/` Codex projections.
  - Added mobile-first UI in `public/classaction/` + Node VM tests in `public/classaction/tests/classaction_ui_vm.mjs`.
- **Evidence**: Local tests and validators recorded in `VERIFICATION_RECEIPT.md` and `wsp97_execution_receipt.json`. Hosted deploy and physical-phone walkthrough remain pending.
