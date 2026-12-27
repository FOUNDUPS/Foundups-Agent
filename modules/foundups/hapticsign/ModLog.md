# HapticSign Module ModLog

## 2026-12-28 - Public scientific parity and offline action-gate binding

- Correct the public paper's Lefevre/Sypherd/Briefer 2025 attribution, separate pooled accuracy/balanced accuracy from Briefer 2022 valence/context, and pin LatentMAS v4 headline measures. These are published source results, not reproduced HapticSign outcomes.
- Bind action-gate inputs to exact process-local verified-result identity, result/policy snapshots, replay-store identity and explicit integer evaluation time. Evaluate detached verified action data; copied/manual results and detected drift block before receipt consumption. The trusted host must serialize all policy updates with the entire verification/gate operation; snapshot rechecks alone do not provide atomic revocation. Reuse the existing admitted-view identity-seal pattern without changing HMAC, replay persistence or approval rules.
- Retain the original 18-case baseline unchanged and add call-chain regressions. Clarify offline-only status, trusted-process limits and the legacy simulated-effect flag. Independent exact-candidate review/security and all runtime/publication gates remain separate.
- Independent review held the first snapshot implementation on a deterministic concurrent-policy schedule. Add a receipt-validation drift regression and explicit host-lock/ordered-revocation fixture. This qualifies a bounded trusted-caller contract only; actual host policy serialization, live revocation and production execution remain unqualified.

## 2026-12-14 - Initial HapticSign codebase promotion and Papers PR 1 (`HAPTICSIGN-CODEBASE-PAPERS-20261214`)

**Author**: 0102-W1 | Principal: 012
**WSP References**: WSP 3, WSP 11, WSP 15, WSP 22, WSP 49, WSP 50, WSP 91, WSP 97, WSP 99, WSP 104, WSP 109
**Base**: `d83fe46ea4f8dd12c5cd3c9a126a133910969985` (`origin/main`)

### Added

- `src/hapticsign_trust_boundary.py` -- pure stdlib Horizon 1 trust-boundary engine (strict canonical JSON parser, key identity/revocation/principal binding, symmetric freshness bounds, SQLite WAL `BEGIN IMMEDIATE` `PersistentReplayStore`, non-bypassable `evaluate_action_gate`, 9-field principal-signed approval receipts, inert `DATA_ONLY` forwarded-message handling, and `reconcile_hapticsign_roster_snapshot`).
- `foundup_manifest.json` -- valid manifest (`foundup_id: "hapticsign"`, `project_ticker: "HAPTIC"`, `token_status: "TOKEN_DEFERRED"`, `routing_prefix: "/f/hapticsign"`, `data_namespace: "idb_hapticsign"`, readiness flags all `false`).
- `README.md` (WSP 91/104 surface compliant), `INTERFACE.md`, `ROADMAP.md`, `requirements.txt`, `tests/test_hapticsign_trust_boundary.py` (18-case HS-001/HS-002 matrix + AST purity), `tests/test_hapticsign_manifest.py` (manifest + hidden registry/score-catalog reconciliation).
- Hidden registry row `hapticsign` in `modules/foundups/foundup_registry.json` (`public_surface_status: hidden`, `mall_entry_status: not_listed`, `portfolio_ready: false`) and `registry_only` row in `modules/foundups/pfmall/foundup_score_catalog.json`.
- Architecture and primary-source citation paper `WSP_knowledge/docs/Papers/HapticSign_Dyadic_Neuralese_Architecture.md` registered in `WSP_knowledge/docs/Papers/README.md` (with zero private Drive/Gmail/Sentinel strings).
