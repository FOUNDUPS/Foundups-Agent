# ModLog Supplement - FoundUps Memex

## 2026-12-13: Merged PR vs Kitchen ticket & held-scope reconciliation (Phase 2)

- Added `reconcile_merged_pr_vs_kitchen_tickets()` and optional `merged_pr` / `held_scopes` / `stale_tags` parameters on `reconcile_ticket()` in `src/foundup_memex_ticket_recall.py`, plus discrepancy tests (`#2560`, `#2565`, `#2554`, `#2571`) in `tests/test_foundup_memex_current_state.py`.

## 2026-12-13: Work-order integrity & stale/replayed receipt rejection (RD-WORKORDER-INTEGRITY-20261213)

- Extended `reconcile_ticket` in `src/foundup_memex_ticket_recall.py` (and passthrough in `src/foundup_memex_current_state.py`) with optional `consumed_receipt_ids` replay rejection (`replayed_outcome_receipt`), reopen-timestamp stale receipt rejection (`stale_outcome_receipt`), and `work_order_readback` verification (`admission_readback_mismatch`).
- Added focused regression coverage in `tests/test_foundup_memex_current_state.py` without introducing execution, network, or persistence authority.

## 2026-12-11: Read-only Kitchen ticket recall

- `foundup_memex_current_state.recall_foundup_memex_ticket` reconciles a single ticket's bounded history with the resident Brain assembler. Feed only already-authorized revisions, oldest or newest first. Reader-supplied observation times must be timezone-aware; ambiguous ordering or a stale latest revision fails closed. Repeated polls of an unchanged revision retain the first observation. Historical outcomes never verify a later attempt without a trusted revision-to-outcome binding. No unbounded Drive scan or Gmail reader.
- Supply an independent project → FoundUp policy, (project, ticket) → work order binding, live expected revision, clock, identity, roadmap and accepted operational snapshot. Use the existing outcome capability verifier. Never infer a binding from a title, task text or assignee. Revision observations are not necessarily status-change times.
- 01 records direction; 00 reports status and owner. The unsent sign-out register is coordination only. A reported DONE with no matching verified work or outstanding claims/queue items requires review. Proof identifies a specific head, not a merge, deployment or permission. Returned history omits task prose and contact data. Do not persist or promote these results.
- Pass the returned `ticket:<work_order_id>` to the existing HoloIndex Memex query router on the same admitted projection. Exact keys only; a hit identifies its containing historical section, not a narrowly redacted row. Do not expose the whole section outside its access policy.
- Research: [REMMI](https://arxiv.org/abs/2612.09750) motivates query-time assembly; [agent skill ablation](https://arxiv.org/abs/2612.12725) motivates exact routing. No benchmark gain claimed. No automatic ingestion, model escalation or learning enabled. Failure attribution and repair promotion require separate verified comparisons.
- Tests: `tests/test_foundup_memex_current_state.py` and `holo_index/tests/test_holoindex_memex_query_routing.py`. Rollback: stop calling the optional reader and explicit ticket query mode. No stored migration.

## 2026-07-14: FOUNDUP_MEMEX_CURRENT_STATE_ASSEMBLY_PHASE1

**WSP Protocol**: WSP 00, WSP 15, WSP 22, WSP 50, WSP 84, WSP 97
**Phase**: Initial Creation / POC
**Agent**: 0102 (Codex) | Commander: 012

### Changes

- Established `FoundUp Memex` as the canonical complete cognition system for one FoundUp DAE.
- Preserved `Brain` as the durable-consolidation component and Breadcrumbs as episodic continuity.
- Added `src/foundup_memex_current_state.py` as the public compatibility-safe adapter over the existing verified `foundup_brain_current_state.py` component.
- Uses `foundups-agent` as the first POC entity.
- Consumes the accepted `OperationalContextSnapshot` instead of creating a parallel memory store.
- Requires separate fresh receipts for repo state, authoritative work state, HoloIndex, Brain, and Breadcrumbs.
- Binds `foundup_id`, `snapshot_receipt_id`, roadmap metadata, and verified outcomes into a deterministic view.
- Rejects expired snapshots and cross-FoundUp identity, roadmap, outcome, worker-claim, and queue-item records.
- Added focused Memex adapter tests and updated the path-scoped GitHub Actions workflow.
- Added deferred governance notes for CABR-weighted RedDog credibility, stakeholders, delegates, revocation, and Sybil resistance without granting runtime authority.

### Impact

- RedDog is now explicitly centered on launching, building, running, auditing, and improving FoundUps.
- Current repo/work state remains authoritative over historical Brain/Breadcrumb interpretation.
- The POC can later expand from one RedDog to multiple RedDogs without prematurely implementing governance.

### WSP_97 Truth Boundary

OBSERVED:

- Existing operational snapshot and Brain assembler contracts are reused.
- The Memex adapter is deterministic, read-only, and adds no storage or execution authority.
- Cross-FoundUp records fail closed in the underlying component.

SPECIFIED_NOT_IMPLEMENTED:

- No Brain write or consolidation.
- No Breadcrumb write.
- No roadmap mutation.
- No learning-candidate promotion.
- No HoloIndex mutation or runtime re-index.
- No queue mutation or worker spawn.
- No OpenClaw, Hermes, or WRE dispatch.
- No CABR, stakeholder, delegate, or voting authority.
- No multi-RedDog collaboration runtime.
- No 012/0102 personal Memex runtime.

### Validation

- Focused workflow: `.github/workflows/foundup_brain_poc.yml` (`FoundUp Memex POC`).
- Tests: `tests/test_foundup_memex_current_state.py`, `tests/test_foundup_brain_current_state.py`, and the operational snapshot regression suite.
- Test inventory: `tests/TestModLog_FoundUpBrain.md`.

This supplement avoids destructive replacement of the long canonical `ModLog.md`. Consolidate it through a local line-safe prepend when available.
