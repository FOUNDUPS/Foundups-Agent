# ClassAction FoundUp ModLog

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
