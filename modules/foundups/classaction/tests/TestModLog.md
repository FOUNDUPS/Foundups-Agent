# ClassAction Test ModLog

## 2026-12-03 — Full ClassAction Fractal Integration & Backend Workflow Suite (`CA-FRACTAL-FULL-20261202`)
- Added `test_classaction_full_workflows.py` covering public editions, reaction service, SQLite WAL + FAM `InMemoryAgentMarket` workflows, Red Dog/CA-v1 promotion, Attorney vetting/ballots, FastAPI RS256 `/pfmall/classaction/*` endpoints, operator-only 403 enforcement, and negative discovery isolation.
- Extended `public/classaction/tests/classaction_ui_vm.mjs` and `public/member/tests/mall_fractal_tile_graph_vm.mjs` + `mall_projection_routing_vm.mjs` for 6 open docs, scoped Video empty state, React handoff, superseded Read source, Back anchor restore, and `FOUNDUP_SCOPE_REGISTRY`.

## 2026-12-02 — Initial Stage 1/2 Fixture-Backed Suite (`CA-HIVE-POC-20261202`)
- Created `test_classaction_contracts.py`, `test_classaction_gate_and_quarantine.py`, and `test_classaction_ui_contract.py`.
- Reused `ClerkIntakePolicy` RS256 verification and `cryptography` Ed25519 keys ephemerally in test fixtures only (no committed private keys).

